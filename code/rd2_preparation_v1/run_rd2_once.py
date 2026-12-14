"""RD-2 paired C-fold update under the new-device contract."""
import json
import os
import random
import runpy
import shutil
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

HOME = Path("/home/jovyan")
STAGE = HOME / "pv_ssm_a3_rd2_vpnyvv_inputs_v1"
OUT = Path("/tmp/pv_ssm_a3_rd2_vpnyvv_results_v1")
CONTROL = HOME / "pv_ssm_a3_rd2_vpnyvv_control_v1"
RD1 = HOME / "pv_ssm_a3_rd1_vpnyvv_inputs_v1"
PREFIX = Path("/opt/conda/envs/adapointr-mamba")
BOUND = 6 << 30


def checkpoint(path, state, p0c, torch):
    partial = path.with_suffix(".part")
    pin = p0c["write_checkpoint"](partial,state,torch)
    assert pin["bytes"] <= 1_260_000_000
    if os.name == "nt":
        partial.rename(path)
    else:
        os.link(partial,path)
        partial.unlink()
    assert p0c["sha_file"](path) == pin["sha256"]
    return pin


def isolate_step3(observer, modules, arrays):
    for kind in ("chamfer","mst"):
        fn=modules[kind].forward
        def wrap(*args, f=fn, key=kind):
            result=f(*args)
            data=result if key=="chamfer" else (args[2],args[3],args[7])
            block=arrays.setdefault(key,[])
            block.append([t.detach().cpu().clone() for t in data])
            return result
        observer.enter_context(patch.object(modules[kind],"forward",wrap))


def lane(role):
    if role == "continuous":
        return (1,2,3)
    if role == "restore":
        return (3,)
    raise ValueError("unknown lane")


def worker(q, role, rd):
    p0c=runpy.run_path(str(rd["exact"](q["p0c_helpers"])))
    p0b=runpy.run_path(str(rd["exact"](q["p0b_entry"])))
    construct=p0b["construct"]
    construct.__globals__.update(P0A=RD1/"p0a",CDZ=RD1/"cdz")
    build,modules,cdz=construct(q)
    contract=p0b["contract"]
    rd["need"](Path(contract.__file__).resolve()==rd["exact"](q["p0b_contract"]),"objective origin")
    import numpy as np
    import torch
    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    random.seed(2026120801); np.random.seed(2026120801)
    torch.manual_seed(2026120801); torch.cuda.manual_seed_all(2026120801)
    model=build()
    opt=p0c["optimizer"](model,torch)
    write=rd["stable_json"]; need=rd["need"]
    def summary():
        return dict(parameters=p0c["digest"](model.named_parameters()),
                    buffers=p0c["digest"](model.named_buffers()),
                    grid=p0c["digest"]([("grid",model.upsample_net.folding_seed)]),
                    rng=p0c["rng_digest"](torch,np))
    write(OUT/(role+"_initial.json"),summary())
    need(summary()==q["expected_init"],"initial")
    need(rd["group_names"](model,opt)==q["parameter_groups"] and all(x.training for x in model.modules()),"mode/groups")
    start=OUT/"continuous2"/"step2.pt"
    if role=="restore":
        need((OUT/"continuous3"/"done.json").is_file(),"continuous step3 completion")
        facts=json.loads((start.parent/"checkpoint.json").read_bytes())
        need(start.stat().st_size==facts["bytes"] and rd["sha"](start)==facts["sha256"],"new step2 hash")
        cp=torch.load(start,map_location="cpu",weights_only=True,mmap=True)
        p0c["restore"](model,opt,cp,q["steps"][1],torch,np)
        rd["exact_tree"](p0c["snapshot"](model,opt,q["steps"][1],cp["loss"],torch,np),cp,torch)
        del cp
    for i in lane(role):
        identity=q["steps"][i-1]
        folder=OUT/(role+str(i))
        folder.mkdir()
        p0c["publish_step_attempt"](folder/"attempt.json",identity)
        cases=[contract.load_pair(q["inputs"][k]) for k in identity["case_ids"]]
        d,g=[torch.from_numpy(np.stack(t)).cuda().contiguous() for t in zip(*cases)]
        before=summary()
        write(folder/"before.json",before)
        if role=="restore":
            base_before=json.loads((OUT/"continuous3"/"before.json").read_bytes())
            need(before==base_before,"paired step3 pre-state")
        torch.cuda.reset_peak_memory_stats()
        traces={}
        with ExitStack() as observers:
            if i==3: isolate_step3(observers,modules,traces)
            counts,coords=rd["train_backward"](model,opt,d,g,contract.objective,cdz,modules,torch,folder)
        if i==3:
            traces["coords"]={k:t.detach().cpu() for k,t in coords.items()}
            with (folder/"geometry.pt").open("xb") as f:
                torch.save(traces,f)
                f.flush()
                os.fsync(f.fileno())
            need((folder/"geometry.pt").stat().st_size <= 64<<20,"geometry file cap")
            raw=rd["write_gradients"](folder/"raw_gradients.pt",model,coords,torch)
        else:
            raw=dict(missing=[k for k,p in model.named_parameters() if p.requires_grad and p.grad is None],
                     nonfinite=[k for k,p in model.named_parameters() if p.grad is not None and not bool(torch.isfinite(p.grad).all())])
            need(all(t.grad is not None and bool(torch.isfinite(t.grad).all()) for t in coords.values()),"coordinate gradients")
        write(folder/"gradient_guard.json",dict(raw=raw,calls=counts))
        need(not raw["missing"] and not raw["nonfinite"] and all(x==2 for x in counts.values()),"gradient/native guard")
        clip=float(torch.nn.utils.clip_grad_norm_(model.parameters(),10.,error_if_nonfinite=True))
        if i==3:
            clipped=rd["write_gradients"](folder/"clipped_parameter_gradients.pt",model,{},torch)
            write(folder/"clipped.json",dict(clip_norm=clip,**clipped))
            need(not clipped["missing"] and not clipped["nonfinite"],"clipped gradients")
        resource(torch)
        write(folder/"submitted.json",dict(identity=identity,updates_submitted=1))
        opt.step()
        torch.cuda.synchronize()
        need(len(opt.state)==sum(p.requires_grad for p in model.parameters())
             and all(float(x["step"])==i for x in opt.state.values()),"AdamW steps")
        need(all(bool(torch.isfinite(x[k]).all()) for x in opt.state.values()
                 for k in ("exp_avg","exp_avg_sq")),"finite AdamW")
        need(all(not x.is_floating_point() or bool(torch.isfinite(x).all())
                 for x in model.state_dict().values()),"finite model state")
        free=resource(torch)
        loss=json.loads((folder/"objective.json").read_bytes())["totals"][0]
        opt.zero_grad(set_to_none=True)
        p0c["clear_transient"](model)
        after=summary()
        need(before["parameters"]!=after["parameters"],"update evidence")
        write(folder/"after.json",dict(digests=after,resource=free))
        if i in (2,3):
            state=p0c["snapshot"](model,opt,identity,loss,torch,np)
            cpath=folder/f"step{i}.pt"
            pin=checkpoint(cpath,state,p0c,torch)
            write(folder/"checkpoint.json",pin)
        p0c["check_step_budget"](folder/"attempt.json",180)
        write(folder/"done.json",dict(forward=1,backward=1,updates=1))
        del coords,traces,d,g,cases
    if role=="restore":
        reference=OUT/"continuous3"/"step3.pt"
        observed=OUT/"restore3"/"step3.pt"
        for f in (reference,observed):
            j=json.loads((f.parent/"checkpoint.json").read_bytes())
            need(f.stat().st_size==j["bytes"] and rd["sha"](f)==j["sha256"],"terminal checkpoint readback")
        a,b=[torch.load(p,map_location="cpu",weights_only=True,mmap=True) for p in (observed,reference)]
        try:
            result=p0c["comparison"](a,b,torch)
        except ValueError as exc:
            write(OUT/"original_gate.json",dict(status="FAIL",first_gate_error=str(exc)))
            raise
        write(OUT/"original_gate.json",dict(status="PASS",comparison=result))


def resource(torch):
    f,t=torch.cuda.mem_get_info()
    assert f>=max(2<<30,(t+9)//10)
    assert shutil.disk_usage(HOME).free>=8<<30
    return dict(free=f,total=t,allocated=torch.cuda.max_memory_allocated(),reserved=torch.cuda.max_memory_reserved())


def main():
    assert len(sys.argv) in (3,4)
    request=Path(sys.argv[1])
    assert request.parent==STAGE and request.resolve()==request
    q=json.loads(request.read_bytes())
    assert q["schema"]=="SSM_A3_RD2_NEW_GPU_V1" and q["status"]=="AWAITING_EXPLICIT_EXECUTION_AUTHORIZATION"
    assert q["forward"]==q["backward"]==q["updates"]==4 and q["output"]==str(OUT)
    assert [(s["fold"],s["step"],len(set(s["case_ids"]))) for s in q["steps"]]==[("C",i,8) for i in (1,2,3)]
    assert set(q["inputs"])=={n for s in q["steps"] for n in s["case_ids"]}
    rd_path=Path(q["rd1_helpers"]["path"])
    assert rd_path==RD1/"run_rd1_once.py"
    import hashlib
    assert hashlib.sha256(rd_path.read_bytes()).hexdigest()==q["rd1_helpers"]["sha256"]
    rd=runpy.run_path(str(rd_path)); need=rd["need"]; write=rd["stable_json"]
    need(rd["sha"](request)==sys.argv[2] and rd["exact"](q["entry"])==Path(__file__),"request/entry")
    need(Path(sys.executable).resolve()==rd["exact"](q["interpreter"]),"interpreter")
    if len(sys.argv)==4:
        need(os.environ.pop("RD2_PARENT",None)==str(os.getppid()) and "CUBLAS_WORKSPACE_CONFIG" not in os.environ,"child")
        worker(q,sys.argv[3],rd);return
    import socket
    need(socket.gethostname()==rd["HOST"] and os.getuid()==1000 and HOME.stat().st_dev==q["mount_device"],"host")
    need(not os.path.lexists(OUT) and not os.path.lexists(CONTROL),"fresh output")
    need(Path("/tmp").resolve()==Path("/tmp") and Path("/tmp").stat().st_dev==q["scratch_device"]
         and Path("/tmp").stat().st_dev!=HOME.stat().st_dev,"scratch mount")
    need(shutil.disk_usage("/tmp").free>=BOUND+(8<<30) and shutil.disk_usage(HOME).free>=(8<<30)+(16<<20),"space")
    for a in q["asset_pins"]:rd["exact"](a)
    gpu=subprocess.check_output(["/usr/bin/nvidia-smi","--query-gpu=uuid,compute_cap,driver_version,memory.free","--format=csv,noheader,nounits"],text=True).strip().split(", ")
    active=subprocess.check_output(["/usr/bin/nvidia-smi","--query-compute-apps=pid","--format=csv,noheader,nounits"],text=True).strip()
    need(gpu[:3]==rd["GPU"] and int(gpu[3])>=20480 and not active,"GPU")
    cg=Path("/sys/fs/cgroup/memory")
    need(int((cg/"memory.limit_in_bytes").read_text())-int((cg/"memory.usage_in_bytes").read_text())>=12<<30,"RAM")
    OUT.mkdir(mode=0o700);CONTROL.mkdir(mode=0o700);scratch=OUT/"scratch";scratch.mkdir()
    p0c=runpy.run_path(str(rd["exact"](q["p0c_helpers"])))
    cuda="/usr/local/cuda-11.8"
    env=dict(RD2_PARENT=str(os.getpid()),PATH=f"{PREFIX}/bin:{cuda}/bin:/usr/bin:/bin",
             LD_LIBRARY_PATH=f"{PREFIX}/lib/python3.10/site-packages/torch/lib:{cuda}/lib64:{PREFIX}/lib",
             HOME=str(scratch),TMPDIR=str(scratch),XDG_CACHE_HOME=str(scratch),CUDA_VISIBLE_DEVICES=gpu[0],CUDA_CACHE_DISABLE="1",MPLBACKEND="Agg")
    write(CONTROL/"start.json",dict(request_sha256=sys.argv[2],gpu=gpu,output=str(OUT)))
    begin=time.monotonic()
    try:
        for role in ("continuous","restore"):
            start=time.monotonic()
            with (CONTROL/(role+".log")).open("xb") as log, subprocess.Popen(
                [sys.executable,"-I","-S","-B",__file__,str(request),sys.argv[2],role],
                env=env,stdout=log,stderr=subprocess.STDOUT) as proc:
                try:
                    while proc.poll() is None:
                        need(time.monotonic()-start<900 and time.monotonic()-begin<2700,"time budget")
                        need(shutil.disk_usage("/tmp").free>=8<<30,"scratch free")
                        for i in lane(role):
                            folder=OUT/(role+str(i))
                            if (folder/"attempt.ready").exists() and not (folder/"done.json").exists():
                                p0c["check_step_budget"](folder/"attempt.json",180)
                        time.sleep(.2)
                    need(proc.returncode==0,"worker exit "+role)
                finally:
                    if proc.poll() is None:proc.kill();proc.wait()
        write(CONTROL/"completion.json",dict(status="PASS",forward=4,backward=4,updates=4))
    except Exception as exc:
        write(CONTROL/"completion.json",dict(status="FAIL",error=str(exc),output=str(OUT)))
        raise


if __name__=="__main__":
    main()
