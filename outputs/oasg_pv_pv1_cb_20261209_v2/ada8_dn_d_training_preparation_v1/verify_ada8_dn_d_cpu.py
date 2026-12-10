"""One synthetic AdamW step and Ada-native initialization/RNG readback on CPU."""
import json
import random
import sys
import tempfile
from pathlib import Path
from types import ModuleType

import numpy as np
import torch
import train_ada8_dn_d as entry

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT/"p0_cpu_v1"),str(ROOT/"p0_cuda_guard_revision_v2")]


def unsupported(*args, **kwargs):
    raise AssertionError("Unexpected optional operator in the frozen Ada architecture")


class AttrDict(dict):
    def __init__(self, data):
        super().__init__((k, AttrDict(v) if isinstance(v, dict) else v) for k, v in data.items())

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError as error:
            raise AttributeError(name) from error

    __setattr__ = dict.__setitem__


def install_cpu_imports():
    for name in ("easydict","timm","timm.models","timm.models.layers","einops"):
        sys.modules[name] = ModuleType(name)
    sys.modules["easydict"].EasyDict = AttrDict
    sys.modules["timm.models.layers"].DropPath = unsupported
    sys.modules["timm.models.layers"].trunc_normal_ = torch.nn.init.trunc_normal_
    sys.modules["einops"].rearrange = unsupported


def main():
    install_cpu_imports()
    import cb_adapter as cb
    from cpu_contract import bind_test_only_imports
    from gradient_guard import gradient_parameters
    seed=2026120801
    cd=bind_test_only_imports()
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    model=cb.construct(entry.ARM).train()
    model.loss_func=cd
    optimizer,scheduler,names=entry.configure(torch,model)
    assert model.num_query==256 and model.num_points==8192
    assert sum(map(len,names))==sum(1 for _ in model.parameters())
    assert [g["weight_decay"] for g in optimizer.param_groups]==[0.,.0005]
    cds=[]
    hook=cd.register_forward_hook(lambda m,a,z:cds.append((a[0].shape[1],a[1].shape[1],z.detach().item())))
    fixture=torch.Generator().manual_seed(127)
    points=torch.rand((2,8192,3),generator=fixture)-.51
    target=torch.rand((2,8192,3),generator=fixture)-.45
    counts=dict.fromkeys(("forward","backward","clip","step"),0)
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)
        initial=entry.checkpoint(path/"init.pth",dict(base_model=model.state_dict(),seed=seed),torch)
        read=torch.load(path/"init.pth",map_location="cpu",weights_only=True)
        assert initial["sha256"]==entry.sha((path/"init.pth").read_bytes())
        assert read["seed"]==seed and entry.state_digest(read["base_model"])==entry.state_digest(model.state_dict())
        del read
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        start=entry.rng_state(torch,np)
        rng=entry.checkpoint(path/"rng_start.pth",start,torch)
        read=torch.load(path/"rng_start.pth",map_location="cpu",weights_only=False)
        assert rng["sha256"]==entry.sha((path/"rng_start.pth").read_bytes())
        assert read["python"]==random.getstate() and torch.equal(read["torch_cpu"],torch.get_rng_state())
        assert np.array_equal(read["numpy"][1],np.random.get_state()[1]) and read["torch_cuda"]==[]
        result=entry.train_step(model,cd,optimizer,points,target,0,torch,cb,gradient_parameters,counts)
        assert [(a,b) for a,b,_ in cds]==[(2048,2048),(256,8192),(8192,8192)]
        torch.testing.assert_close(torch.tensor(result["loss"]),torch.tensor(.5*cds[0][2]+cds[1][2]+cds[2][2]))
        assert counts==dict(forward=1,backward=1,clip=1,step=1) and len(optimizer.state)==324
        scheduler.step()
        last=entry.checkpoint(path/"ckpt-last.pth",dict(base_model=model.state_dict(),optimizer=optimizer.state_dict()),torch)
        read=torch.load(path/"ckpt-last.pth",map_location="cpu",weights_only=True)
        assert last["sha256"]==entry.sha((path/"ckpt-last.pth").read_bytes())
        assert entry.state_digest(read["base_model"])==entry.state_digest(model.state_dict())
    hook.remove()
    print(json.dumps(dict(status="ADA8_DN_D_SYNTHETIC_CPU_PASS",
          source=str(cb.HERE/"ada_source/models/AdaPoinTr.py"),entry_sha256=entry.sha(Path(entry.__file__).read_bytes()),
          cd_shapes=cds,counts=counts,optimizer_slots=324,checkpoint_and_rng_readback=True,
          cuda_calls=0,project_case_forwards=0,pointnet2="existing FPS/gather CPU fixture",
          import_fixtures=["EasyDict","torch.nn.init.trunc_normal_","fail-on-use DropPath and einops"])))


if __name__=="__main__":
    main()
