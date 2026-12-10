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

HERE = Path(__file__).resolve().parent
ROOT = Path('/home/jovyan/pv1_cb_p0_mrb8dn_v1')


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
    from gradient_evidence import chamfer_rows, observe_chamfer, parameter_rows, summary, guard_decision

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

    guard()
    out.mkdir(exist_ok=False)
    emit(out/"attempt.json",dict(request_sha256=q["digest"],automatic_retry=False))
    report={}
    try:
        d,g=load_batch(q["batch"])
        model,cd=new_model("Ada8-DN")
        param_versions={n:p._version for n,p in model.named_parameters()}
        rank={id(p) for p in model.base_model.query_ranking.parameters()}
        torch.cuda.reset_peak_memory_stats()
        offsets=[]
        handle=model.decode_head.register_forward_hook(lambda m,i,o:offsets.append(o.detach()))
        try:
            counters["forward_train"]+=1
            result=cb.normalize_output("Ada8-DN",model(d),True)
        finally:
            handle.remove()
        verify_output(result,offsets[0])
        slots=dict(Q=result.raw[0],aux_Q=result.raw[1],aux_P=result.raw[2],P=result.raw[3])
        for value in slots.values():
            if value.requires_grad:
                value.retain_grad()
        captures=[]
        with observe_chamfer(chamfer_dist,cd,captures):
            total,parts=cb.loss("Ada8-DN",model,result,g,0,cd)
        report["loss_terms"]=chamfer_rows(captures)
        report["weighted_loss"]={k:summary(v) for k,v in parts.items()} | {"total":summary(total)}
        check(torch.isfinite(total).item(),"finite loss")
        counters["backward"]+=1
        total.backward()
        report["parameters"]=parameter_rows(model,rank)
        report["gradient_gate"]=guard_decision(report["parameters"])
        report["generated_coordinates"]={k:summary(v.grad) for k,v in slots.items()}
        report["parameters_unmodified"]=all(p._version==param_versions[n] for n,p in model.named_parameters())
        check(report["parameters_unmodified"] and counters==q["counts"],"parameter or call contract")
        report["memory"]=memory()
        status="DIAGNOSTIC_COMPLETE_PENDING_READONLY_AUDIT"
    except BaseException as exc:
        error=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        emit(out/"completion.json",dict(status=status,error=error,request_sha256=q["digest"],
            counters=counters,report=report,wall_s=time.monotonic()-started))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("sha256")
    parser.add_argument("--child",action="store_true",help=argparse.SUPPRESS)
    args=parser.parse_args()
    b=(HERE/"PV1_CB_P0_ADA_C_GRAD_request_v1.json").read_bytes()
    check(digest(b)==args.sha256,"request SHA256")
    q=json.loads(b)
    check(q["schema"]=="PV1_CB_P0_ADA_C_GRAD_ONCE_V1" and q["automatic_retry"] is False
          and q["counts"]==dict(forward_train=1,forward_eval=0,backward=1,step=0),"diagnostic contract")
    env=q["readiness"]["environment"]
    check(HERE==Path(q["install_root"]) and socket.gethostname()==env["host"]
          and Path(sys.executable).resolve()==Path(env["python"]["path"]),"launch identity")
    check(not Path(q["output"]).exists() and shutil.disk_usage(HERE).free>=q["limits"]["disk_min_bytes"],
          "output path or disk")
    gpu=subprocess.check_output(["nvidia-smi","--query-gpu=uuid,driver_version",
                                 "--format=csv,noheader,nounits"],text=True).strip().split(", ")
    check(gpu==[env["gpu"][0],env["gpu"][2]],"GPU or driver changed")
    check(not subprocess.check_output(["nvidia-smi","--query-compute-apps=pid",
                                       "--format=csv,noheader,nounits"],text=True).strip(),"GPU active")
    for item in [env["python"],*env["ops"].values(),*q["assets"],*q["payload"]]:
        exact(item)
    if not args.child:
        subprocess.run([sys.executable,"-I","-B",str(Path(__file__)),args.sha256,"--child"],
                       timeout=q["limits"]["hard_wall_s"],check=True)
        return
    sys.path[:0]=[str(HERE),str(ROOT),q["provider_root"]]
    run(q | {"digest":args.sha256})


if __name__=="__main__":
    main()
