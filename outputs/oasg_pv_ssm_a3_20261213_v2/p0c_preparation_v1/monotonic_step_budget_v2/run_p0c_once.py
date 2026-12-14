"""P0C isolated AdamW steps and separate-process checkpoint replay."""
import hashlib
import json
import os
import random
import runpy
import shutil
import socket
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path, PurePosixPath
from unittest.mock import patch

HOME = Path("/home/jovyan")
STAGE = HOME / "pv_ssm_a3_p0c_inputs_v2"
OUT = HOME / "pv_ssm_a3_p0c_results_v2"
REQUEST = "SSM_A3_P0C_CUDA_request_v2.json"
SCOPE = dict(original_steps=10,replay_steps=2,total_steps=12,train_forward=12,backward=12,
             eval_forward=2,post_fps=2,case_exposures=96,retry=False)
SEED = 2026120801


def need(ok, label):
    if not ok:
        raise ValueError(label)


def sha_file(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(4 << 20), b""):
            h.update(block)
    return h.hexdigest()


def exact(pin):
    p = Path(pin["path"])
    need(p.is_file() and p.resolve()==p and p.stat().st_size==pin["bytes"]
         and sha_file(p)==pin["sha256"], "asset " + str(p))
    return p


def write(p, value):
    text = json.dumps(value, sort_keys=True, allow_nan=False)
    with p.open("x",encoding="utf-8") as f:
        f.write(text+"\n")


def publish_step_attempt(path, identity):
    """Publish a complete marker without replacing any prior marker."""
    write(path, dict(identity, started_monotonic_ns=time.monotonic_ns()))
    with path.with_suffix(".ready").open("xb"):
        pass


def check_step_budget(marker, seconds):
    attempt = json.loads(marker.read_bytes())
    started = attempt.get("started_monotonic_ns")
    now = time.monotonic_ns()
    need(type(started) is int and 0 < started <= now, "step monotonic clock marker")
    need(now - started <= seconds * 1_000_000_000, "step budget")


def validate(q):
    need(q["schema"]=="SSM_A3_P0C_CUDA_V1" and q["status"]=="AWAITING_EXPLICIT_EXECUTION_AUTHORIZATION"
         and q["scope"]==SCOPE and q["seed"]==SEED and q["proxy_accepted"] is True, "request contract")
    h=PurePosixPath("/home/jovyan")
    need(q["stage"]==str(h/STAGE.name) and q["output"]==str(h/OUT.name)
         and q["budgets"]==dict(wall_seconds=3600,worker_seconds=900,step_seconds=180,
                               min_free_gpu_mib=20480,min_disk_bytes=8<<30,min_ram_bytes=12<<30), "bounds")
    need(set(q["schedule"])==set(q["expected_init"])==set(q["eval"])=={"C","D"}, "folds")
    keys=set()
    for fold in ("C","D"):
        rows=q["schedule"][fold]
        need(len(rows)==5 and len(set(tuple(row["ids"]) for row in rows))==5,"five batches")
        directory=h/"adapointr_work"/"PoinTr"/"data"/f"bcsp_geov1_fold{fold.lower()}_8192_seed0_v1"/"points"
        for row in rows:
            need(len(row["ids"])==len(set(row["ids"]))==8,"batch size")
            for case in row["ids"]:
                key=fold+"/"+case
                need(case.startswith("train__") and PurePosixPath(q["inputs"][key]["path"])==directory/(case+"_8192.npz"),
                     "train-only file")
                keys.add(key)
        ev=q["eval"][fold]
        need(ev["case_id"]=="train__000__bilateral" and ev["shape"]==[1,8192,3] and ev["bytes"]==98304
             and PurePosixPath(ev["path"])==h/"pv_ssm_a3_p0a_inputs_v1"/"d_only"/"train__000__bilateral.f32",
             "D-only eval binding")
    need(keys==set(q["inputs"]), "input whitelist")


def smi(k):
    return subprocess.check_output(["/usr/bin/nvidia-smi","--query-"+k,"--format=csv,noheader,nounits"],
                                   text=True,timeout=10).strip()


def runtime_pins(q):
    return [q[k] for k in ("interpreter","p0b_entry","p0b_contract","resolver","abi_completion","cdz")]+[
        val for k in ("sources","modules","support","inputs","eval") for val in q[k].values()]


def preflight(q):
    need(socket.gethostname()==q["host"] and os.getuid()==1000 and HOME.stat().st_dev==q["mount_dev"],
         "host identity")
    need(STAGE.resolve()==STAGE and not os.path.lexists(OUT)
         and exact(q["entry"])==Path(__file__).resolve() and exact(q["interpreter"])==Path(sys.executable).resolve(),
         "entry and output")
    for p in runtime_pins(q):
        exact(p)
    gpu=smi("gpu=uuid,compute_cap,driver_version,memory.free").split(", ")
    cg=Path("/sys/fs/cgroup/memory")
    ram=int((cg/"memory.limit_in_bytes").read_text())-int((cg/"memory.usage_in_bytes").read_text())
    disk=shutil.disk_usage(HOME).free
    b=q["budgets"]
    need(gpu[:3]==q["gpu"] and int(gpu[3])>=b["min_free_gpu_mib"] and not smi("compute-apps=pid")
         and ram>=b["min_ram_bytes"] and disk>=b["min_disk_bytes"], "resources")
    return dict(gpu=gpu,ram=ram,disk=disk)


def optimizer(model, torch):
    yes,no=[],[]
    for name, p in model.named_parameters():
        if p.requires_grad:
            no_decay=p.ndim==1 or name.endswith(".bias") or getattr(p,"_no_weight_decay",False)
            (no if no_decay else yes).append(p)
    return torch.optim.AdamW([dict(params=no,weight_decay=0.),dict(params=yes,weight_decay=.0005)],
                             lr=.0001,betas=(.9,.999),eps=1e-8,amsgrad=False,foreach=None,fused=None)


def rng_state(torch,np):
    kind, values, offset, gaussian, cached = np.random.get_state()
    return dict(python=random.getstate(),numpy=(kind,values.tolist(),offset,gaussian,cached),
                cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state() if torch.cuda.is_available() else None)


def rng_restore(state,torch,np):
    random.setstate(state["python"])
    kind,values,offset,gaussian,cached=state["numpy"]
    np.random.set_state((kind,np.asarray(values,np.uint32),offset,gaussian,cached))
    torch.set_rng_state(state["cpu"])
    if state["cuda"] is not None:
        torch.cuda.set_rng_state(state["cuda"])


def digest(pairs):
    h=hashlib.sha256()
    for name,t in pairs:
        h.update(json.dumps([name,str(t.dtype),list(t.shape)]).encode())
        h.update(t.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def rng_digest(torch,np):
    return dict(cpu=digest([("cpu",torch.get_rng_state())]),cuda=digest([("cuda",torch.cuda.get_rng_state())]),
                python=hashlib.sha256(repr(random.getstate()).encode()).hexdigest(),
                numpy=hashlib.sha256(repr(np.random.get_state()).encode()).hexdigest())


def snapshot(model,opt,identity,loss,torch,np):
    return dict(model=model.state_dict(),optimizer=opt.state_dict(),
                grid=model.upsample_net.folding_seed, rng=rng_state(torch,np),identity=identity,loss=loss)


def clear_transient(model):
    for m in model.modules():
        if type(m).__name__=="AdaptiveInstanceNorm1d":
            m.weight=m.bias=None
    for k in ("pred_coarse_point","pred_dense_point"):
        if hasattr(model,k):
            delattr(model,k)


def restore(model,opt,state,identity,torch,np):
    need(state["identity"]==identity,"checkpoint batch/step identity")
    model.load_state_dict(state["model"],strict=True)
    opt.load_state_dict(state["optimizer"])
    clear_transient(model)
    with torch.no_grad():
        model.upsample_net.folding_seed.copy_(state["grid"])
    rng_restore(state["rng"],torch,np)


def comparison(left,right,torch):
    metrics={}
    def visit(a,b,path):
        if isinstance(a,torch.Tensor):
            need(isinstance(b,torch.Tensor) and a.shape==b.shape and a.dtype==b.dtype,path+" tensor identity")
            if not a.is_floating_point() or path.startswith("rng.") or path.endswith(".step"):
                need(torch.equal(a.detach().cpu(),b.detach().cpu()),path+" exact")
                return
            a,b=a.detach().cpu().double(),b.detach().cpu().double()
            diff=a-b
            maximum=float(diff.abs().max()) if diff.numel() else 0.
            relative=float(diff.norm()/max(float(b.norm()),1e-8))
            metrics[path]=[maximum,relative]
            need(maximum<=1e-4 and relative<=1e-4,path+" recovery tolerance")
        elif isinstance(a,dict):
            need(isinstance(b,dict) and a.keys()==b.keys(),path+" keys")
            for k in a:
                visit(a[k],b[k],path+"."+str(k) if path else str(k))
        else:
            need(a==b,path+" identity")
    need(left.keys()==right.keys(),"checkpoint schema")
    for key in left.keys()-{"loss"}:
        visit(left[key],right[key],key)
    a,b=left["loss"],right["loss"]
    error=abs(a-b)
    need(error<=2e-6 or error/max(abs(b),1e-8)<=1e-4,"replayed loss")
    return dict(float_tensor_keys=len(metrics),max_abs=max((x[0] for x in metrics.values()),default=0.),
                max_rel_l2=max((x[1] for x in metrics.values()),default=0.),loss_error=error,per_key=metrics)


def write_checkpoint(path,state,torch):
    with path.open("xb") as f:
        torch.save(state,f)
        f.flush()
        os.fsync(f.fileno())
    return dict(bytes=path.stat().st_size,sha256=sha_file(path))


def worker(q,fold,mode):
    p0b=runpy.run_path(str(exact(q["p0b_entry"])))
    build,mods,cdz=p0b["construct"](q)
    contract=p0b["contract"]
    need(Path(contract.__file__).resolve()==exact(q["p0b_contract"]),"objective module identity")
    import numpy as np
    import torch
    from pointnet2_ops import pointnet2_utils as ops

    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.cuda.manual_seed_all(SEED)
    model=build()
    def identity_at(i):
        return dict(fold=fold,step=i,case_ids=q["schedule"][fold][i-1]["ids"])
    initial=dict(parameters=digest(model.named_parameters()),buffers=digest(model.named_buffers()),
                 rng=rng_digest(torch,np),grid=digest([("grid",model.upsample_net.folding_seed)]))
    need(initial==q["expected_init"][fold],"frozen initial state")
    opt=optimizer(model,torch)
    need(not opt.state,"fresh AdamW")
    folder=OUT/fold
    if mode=="resume":
        prev,ref=folder/"step2.pt",folder/"step3.pt"
        for path,i in ((prev,2),(ref,3)):
            record=json.loads((folder/f"base_{i:02d}_done.json").read_bytes())
            need(record["checkpoint"]==dict(bytes=path.stat().st_size,sha256=sha_file(path)),"checkpoint content")
        checkpoint=torch.load(prev,map_location="cpu",weights_only=True)
        restore(model,opt,checkpoint,identity_at(2),torch,np)
        previous_state=json.loads((folder/"base_02_done.json").read_bytes())["after"]
        need(rng_digest(torch,np)==previous_state["rng"] and digest(model.named_parameters())==previous_state["parameters"]
             and digest(model.named_buffers())==previous_state["buffers"],"pre-replay restored digests")
        comparison(snapshot(model,opt,identity_at(2),checkpoint["loss"],torch,np),checkpoint,torch)
        del checkpoint
    def memory():
        f,t=torch.cuda.mem_get_info()
        need(f>=max(2<<30,(t+9)//10),"GPU free memory")
        return dict(free=f,total=t,allocated=torch.cuda.max_memory_allocated(),reserved=torch.cuda.max_memory_reserved())
    for i in (range(1,6) if mode=="base" else (3,)):
        label=f"{mode}_{i:02d}"
        ids=identity_at(i)
        publish_step_attempt(folder/(label+"_attempt.json"),ids)
        torch.cuda.reset_peak_memory_stats()
        pair=[contract.load_pair(q["inputs"][fold+"/"+n]) for n in ids["case_ids"]]
        d,g=[torch.from_numpy(np.stack(x)).cuda().contiguous() for x in zip(*pair)]
        before=dict(parameters=digest(model.named_parameters()),buffers=digest(model.named_buffers()),rng=rng_digest(torch,np))
        counts=dict(cd_forward=0,cd_backward=0,mst_forward=0,mst_backward=0)
        def instrument(kind,operation):
            original=getattr(mods[kind],operation)
            key=("cd" if kind=="chamfer" else kind)+"_"+operation
            def observed(*args):
                counts[key]+=1
                out=original(*args)
                if kind=="mst":
                    need(out==1,"native MST return")
                    torch.cuda.synchronize()
                return out
            return observed
        opt.zero_grad(set_to_none=True)
        with ExitStack() as stack:
            for kind in ("chamfer","mst"):
                for operation in ("forward","backward"):
                    stack.enter_context(patch.object(mods[kind],operation,instrument(kind,operation)))
            write(folder/(label+"_forward.json"),ids)
            q512,p16=model(d)
            total,terms,coords,_=contract.objective(q512,p16,g,cdz,model.penalty_func)
            need(all(bool(torch.isfinite(x).all()) for x in (*coords,total,*terms)),"finite coordinates and loss")
            for x in coords:
                x.retain_grad()
            write(folder/(label+"_backward.json"),ids)
            total.backward()
            torch.cuda.synchronize()
        need(all(x==2 for x in counts.values()),"CD/MST counts")
        missing=[n for n,p in model.named_parameters() if p.requires_grad and p.grad is None]
        bad=[n for n,p in model.named_parameters() if p.grad is not None and not bool(torch.isfinite(p.grad).all())]
        write(folder/(label+"_guard.json"),dict(missing=missing,nonfinite=bad,native_calls=counts))
        need(not missing and not bad and all(x.grad is not None and bool(torch.isfinite(x.grad).all()) for x in coords),
             "gradient guard")
        clip=float(torch.nn.utils.clip_grad_norm_(model.parameters(),10.,error_if_nonfinite=True))
        coord_norms=[float(x.grad.norm()) for x in coords]
        need(np.isfinite(coord_norms).all(),"coordinate gradient norms")
        fb=memory()
        pre_state=len(opt.state)
        write(folder/(label+"_step_submitted.json"),ids)
        opt.step()
        torch.cuda.synchronize()
        post=memory()
        need(len(opt.state)==sum(p.requires_grad for p in model.parameters())
             and all(float(v["step"])==i for v in opt.state.values()),"AdamW state count/step")
        need(all(bool(torch.isfinite(v[k]).all()) for v in opt.state.values() for k in ("exp_avg","exp_avg_sq")),
             "AdamW moments finite")
        after=dict(parameters=digest(model.named_parameters()),buffers=digest(model.named_buffers()),rng=rng_digest(torch,np))
        need(after["parameters"]!=before["parameters"],"observed parameter change")
        raw=[float(t) for t in terms]
        loss=float(total)
        opt.zero_grad(set_to_none=True)
        clear_transient(model)
        del d,g,q512,p16,total,terms,coords,_
        record=dict(identity=ids,before=before,after=after,loss=loss,terms=raw,grad_norm_before_clip=clip,
                    coordinate_grad_norm=coord_norms,fb=fb,post=post,adamw_before=pre_state,adamw_after=len(opt.state))
        if mode=="base" and i in (2,3):
            record["checkpoint"]=write_checkpoint(folder/f"step{i}.pt",snapshot(model,opt,ids,loss,torch,np),torch)
        if mode=="resume":
            target=torch.load(ref,map_location="cpu",weights_only=True)
            record["comparison"]=comparison(snapshot(model,opt,ids,loss,torch,np),target,torch)
        write(folder/(label+"_done.json"),record)
    if mode=="base":
        before_eval=dict(model=digest(model.state_dict().items()),rng=rng_digest(torch,np))
        model.eval()
        pin=q["eval"][fold]
        partial=torch.from_numpy(np.fromfile(exact(pin),dtype="<f4").reshape(1,8192,3)).cuda()
        with torch.inference_mode():
            write(folder/"eval_forward.json",dict(case_id=pin["case_id"]))
            coarse,dense=model(partial)
            need(tuple(coarse.shape)==(1,512,3) and tuple(dense.shape)==(1,16384,3),"eval shapes")
            write(folder/"eval_fps.json",dict(count=8192))
            idx=ops.furthest_point_sample(dense.contiguous(),8192)
            need(idx.shape==(1,8192) and bool(((idx>=0)&(idx<16384)).all()) and idx.unique().numel()==8192,"P8 index")
            p8=dense.gather(1,idx.long().unsqueeze(-1).expand(-1,-1,3))
            need(bool(torch.isfinite(p8).all()),"P8 finite")
        torch.cuda.synchronize()
        clear_transient(model)
        after_eval=dict(model=digest(model.state_dict().items()),rng=rng_digest(torch,np))
        need(before_eval==after_eval,"eval persistent state")
        with (folder/"eval_arrays.npz").open("xb") as f:
            np.savez(f,q128=coarse[:,128:256].cpu().numpy(),p16=dense.cpu().numpy(),
                     fps=idx.cpu().numpy(),p8=p8.cpu().numpy())
        write(folder/"eval_done.json",dict(before=before_eval,after=after_eval,p8=digest([("p8",p8)]),
                                         fps=digest([("idx",idx)]),resource=memory()))
    write(folder/(mode+"_pass.json"),dict(fold=fold,mode=mode,initial=initial))


def main():
    need(len(sys.argv) in (3,5),"CLI")
    p, h=Path(sys.argv[1]),sys.argv[2]
    need(p==STAGE/REQUEST and p.resolve()==p and sha_file(p)==h,"request identity")
    q=json.loads(p.read_bytes())
    validate(q)
    if len(sys.argv)==5:
        need(os.environ.pop("P0C_PARENT",None)==str(os.getppid()),"worker parent")
        fold,mode=sys.argv[3:]
        need(fold in ("C","D") and mode in ("base","resume"),"worker selection")
        worker(q,fold,mode)
        return
    ready=preflight(q)
    os.umask(0o077)
    OUT.mkdir(mode=0o700)
    scratch=OUT/"scratch";scratch.mkdir()
    prefix=Path(sys.executable).parent.parent
    cuda="/usr/local/cuda-11.8"
    env=dict(P0C_PARENT=str(os.getpid()),PATH=f"{prefix}/bin:{cuda}/bin:/usr/bin:/bin",
             LD_LIBRARY_PATH=f"{prefix}/lib/python3.10/site-packages/torch/lib:{cuda}/lib64:{prefix}/lib",
             CUDA_VISIBLE_DEVICES=q["gpu"][0],HOME=str(scratch),TMPDIR=str(scratch),XDG_CACHE_HOME=str(scratch),
             CUDA_CACHE_DISABLE="1",MPLBACKEND="Agg")
    status,error="PASS",None
    beginning=time.monotonic()
    try:
        for fold in ("C","D"):
            folder=OUT/fold;folder.mkdir()
            for mode in ("base","resume"):
                with (folder/(mode+".log")).open("xb") as log, subprocess.Popen(
                       [sys.executable,"-I","-S","-B",__file__,str(p),h,fold,mode],env=env,
                        stdout=log,stderr=subprocess.STDOUT) as proc:
                    t0=time.monotonic()
                    try:
                        while proc.poll() is None:
                            now=time.monotonic()
                            need(now-beginning<3600 and now-t0<900,"wall budget")
                            for ready_marker in folder.glob(mode+"_*_attempt.ready"):
                                marker=ready_marker.with_suffix(".json")
                                done=marker.with_name(marker.name.replace("_attempt.json","_done.json"))
                                if not done.exists():
                                    check_step_budget(marker,q["budgets"]["step_seconds"])
                            f,t=map(int,smi("gpu=memory.free,memory.total").split(", "))
                            with (OUT/"device_memory.jsonl").open("a",encoding="utf-8") as dev:
                                dev.write(json.dumps(dict(fold=fold,mode=mode,free_mib=f,total_mib=t,elapsed=now-beginning))+"\n")
                            need(f>=max(2048,(t+9)//10),"device memory sample")
                            time.sleep(1)
                        need(proc.returncode==0 and (folder/(mode+"_pass.json")).is_file(),"worker failure")
                    except Exception:
                        if proc.poll() is None:
                            proc.kill()
                            proc.wait()
                        raise
        need(sum(1 for _ in OUT.glob("*/*_step_submitted.json"))==12,"execution counts")
    except Exception as exc:
        status,error="FAIL",repr(exc)
    counts={label:len(list(OUT.glob(pattern))) for label,pattern in
            (("step","*/*_step_submitted.json"),("train_forward","*/*_??_forward.json"),
             ("backward","*/*_backward.json"),("eval_forward","*/eval_forward.json"),("post_fps","*/eval_fps.json"))}
    if status=="PASS" and counts!=dict(step=12,train_forward=12,backward=12,eval_forward=2,post_fps=2):
        status,error="FAIL","terminal call count"
    write(OUT/"completion.json",dict(status=status,error=error,request=h,scope=SCOPE,counts=counts,preflight=ready,
          files={f.relative_to(OUT).as_posix():sha_file(f) for f in OUT.rglob("*") if f.is_file() and scratch not in f.parents}))
    if status!="PASS":
        raise SystemExit(1)


if __name__=="__main__":
    main()

