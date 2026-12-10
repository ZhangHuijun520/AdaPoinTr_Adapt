"""One bounded PV1-CB CUDA admission on throwaway models."""

import argparse
import hashlib
import io
import importlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def exact(pin):
    path = Path(pin["path"])
    with path.open("rb") as f:
        sha = hashlib.sha256()
        for block in iter(lambda: f.read(1 << 20), b""):
            sha.update(block)
    if path.stat().st_size != pin["bytes"] or sha.hexdigest() != pin["sha256"]:
        raise ValueError(f"frozen asset changed: {path}")
    return path


def check(value, message):
    if not value:
        raise ValueError(message)


def emit(path,value):
    tmp = path.with_suffix(".partial")
    with tmp.open("x",encoding="utf-8") as f:
        json.dump(value,f,indent=2,allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    check(not path.exists(),"existing evidence path")
    tmp.rename(path)


def run(q):
    import numpy as np
    import torch
    from extensions import chamfer_dist
    with patch("torch.utils.cpp_extension.load",side_effect=RuntimeError("JIT prohibited in P0")):
        from pointnet2_ops import pointnet2_utils
    import cb_adapter as cb

    env = q["readiness"]["environment"]
    check(torch.__version__==env["torch_version"] and torch.version.cuda==env["cuda_build"]
          and Path(torch.__file__).resolve()==Path(env["ops"]["torch"]["path"])
          and Path(chamfer_dist.__file__).resolve()==ROOT/"extensions/chamfer_dist/__init__.py"
          and Path(pointnet2_utils.__file__).resolve()==Path(env["ops"]["pointnet2"]["path"])
          and chamfer_dist.chamfer is None,"actual import identity or Chamfer backend")
    fps=pointnet2_utils.furthest_point_sample
    provider=sys.modules[getattr(fps,"__self__",fps).__module__]
    check(Path(provider.__file__).resolve()==Path(env["ops"]["fps_provider"]["path"]),"FPS provider identity")
    for key,value in env["ops"].items():
        if key.startswith("pointnet2") and value["path"].endswith(".so"):
            check(key in sys.modules and Path(sys.modules[key].__file__).resolve()==Path(value["path"]),
                  "PointNet2 extension origin")
    for name in ("numpy","yaml","timm","easydict","einops"):
        module=importlib.import_module(name)
        check(Path(module.__file__).resolve()==Path(env["ops"][name]["path"]),f"dependency origin: {name}")

    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    torch.backends.cudnn.deterministic=True
    check(torch.cuda.device_count()==1,"single GPU expected")
    gpu_total=torch.cuda.get_device_properties(0).total_memory
    minimum=max(2<<30,int(gpu_total*.10))
    limits=q["limits"]
    started=time.monotonic()
    out=Path(q["output"])
    case_logs=[]
    counters=dict(forward_train=0,forward_eval=0,backward=0,step=0)
    status="FAILED"
    error=None

    def guard():
        torch.cuda.synchronize()
        free,_=torch.cuda.mem_get_info()
        check(free>=minimum and time.monotonic()-started<limits["worker_wall_s"],"resource headroom or time exceeded")
        return int(free)

    def memory():
        return dict(allocated=torch.cuda.max_memory_allocated(),reserved=torch.cuda.max_memory_reserved(),free=guard())

    def new_model(arm):
        torch.manual_seed(q["seed"])
        torch.cuda.manual_seed_all(q["seed"])
        model=cb.construct(arm).cuda().train()
        cd=chamfer_dist.ChamferDistanceL1(ignore_zeros=False)
        if arm=="Ada8-DN":
            model.loss_func=cd
        for module in model.modules():
            if isinstance(module,torch.nn.modules.batchnorm._BatchNorm):
                module.momentum=.9
        return model,cd

    def verify_output(result,offset):
        q,p=result.coarse,result.dense
        offset=(offset.transpose(1,2).reshape(len(q),512,16,3)
                if result.children==16 else offset[:,:256])
        check(torch.isfinite(q).all().item() and torch.isfinite(p).all().item()
              and torch.equal((q[:,:,None]+offset).reshape_as(p),p)
              and torch.equal(result.parent_index(),torch.arange(8192,device=p.device)//result.children),
              "native parent slot identity")

    def load_batch(batch):
        ds,gs=[],[]
        for r in batch["rows"]:
            b=exact(r["file"]).read_bytes()
            with np.load(io.BytesIO(b),allow_pickle=False) as z:
                check(set(z.files)=={"partial","implant"},"frozen paired input format")
                d,g=z["partial"],z["implant"]
            for x,key in ((d,"d8"),(g,"g8")):
                check(x.shape==(8192,3) and x.dtype==np.float32 and np.isfinite(x).all()
                      and digest(x.tobytes())==r[key],"point row identity")
            ds.append(d)
            gs.append(g)
        return tuple(torch.from_numpy(np.stack(v)).cuda() for v in (ds,gs))

    def step(arm,model,cd,d,g,optimizer=None):
        guard()
        torch.cuda.reset_peak_memory_stats()
        start=time.monotonic()
        offsets=[]
        head=model.final_conv if arm=="PCN8" else model.decode_head
        with torch.no_grad():
            handle=head.register_forward_hook(lambda module,args,out:offsets.append(out.detach()))
        try:
            counters["forward_train"]+=1
            result=cb.normalize_output(arm,model(d),True)
        finally:
            handle.remove()
        verify_output(result,offsets[0])
        total,parts=cb.loss(arm,model,result,g,0,cd)
        check(torch.isfinite(total).item(),"finite loss")
        counters["backward"]+=1
        total.backward()
        rank={id(p) for p in model.base_model.query_ranking.parameters()} if arm=="Ada8-DN" else set()
        params=list(model.parameters())
        check(all((p.grad is None and id(p) in rank) or
                  (p.grad is not None and torch.isfinite(p.grad).all().item()) for p in params),
              "unexpected missing or nonfinite gradients")
        norm=torch.nn.utils.clip_grad_norm_(params,10.,error_if_nonfinite=True)
        if optimizer is not None:
            optimizer.step()
            counters["step"]+=1
        mem=memory()
        return dict(loss=float(total),parts={k:float(v) for k,v in parts.items()},
                    preclip_grad_norm=float(norm),elapsed_s=time.monotonic()-start,memory=mem,
                    optimizer_slots=len(optimizer.state) if optimizer is not None else 0)

    guard()
    out.mkdir(exist_ok=False)
    emit(out/"attempt.json",dict(request_sha256=q["digest"],automatic_retry=False))
    try:
        for fold in ("C","D"):
            d,g=load_batch(q["readiness"]["batches"][fold])
            for arm in ("PCN8","Ada8-DN"):
                report=dict(fold=fold,arm=arm,eval_shape=None,steps=[])
                case_logs.append(report)
                model,cd=new_model(arm)
                report["zero_update"]=step(arm,model,cd,d,g)
                model.eval()
                with torch.no_grad():
                    counters["forward_eval"]+=1
                    r=cb.normalize_output(arm,model(d[:1]),False)
                    check(torch.isfinite(r.dense).all().item(),"finite eval prediction")
                    report["eval_shape"]=[list(r.coarse.shape),list(r.dense.shape)]
                del model,r
                torch.cuda.empty_cache()
                model,cd=new_model(arm)
                decay=[p for n,p in model.named_parameters() if p.ndim>1 and not n.endswith(".bias")]
                decay_ids={id(p) for p in decay}
                optimizer=torch.optim.AdamW(
                    [{"params":decay,"weight_decay":.0005},
                     {"params":[p for p in model.parameters() if id(p) not in decay_ids],"weight_decay":0.}],
                    lr=.0001,betas=(.9,.999),eps=1e-8)
                for _ in range(limits["steps_per_arm_fold"]):
                    optimizer.zero_grad(set_to_none=True)
                    report["steps"].append(step(arm,model,cd,d,g,optimizer))
                del model,optimizer
                torch.cuda.empty_cache()
        check(counters==q["counts"],"incomplete planned call counts")
        status="COMPLETE_PENDING_READONLY_AUDIT"
    except BaseException as exc:
        error=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        emit(out/"completion.json",dict(status=status,error=error,request_sha256=q["digest"],
                                       counts=counters,arms=case_logs,wall_s=time.monotonic()-started))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("sha256")
    parser.add_argument("--child",action="store_true",help=argparse.SUPPRESS)
    args=parser.parse_args()
    f=ROOT/"PV1_CB_P0_CUDA_mrb8dn_request_v1.json"
    b=f.read_bytes()
    check(digest(b)==args.sha256,"request SHA256")
    q=json.loads(b)
    check(q["schema"]=="PV1_CB_P0_CUDA_ONCE_V1" and q["automatic_retry"] is False,"wrong request type")
    env=q["readiness"]["environment"]
    check(ROOT==Path(q["install_root"]) and socket.gethostname()==env["host"]
          and Path(sys.executable).resolve()==Path(env["python"]["path"]),"launch identity")
    check(not Path(q["output"]).exists() and shutil.disk_usage(ROOT).free>=q["limits"]["disk_min_bytes"],
          "output path or disk")
    gpu=subprocess.check_output(["nvidia-smi","--query-gpu=uuid,driver_version",
                                 "--format=csv,noheader,nounits"],text=True).strip().split(", ")
    check(gpu==[env["gpu"][0],env["gpu"][2]],"GPU or driver changed")
    check(not subprocess.check_output(["nvidia-smi","--query-compute-apps=pid",
                                       "--format=csv,noheader,nounits"],text=True).strip(),"GPU active")
    for item in [env["python"],*env["ops"].values(),*q["payload"]]:
        exact(item)
    if not args.child:
        subprocess.run([sys.executable,"-I","-B",str(Path(__file__)),args.sha256,"--child"],
                       timeout=q["limits"]["hard_wall_s"],check=True)
        return
    sys.path[:0]=[str(ROOT),q["provider_root"]]
    run(q | {"digest":args.sha256})


if __name__=="__main__":
    main()
