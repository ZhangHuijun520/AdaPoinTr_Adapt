"""Single-attempt 3,900-step Ada8-DN_D training with a frozen Fold D ledger."""
import argparse
from collections import Counter
import hashlib
import io
import importlib
import json
import os
from pathlib import Path
import random
import shutil
import socket
import subprocess
import sys
import time
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
REQUEST="PV1_CB_ADA8_DN_D_mrb8dn_request_v1.json"
ARM="Ada8-DN"
COUNTS=dict(forward=3900,backward=3900,clip=3900,step=3900,lr_scheduler=100,bn_scheduler=100)


def require(test,message):
    if not test:
        raise ValueError(message)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def exact(pin):
    p=Path(pin["path"])
    require(p.resolve(strict=True)==p and p.is_file(),f"asset path: {p}")
    b=p.read_bytes()
    require((len(b),sha(b))==(pin["bytes"],pin["sha256"]),f"asset identity: {p}")
    return b


def emit(path,value):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(value,f,indent=2,allow_nan=False)
        f.flush()
        os.fsync(f.fileno())


def read_per_arm_exposure(pin, steps, exposures, dropped):
    ledger=json.loads(exact(pin))
    require(isinstance(ledger,dict) and set(ledger)=={"paired_totals","per_arm"},
            "exposure ledger envelope")
    paired=ledger["paired_totals"]
    require(isinstance(paired,dict) and set(paired)=={"steps","exposures","dropped_positions"}
            and all(type(value) is int and value>=0 for value in paired.values()),
            "historical paired exposure metadata")
    per_arm=ledger["per_arm"]
    maps=("by_case","by_source","dropped_by_case")
    totals=dict(epochs=100,batches=steps,exposures=exposures,dropped_positions=dropped)
    overlap=("br_ho_exposures","br_ho_dropped")
    require(isinstance(per_arm,dict) and set(per_arm)==set(maps)|set(totals)|set(overlap),
            "per-arm exposure schema")
    require(all(type(per_arm[k]) is int and per_arm[k]==value for k,value in totals.items())
            and all(type(per_arm[k]) is int and per_arm[k]>=0 for k in overlap),
            "per-arm exposure totals")
    for k in maps:
        values=per_arm[k]
        require(isinstance(values,dict) and all(isinstance(case,str) and type(count) is int
                and count>=0 for case,count in values.items()),f"per-arm exposure map: {k}")
    return per_arm


def verify_exposure(exposure, ids, seen, sources, dropped, message):
    require(dict(seen)==exposure["by_case"] and dict(sources)==exposure["by_source"]
            and {k:dropped[k] for k in ids}==exposure["dropped_by_case"],message)


def verify_order(order, roster, exposure):
    ids=[r["case_id"] for r in roster]
    require(order["case_ids"]==ids and len(ids)==len(set(ids))==315,"ordered training roster")
    by_id={r["case_id"]:r for r in roster}
    require(len({r["source_id"] for r in roster})==63,"source count")
    require(len(order["epochs"])==100,"epoch count")
    seen,groups,drops=Counter(),Counter(),Counter()
    for epoch,row in enumerate(order["epochs"]):
        batches=row["batches"]
        require(row["epoch"]==epoch and len(batches)==39 and len(row["dropped"])==3
                and all(len(batch)==8 for batch in batches),"batch/dropped count")
        ordered=sum(batches,[])
        require(len(set(ordered+row["dropped"]))==315 and set(ordered+row["dropped"])==set(ids),"epoch membership")
        seen.update(ordered)
        groups.update(by_id[x]["source_id"] for x in ordered)
        drops.update(row["dropped"])
    verify_exposure(exposure, ids, seen, groups, drops, "expected exposure")
    return by_id


def parse_points(blob,r,np):
    with np.load(io.BytesIO(blob),allow_pickle=False) as z:
        require(set(z.files)=={"partial","implant"},"point payload schema")
        a,b=z["partial"],z["implant"]
    for x,k in ((a,"d8_row_bytes_sha256"),(b,"g8_row_bytes_sha256")):
        require(x.shape==(8192,3) and x.dtype==np.float32 and np.isfinite(x).all()
                and sha(x.tobytes())==r[k],"coordinate row identity")
    return a,b


def configure(torch,model):
    groups=[[],[]]
    names=[[],[]]
    for n,p in model.named_parameters():
        require(p.requires_grad and p.dtype==torch.float32,"Ada parameter contract")
        idx=int(not (p.ndim==1 or n.endswith(".bias") or getattr(p,"_no_weight_decay",False)))
        groups[idx].append(p)
        names[idx].append(n)
    opt=torch.optim.AdamW([dict(params=groups[0],weight_decay=0.),dict(params=groups[1],weight_decay=.0005)],
                          lr=.0001,betas=(.9,.999),eps=1e-8,amsgrad=False,foreach=None,fused=None)
    sched=torch.optim.lr_scheduler.LambdaLR(opt,lambda e:max(.9**(e/21),.02))
    return opt,sched,names


def state_digest(state):
    h=hashlib.sha256()
    for k,v in sorted(state.items()):
        a=v.detach().cpu().contiguous().numpy()
        h.update(k.encode()+b"\0"+str(a.dtype).encode()+repr(a.shape).encode()+b"\0"+a.tobytes())
    return h.hexdigest()


def checkpoint(path,value,torch):
    with path.open("xb") as f:
        torch.save(value,f)
        f.flush()
        os.fsync(f.fileno())
    h=hashlib.sha256()
    with path.open("rb") as f:
        for data in iter(lambda:f.read(1<<20),b""):
            h.update(data)
    return dict(name=path.name,bytes=path.stat().st_size,sha256=h.hexdigest())


def train_step(model,cd,opt,d,g,index,torch,cb,guard,counts):
    opt.zero_grad(set_to_none=True)
    counts["forward"]+=1
    result=cb.normalize_output(ARM,model(d),True)
    require(torch.isfinite(result.coarse).all().item() and torch.isfinite(result.dense).all().item(),"nonfinite model output")
    total,parts=cb.loss(ARM,model,result,g,index,cd)
    require(torch.isfinite(total).item(),"nonfinite loss")
    counts["backward"]+=1
    total.backward()
    params=guard(ARM,model,torch)
    norm=torch.nn.utils.clip_grad_norm_(params,10.,error_if_nonfinite=True)
    counts["clip"]+=1
    opt.step()
    counts["step"]+=1
    return dict(loss=float(total.detach()),loss_auxiliary=float(parts["auxiliary"].detach()),
                loss_reconstruction=float(parts["reconstruction"].detach()),
                grad_norm_before_clip=float(norm))


def rng_state(torch,np):
    return dict(python=random.getstate(),numpy=np.random.get_state(),
                torch_cpu=torch.get_rng_state(),torch_cuda=torch.cuda.get_rng_state_all())


def run(q,order,roster,exposure):
    import numpy as np
    import torch
    import cb_adapter as cb
    import gradient_guard
    from extensions import chamfer_dist

    env=q["gpu_environment"]
    root=Path(q["model_root"])
    require(Path(cb.__file__).resolve()==root/"cb_adapter.py"
            and Path(gradient_guard.__file__).resolve()==Path(q["guard_path"])
            and Path(chamfer_dist.__file__).resolve()==root/"extensions/chamfer_dist/__init__.py"
            and chamfer_dist.chamfer is None,"runtime source identity or Chamfer backend")
    require(str(torch.__version__)==env["torch_version"] and torch.version.cuda==env["cuda_build"]
            and Path(torch.__file__).resolve()==Path(env["ops"]["torch"]["path"])
            and Path(torch._C.__file__).resolve()==Path(env["ops"]["torch_binary"]["path"]),"Torch runtime")
    with patch("torch.utils.cpp_extension.load",side_effect=RuntimeError("PointNet2 JIT prohibited")):
        from pointnet2_ops import pointnet2_utils
    fps=pointnet2_utils.furthest_point_sample
    provider=sys.modules[getattr(fps,"__self__",fps).__module__]
    require(Path(pointnet2_utils.__file__).resolve()==Path(env["ops"]["pointnet2"]["path"])
            and Path(provider.__file__).resolve()==Path(env["ops"]["fps_provider"]["path"]),
            "PointNet2 provider identity")
    for name,record in env["ops"].items():
        if name.startswith("pointnet2") and record["path"].endswith(".so"):
            require(name in sys.modules and Path(sys.modules[name].__file__).resolve()==Path(record["path"]),
                    "PointNet2 extension origin")
    for name in ("numpy","yaml","timm","easydict","einops"):
        dependency=importlib.import_module(name)
        require(Path(dependency.__file__).resolve()==Path(env["ops"][name]["path"]),f"dependency origin: {name}")
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    torch.backends.cudnn.deterministic=True
    require(torch.cuda.device_count()==1,"one device")
    total=torch.cuda.get_device_properties(0).total_memory
    minimum=max(2<<30,int(total*.10))
    out=Path(q["output"])
    start=time.monotonic()

    def resources():
        torch.cuda.synchronize()
        free,_=torch.cuda.mem_get_info()
        require(free>=minimum and time.monotonic()-start<q["limits"]["worker_wall_s"],"resource guard")
        return free

    resources()
    out.mkdir(exist_ok=False)
    emit(out/"attempt.json",dict(request_sha256=q["digest"],automatic_retry=False))
    counts=dict.fromkeys(COUNTS,0)
    try:
        by_id=verify_order(order,roster,exposure)
        exact(q["order"])
        with (out/"order_plan.json").open("xb") as f:
            f.write(exact(q["order"]))
        seed=q["seed"]
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        model=cb.construct(ARM).cuda().train()
        cd=chamfer_dist.ChamferDistanceL1(ignore_zeros=False)
        model.loss_func=cd
        opt,sched,groups=configure(torch,model)
        init=checkpoint(out/"init.pth",{"base_model":model.state_dict(),"seed":seed},torch)
        saved=torch.load(out/"init.pth",map_location="cpu",weights_only=True)
        model_hash=state_digest(model.state_dict())
        require(saved["seed"]==seed and state_digest(saved["base_model"])==model_hash,"initial state readback")
        del saved
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        rng=checkpoint(out/"rng_start.pth",rng_state(torch,np),torch)
        emit(out/"initialization.json",dict(initial_checkpoint=init,rng_start=rng,seed=seed,
          state_sha256=model_hash,optimizer_groups=groups))
        seen,groups_count,dropped=Counter(),Counter(),Counter()
        torch.cuda.reset_peak_memory_stats()
        with (out/"metrics.jsonl").open("x",encoding="utf-8",newline="\n") as log:
            for epoch,row in enumerate(order["epochs"]):
                bn=max(.9*.5**(epoch/21),.01)
                for module in model.modules():
                    if isinstance(module,torch.nn.modules.batchnorm._BatchNorm):
                        module.momentum=bn
                counts["bn_scheduler"]+=1
                for i,ids in enumerate(row["batches"]):
                    step_start=time.monotonic()
                    resources()
                    batch=[]
                    for cid in ids:
                        r=by_id[cid]
                        batch.append(parse_points(exact(dict(path=r["remote_path"],bytes=r["bytes"],sha256=r["sha256"])),r,np))
                    partial,target=(torch.from_numpy(np.stack(v)).cuda() for v in zip(*batch))
                    z=train_step(model,cd,opt,partial,target,counts["step"],torch,cb,gradient_guard.gradient_parameters,counts)
                    sources=[by_id[cid]["source_id"] for cid in ids]
                    seen.update(ids)
                    groups_count.update(sources)
                    free=resources()
                    event=dict(step=counts["step"],epoch=epoch,batch=i,case_ids=ids,source_ids=sources,
                               LR=[g["lr"] for g in opt.param_groups],BN_momentum=bn,
                               optimizer_step_committed=True,clip_max_norm=10,elapsed_s=time.monotonic()-step_start,
                               gpu_free=free,gpu_peak_allocated=torch.cuda.max_memory_allocated(),
                               gpu_peak_reserved=torch.cuda.max_memory_reserved(),**z)
                    log.write(json.dumps(event,allow_nan=False)+"\n")
                    log.flush()
                dropped.update(row["dropped"])
                sched.step()
                counts["lr_scheduler"]+=1
        require(counts==COUNTS,"completed step counts")
        verify_exposure(exposure, by_id, seen, groups_count, dropped, "actual exposure")
        emit(out/"exposure.json",dict(by_case=seen,by_source=groups_count,dropped_by_case={k:dropped[k] for k in by_id}))
        resources()
        final=checkpoint(out/"ckpt-last.pth",dict(base_model=model.state_dict(),optimizer=opt.state_dict(),
          scheduler=sched.state_dict(),rng=rng_state(torch,np),epoch=99,updates=3900,seed=seed,fold="D",arm=ARM,
          request_sha256=q["digest"]),torch)
        resources()
        emit(out/"completion.json",dict(status="COMPLETE_PENDING_READONLY_AUDIT",request_sha256=q["digest"],
            pcn_audit_sha256=q["pcn_audit_sha256"],counts=counts,elapsed_s=time.monotonic()-start,exposures=sum(seen.values()),dropped=sum(dropped.values()),
            checkpoint=final,model_state_sha256=state_digest(model.state_dict()),evaluation_calls=0))
    except BaseException as exc:
        emit(out/"failure.json",dict(status="FAILED_STOP_NO_RETRY",request_sha256=q["digest"],
                                    counts=counts,error=f"{type(exc).__name__}: {exc}",elapsed_s=time.monotonic()-start))
        raise


def main():
    p=argparse.ArgumentParser()
    p.add_argument("sha256")
    p.add_argument("--child",action="store_true",help=argparse.SUPPRESS)
    a=p.parse_args()
    raw=(HERE/REQUEST).read_bytes()
    require(sha(raw)==a.sha256,"request SHA256")
    q=json.loads(raw)
    require(q["schema"]=="PV1_CB_ADA8_DN_D_3900_ONCE_V1" and q["automatic_retry"] is False
            and q["counts"]==COUNTS and (q["fold"],q["arm"],q["steps"])==("D",ARM,3900),
            "training identity")
    env=q["gpu_environment"]
    require(HERE==Path(q["install_root"]) and socket.gethostname()==env["host"]
            and Path(sys.executable).resolve()==Path(env["python"]["path"]),"process identity")
    require(not os.path.lexists(q["output"]) and shutil.disk_usage(HERE).free>=q["limits"]["disk_min_bytes"],"output/disk")
    device=subprocess.check_output(["nvidia-smi","--query-gpu=uuid,driver_version","--format=csv,noheader,nounits"],
                                   text=True).strip().split(", ")
    require(device==[env["gpu"][0],env["gpu"][2]],"GPU identity")
    require(not subprocess.check_output(["nvidia-smi","--query-compute-apps=pid","--format=csv,noheader,nounits"],
                                       text=True).strip(),"GPU in use")
    for record in [env["python"],*q["reused_assets"],*q["payload"]]:
        exact(record)
    order,roster=[json.loads(exact(q[k])) for k in ("order","roster")]
    exposure=read_per_arm_exposure(q["exposure"],q["steps"],q["expected_exposures"],q["expected_dropped"])
    verify_order(order,roster,exposure)
    pair=json.loads(exact(q["pcn_pair_receipt"]))
    require(pair["status"]=="PCN8_D_TRAINING_FREEZE_PAIR_BINDING"
            and pair["status"]==q["pair_status"] and pair["seed"]==q["seed"]
            and pair["pcn_audit_sha256"]==q["pcn_audit_sha256"]
            and all(pair[key]==q[key] for key in ("order","roster","exposure"))
            and pair["observed_counts"]==COUNTS
            and (pair["observed_exposures"],pair["observed_dropped"])==(q["expected_exposures"],q["expected_dropped"]),
            "PCN8_D pairing receipt")
    if not a.child:
        for row in roster:
            exact(dict(path=row["remote_path"],bytes=row["bytes"],sha256=row["sha256"]))
        subprocess.run([sys.executable,"-I","-B",str(Path(__file__)),a.sha256,"--child"],
                       timeout=q["limits"]["hard_wall_s"],check=True)
        return
    sys.path[:0]=[str(HERE),q["model_root"],str(Path(q["guard_path"]).parent),q["provider_root"]]
    run(q|{"digest":a.sha256},order,roster,exposure)


if __name__=="__main__":
    main()
