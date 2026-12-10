"""Artificial train-step, real frozen order, and actual checkpoint readback."""
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import tempfile

import numpy as np
import torch

from train_pcn8_d import checkpoint, configure, parse_points, sha, state_digest, train_step, verify_order

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/"p0_cpu_v1"),str(HERE.parent/"p0_cuda_guard_revision_v2")]
from cpu_contract import bind_test_only_imports
from gradient_guard import gradient_parameters
import cb_adapter as cb


def main():
    torch.set_num_threads(2)
    torch.manual_seed(2026120801)
    j0=json.loads((HERE.parent/"j0_readonly_freeze_v1/PV1_CB_J0_local_freeze_receipt_v1.json").read_bytes())
    pins=j0["folds"]["D"]["training"]
    order,rows,exposure=[json.loads(Path(pins[k]["path"]).read_bytes()) for k in ("order","training_rows","exposure")]
    assert len(verify_order(order,rows,exposure["per_arm"]))==315
    bad={**order,"epochs":[{**order["epochs"][0],"dropped":order["epochs"][0]["dropped"][:2]},*order["epochs"][1:]]}
    try:
        verify_order(bad,rows,exposure["per_arm"])
    except ValueError:
        pass
    else:
        raise AssertionError("incorrect drop count passed")
    cd=bind_test_only_imports()
    model=cb.construct("PCN8").train()
    opt,sched,groups=configure(torch,model)
    assert opt.defaults["lr"]==.0001 and opt.defaults["betas"]==(.9,.999)
    assert [g["weight_decay"] for g in opt.param_groups]==[0.,.0005]
    assert len(set(groups[0]+groups[1]))==28
    d=(torch.rand(2,8192,3)-.51)
    g=(torch.rand(2,8192,3)-.45)
    stream=io.BytesIO()
    np.savez(stream,partial=d[0].numpy(),implant=g[0].numpy())
    r={"d8_row_bytes_sha256":sha(d[0].numpy().tobytes()),"g8_row_bytes_sha256":sha(g[0].numpy().tobytes())}
    x,y=parse_points(stream.getvalue(),r,np)
    assert np.array_equal(x,d[0].numpy()) and np.array_equal(y,g[0].numpy())
    try:
        parse_points(stream.getvalue(),r|{"d8_row_bytes_sha256":"0"*64},np)
    except ValueError:
        pass
    else:
        raise AssertionError("bad coordinate hash passed")
    counts=dict(forward=0,backward=0,clip=0,step=0)
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)
        before=state_digest(model.state_dict())
        first=checkpoint(p/"init.pth",{"base_model":model.state_dict(),"seed":2026120801},torch)
        saved=torch.load(p/"init.pth",map_location="cpu",weights_only=True)
        assert sha((p/"init.pth").read_bytes())==first["sha256"]
        assert state_digest(saved["base_model"])==before
        z=train_step(model,cd,opt,d,g,0,torch,cb,gradient_parameters,counts)
        assert counts==dict(forward=1,backward=1,clip=1,step=1) and len(opt.state)==28
        assert z["alpha"]==.01 and math.isclose(z["loss"],z["loss_coarse"]+.01*z["loss_dense"],rel_tol=1e-6)
        assert state_digest(model.state_dict())!=before
        sched.step()
        assert math.isclose(sched.get_last_lr()[0],.0001*.9**(1/21))
        final=checkpoint(p/"ckpt-last.pth",{"base_model":model.state_dict(),"optimizer":opt.state_dict()},torch)
        saved=torch.load(p/"ckpt-last.pth",map_location="cpu",weights_only=True)
        assert sha((p/"ckpt-last.pth").read_bytes())==final["sha256"] and len(saved["optimizer"]["state"])==28
        assert state_digest(saved["base_model"])==state_digest(model.state_dict())
    assert [cb.pcn_alpha(i) for i in (0,389,390,779,780,1949,1950,3899)]==[.01,.01,.1,.1,.5,.5,1.,1.]
    print(json.dumps(dict(status="PCN8_D_PRODUCTION_CPU_CONTRACT_PASS",verified_order_steps=3900,
        verified_exposures=31200,verified_dropped=300,artificial_step_counts=counts,checkpoint_readback=True,
        init_effective_state_verified=True,real_model_constructor=True,project_case_forward=0,cuda_calls=0,
        launcher_sha256=hashlib.sha256((HERE/"train_pcn8_d.py").read_bytes()).hexdigest())))


if __name__=="__main__":
    main()
