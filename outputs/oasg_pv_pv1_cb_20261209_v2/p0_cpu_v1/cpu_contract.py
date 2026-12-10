"""Artificial tests. CPU PointNet2 substitutes are confined to this process."""

import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import ModuleType
from unittest.mock import patch

import numpy as np
import torch

import cb_adapter as cb

torch.set_num_threads(2)
torch.manual_seed(2026120801)


def cpu_fps(x, count):
    assert x.device.type=="cpu" and count<=x.shape[1]
    result = torch.empty((len(x),count),dtype=torch.int32)
    minimum = torch.full(x.shape[:2],float("inf"),dtype=x.dtype)
    index = torch.zeros(len(x),dtype=torch.long)
    for i in range(count):
        result[:,i] = index
        center = x[torch.arange(len(x)),index]
        minimum = torch.minimum(minimum,((x-center[:,None])**2).sum(-1))
        index = minimum.argmax(-1)
    return result


def cpu_gather(x, idx):
    assert x.device.type=="cpu"
    return x.gather(2,idx.long().unsqueeze(1).expand(-1,x.shape[1],-1))


def bind_test_only_imports():
    j0 = json.loads((cb.HERE.parent/"j0_readonly_freeze_v1/PV1_CB_J0_local_freeze_receipt_v1.json").read_bytes())
    pin = j0["chamfer"]["archived_wrapper"]
    import hashlib
    raw = Path(pin["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin["sha256"]
    module = ModuleType("extensions.chamfer_dist")
    exec(compile(raw,pin["path"],"exec"),module.__dict__)
    assert module.chamfer is None
    extensions = ModuleType("extensions")
    extensions.__path__ = []
    extensions.chamfer_dist = module
    sys.modules["extensions"] = extensions
    sys.modules[module.__name__] = module
    if importlib.util.find_spec("pointnet2_ops") is not None:
        raise RuntimeError("Use a clean CPU test process without an installed PointNet2 provider")
    pointnet = ModuleType("pointnet2_ops")
    pointnet.pointnet2_utils = ModuleType("pointnet2_ops.pointnet2_utils")
    pointnet.pointnet2_utils.furthest_point_sample = cpu_fps
    pointnet.pointnet2_utils.gather_operation = cpu_gather
    sys.modules["pointnet2_ops"] = pointnet
    sys.modules["pointnet2_ops.pointnet2_utils"] = pointnet.pointnet2_utils
    return module.ChamferDistanceL1()


def denied(call):
    try:
        call()
    except (PermissionError,ValueError):
        return
    raise AssertionError("invalid route accepted")


def direct_cd(x,y):
    mat = torch.linalg.vector_norm(x.double()[:,:,None]-y.double()[:,None,:],dim=-1)
    return (mat.amin(1).mean()+mat.amin(2).mean())*.5


def operator_tests(cd):
    a = torch.tensor([[[0.,0.,0.],[2.,1.,0.]]],requires_grad=True)
    b = torch.tensor([[[1.,1.,0.],[-2.,0.,0.],[4.,.25,0.]]])
    v, gold = cd(a,b),direct_cd(a,b)
    torch.testing.assert_close(v.double(),gold,atol=1e-6,rtol=0)
    torch.testing.assert_close(torch.autograd.grad(v,a)[0],torch.autograd.grad(gold,a)[0],atol=1e-6,rtol=0)
    # Equal nearest neighbors may choose an endpoint subgradient of the norm.
    t = torch.tensor([[[0.,0.,0.]]],requires_grad=True)
    pair = torch.tensor([[[-1.,0.,0.],[1.,0.,0.]]])
    tie = torch.autograd.grad(cd(t,pair),t)[0]
    assert tie.abs().max()<=.5 and torch.isfinite(tie).all()
    coincident = cd(t,t.detach())
    g = torch.autograd.grad(coincident,t)[0]
    assert coincident.item()==0.
    return dict(noncoincident_gradient_matches=True,tie_gradient=tie.tolist(),
                coincident_distance=0.,coincident_gradient_finite=bool(torch.isfinite(g).all()))


def verify_parent(output, offset):
    q,p = output.coarse,output.dense
    expected = (q.unsqueeze(2)+offset).reshape_as(p)
    assert torch.equal(p,expected)
    assert torch.equal(output.parent_index(),torch.arange(8192)//output.children)


def smoke(arm, cd, path, d, target):
    default = cb.construct(arm,default=True)
    assert (default.num_coarse if arm=="PCN8" else default.num_query)==(1024 if arm=="PCN8" else 512)
    if arm=="PCN8":
        original = ModuleType("original_pcn")
        original_path = cb.HERE/"pcn_source/pcn.py"
        exec(compile(original_path.read_bytes(),str(original_path),"exec"),original.__dict__)
        # The only .cuda() call creates the grid. Keep it on CPU for the equivalence fixture.
        with patch.object(torch.Tensor,"cuda",lambda self:self):
            baseline = original.PCN().eval()
        baseline.load_state_dict(default.state_dict(),strict=True)
        default.eval()
        with torch.no_grad():
            assert all(torch.equal(a,b) for a,b in zip(baseline(d),default(d)))
    del default
    model = cb.construct(arm).train()
    if arm=="Ada8-DN":
        model.loss_func = cd
        head = model.decode_head
    else:
        head = model.final_conv
    offsets, cds, banks = [], [], []
    hook = head.register_forward_hook(lambda m,i,o:offsets.append(o.detach().clone()))
    if arm=="Ada8-DN":
        bank_hook = model.base_model.query_ranking.register_forward_hook(lambda m,i,o:banks.append((i[0].detach(),o.detach())))
    loss_hook = cd.register_forward_hook(lambda m,i,o:cds.append((i[0].shape[1],i[1].shape[1],o.detach().item())))
    # BN sees two independent artificial examples. The training CD target and main output both contain 8192 rows.
    x = torch.cat((d,d*.87+.02))
    y = torch.cat((target,target*.94+.03))
    out = cb.normalize_output(arm,model(x),True)
    assert torch.isfinite(out.dense).all()
    offset = offsets[-1]
    if arm=="PCN8":
        offset = offset.transpose(1,2).reshape(2,512,16,3)
    else:
        assert banks[-1][0].shape==(2,384,3) and offset.shape==(2,320,32,3)
        coords,scores = banks[-1]
        idx = scores.argsort(dim=1,descending=True)[:,:256].expand(-1,-1,3)
        assert torch.equal(out.coarse,coords.gather(1,idx))
        assert torch.equal(out.raw[2],(out.raw[1].unsqueeze(2)+offset[:,256:]).reshape(2,2048,3))
        offset = offset[:,:256]
    verify_parent(out,offset)
    total,parts = cb.loss(arm,model,out,y,390,cd)
    assert torch.isfinite(total)
    if arm=="PCN8":
        assert [(a,b) for a,b,_ in cds]==[(512,8192),(8192,8192)]
        torch.testing.assert_close(total.detach(),torch.tensor(cds[0][2]+.1*cds[1][2]))
    else:
        assert [(a,b) for a,b,_ in cds]==[(2048,2048),(256,8192),(8192,8192)]
        torch.testing.assert_close(total.detach(),torch.tensor(.5*cds[0][2]+cds[1][2]+cds[2][2]))
    hp = tuple(head.parameters())
    rank = tuple(model.base_model.query_ranking.parameters()) if arm=="Ada8-DN" else ()
    g = torch.autograd.grad(total,hp+rank,allow_unused=True)
    assert all(v is not None and torch.isfinite(v).all() for v in g[:len(hp)])
    assert all(v is None for v in g[len(hp):])
    loss_hook.remove()
    denied(lambda:cb.predict(arm,model,"synthetic",{"synthetic":path/"D.npz"}))
    model.eval()
    good = {"synthetic":path/"D.npz"}
    denied(lambda:cb.prediction_data("forbidden",good))
    denied(lambda:cb.prediction_data("synthetic",{"synthetic":path/"combined.npz"}))
    pred = cb.predict(arm,model,"synthetic",good)
    # Replacing a separate, unlisted G payload cannot affect the D-only entry.
    np.savez(path/"G.npz",G8=np.full((8192,3),35,dtype=np.float32))
    altered = cb.predict(arm,model,"synthetic",good)
    assert torch.equal(pred.coarse,altered.coarse) and torch.equal(pred.dense,altered.dense)
    eval_offset=offsets[-1]
    if arm=="PCN8":
        eval_offset=eval_offset.transpose(1,2).reshape(1,512,16,3)
    else:
        bank_hook.remove()
    verify_parent(altered,eval_offset)
    hook.remove()
    return dict(params=sum(p.numel() for p in model.parameters()),coarse=pred.coarse.shape[1],
                dense=pred.dense.shape[1],children=pred.children,loss_cd_pairs=[list(v[:2]) for v in cds],
                prediction_input_only=True,head_gradients_finite=True,
                rank_parameters_without_gradient=len(rank),official_16k_cpu_output_equivalence=arm=="PCN8")


def main():
    cd = bind_test_only_imports()
    assert [cb.pcn_alpha(x) for x in (0,389,390,779,780,1949,1950,3899)]==[.01,.01,.1,.1,.5,.5,1.,1.]
    denied(lambda:cb.pcn_alpha(3900))
    d = torch.rand(1,8192,3)-.5
    y = torch.rand(1,8192,3)-.45
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        np.savez(path/"D.npz",D8=d[0].numpy())
        np.savez(path/"combined.npz",D8=d[0].numpy(),G8=y[0].numpy())
        train_only = {"train_fixture":path/"combined.npz"}
        denied(lambda:cb.training_data("dev_fixture",train_only))
        d,y = cb.training_data("train_fixture",train_only)
        operator = operator_tests(cd)
        out = {arm:smoke(arm,cd,path,d,y) for arm in ("PCN8","Ada8-DN")}
    print(json.dumps(dict(status="CPU_CONTRACTS_VERIFIED",operator=operator,arms=out,
                          torch=torch.__version__,pointnet2="synthetic CPU FPS/gather only",cuda_calls=0,updates=0)))


if __name__=="__main__":
    main()
