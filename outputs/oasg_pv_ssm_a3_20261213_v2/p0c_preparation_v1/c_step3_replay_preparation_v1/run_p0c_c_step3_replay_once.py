"""One isolated C-fold step-3 recovery diagnosis, with evidence saved before the gate."""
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

HOME=Path("/home/jovyan")
STAGE=HOME/"pv_ssm_a3_p0c_c_step3_replay_inputs_v1"
OUT=HOME/"pv_ssm_a3_p0c_c_step3_replay_results_v1"
REQUEST="SSM_A3_P0C_C_step3_replay_request_v1.json"
KEY="base_model.grouper.layer4.1.bias"
SCOPE=dict(train_forward=1,backward=1,optimizer_step=1,eval_forward=0,post_fps=0,case_exposures=8,retry=False)


def need(ok,label):
    if not ok:
        raise ValueError(label)


def validate(q):
    h=PurePosixPath("/home/jovyan")
    need(q["status"]=="AWAITING_EXPLICIT_EXECUTION_AUTHORIZATION" and q["scope"]==SCOPE
         and q["schema"]=="SSM_A3_P0C_C_STEP3_REPLAY_V1" and q["proxy_accepted"] is True,"request scope")
    need(q["stage"]==str(h/STAGE.name) and q["output"]==str(h/OUT.name),"paths")
    need(q["budgets"]==dict(step_seconds=180,worker_seconds=900,min_free_gpu_mib=20480,min_ram_bytes=12<<30,
                            min_disk_bytes=8<<30),"limits")
    need(q["seed"]==2026120801,"seed")
    for i in (2,3):
        key=str(i)
        pin=q["checkpoints"][key]
        need(PurePosixPath(pin["path"])==h/"pv_ssm_a3_p0c_results_v2"/"C"/f"step{i}.pt","baseline checkpoint")
        ident=q["identities"][key]
        need((ident["fold"],ident["step"])==("C",i) and len(set(ident["case_ids"]))==len(ident["case_ids"])==8,"batch identity")
    ids=q["identities"]["3"]["case_ids"]
    need(set(q["inputs"])==set(ids),"single batch whitelist")
    for n,pin in q["inputs"].items():
        need(n.startswith("train__") and PurePosixPath(pin["path"])==h/"adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points"/(n+"_8192.npz"),"C train-only input")


def compare_replay(obs,ref,torch):
    """Capture every comparable key and both numeric clauses before enforcing anything."""
    import math
    rows={}
    def fail(path, why):
        rows[path]=dict(kind="structure",passed=False,reason=why)

    def visit(a,b,path):
        if isinstance(a,torch.Tensor) or isinstance(b,torch.Tensor):
            if not (isinstance(a,torch.Tensor) and isinstance(b,torch.Tensor)
                    and a.shape==b.shape and a.dtype==b.dtype):
                fail(path,"tensor type, shape or dtype mismatch")
                return
            a,b=a.detach().cpu(),b.detach().cpu()
            if not a.is_floating_point() or path.startswith("rng.") or path.endswith(".step"):
                rows[path]=dict(kind="exact_tensor",passed=bool(torch.equal(a,b)))
                return
            a,b=a.double(),b.double()
            if not bool(torch.isfinite(a).all() and torch.isfinite(b).all()):
                fail(path,"nonfinite tensor")
                return
            e=a-b; norm=float(b.norm()); absolute=float(e.abs().max()) if e.numel() else 0.
            relative=float(e.norm())/max(norm,1e-8)
            if not all(math.isfinite(v) for v in (norm,absolute,relative)):
                fail(path,"nonfinite metric")
                return
            ap,rp=absolute<=1e-4,relative<=1e-4
            rows[path]=dict(kind="float_tensor",max_abs=absolute,rel_l2=relative,reference_l2=norm,
                            abs_pass=ap,rel_pass=rp,passed=ap and rp)
        elif isinstance(a,dict) and isinstance(b,dict):
            for k in sorted(a.keys()|b.keys(),key=str):
                name=path+"."+str(k) if path else str(k)
                if k not in a or k not in b:
                    fail(name,"key missing")
                else:
                    visit(a[k],b[k],name)
        else:
            rows[path]=dict(kind="exact_value",passed=(type(a)==type(b) and a==b))

    for k in sorted((obs.keys()|ref.keys())-{"loss"}):
        if k not in obs or k not in ref:
            fail(k,"key missing")
        else:
            visit(obs[k],ref[k],k)
    a,b=obs.get("loss"),ref.get("loss")
    if a is None or b is None or not all(math.isfinite(v) for v in (a,b)):
        fail("loss","missing or nonfinite loss")
    else:
        d=abs(a-b);r=d/max(abs(b),1e-8)
        rows["loss"]=dict(kind="loss",observed=a,reference=b,max_abs=d,relative=r,abs_pass=d<=2e-6,
                          rel_pass=r<=1e-4,passed=d<=2e-6 or r<=1e-4)
    failed=[k for k,v in rows.items() if not v["passed"]]
    return dict(passed=not failed,failed_keys=failed,per_key=rows)


def persist_replay(out, state, reference, diagnostics, selected, torch, np, helpers):
    checkpoint=helpers["write_checkpoint"](out/"replayed_step3.pt",state,torch)
    with (out/"target_bias_diagnostics.npz").open("xb") as f:
        np.savez(f,**selected)
    helpers["write"](out/"replay_step_record.json",dict(diagnostics,checkpoint=checkpoint,
                    target_arrays_sha256=helpers["sha_file"](out/"target_bias_diagnostics.npz")))
    report=compare_replay(state,reference,torch)
    helpers["write"](out/"replay_comparison.json",report)
    need(report["passed"],"replay threshold: " + str(len(report["failed_keys"])) + " failed keys")
    return report


def runtime_pins(q):
    return [q[k] for k in ("interpreter","base_p0c_entry","p0b_entry","p0b_contract","resolver","abi_completion","cdz")]+[
        p for k in ("sources","modules","support","inputs","checkpoints") for p in q[k].values()]


def smi(k):
    return subprocess.check_output(["/usr/bin/nvidia-smi","--query-"+k,"--format=csv,noheader,nounits"],
                                   text=True,timeout=10).strip()


def preflight(q, helpers):
    exact=helpers["exact"]
    need(socket.gethostname()==q["host"] and os.getuid()==1000 and HOME.stat().st_dev==q["mount_dev"],"host")
    need(STAGE.resolve()==STAGE and not os.path.lexists(OUT) and exact(q["entry"])==Path(__file__).resolve()
         and exact(q["interpreter"])==Path(sys.executable).resolve(),"entry and output")
    for p in runtime_pins(q):
        exact(p)
    g=smi("gpu=uuid,compute_cap,driver_version,memory.free").split(", ")
    c=Path("/sys/fs/cgroup/memory")
    ram=int((c/"memory.limit_in_bytes").read_text())-int((c/"memory.usage_in_bytes").read_text())
    disk=shutil.disk_usage(HOME).free
    b=q["budgets"]
    need(g[:3]==q["gpu"] and int(g[3])>=b["min_free_gpu_mib"] and not smi("compute-apps=pid")
         and ram>=b["min_ram_bytes"] and disk>=b["min_disk_bytes"],"device resources")
    return dict(gpu=g,ram=ram,disk=disk)


def worker(q,h):
    exact,write=h["exact"],h["write"]
    p0b=runpy.run_path(str(exact(q["p0b_entry"])))
    build,modules,cdz=p0b["construct"](q)
    contract=p0b["contract"]
    need(Path(contract.__file__).resolve()==exact(q["p0b_contract"]),"objective origin")
    import numpy as np
    import torch

    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    random.seed(q["seed"])
    np.random.seed(q["seed"])
    torch.manual_seed(q["seed"])
    torch.cuda.manual_seed_all(q["seed"])
    model=build(); opt=h["optimizer"](model,torch)
    def state_digest():
        return dict(parameters=h["digest"](model.named_parameters()),buffers=h["digest"](model.named_buffers()),
                    rng=h["rng_digest"](torch,np))
    a=state_digest()
    a["grid"]=h["digest"]([("grid",model.upsample_net.folding_seed)])
    need(a==q["expected_initial"],"initial state")
    checkpoint=torch.load(exact(q["checkpoints"]["2"]),map_location="cpu",weights_only=True,mmap=True)
    step2,step3=(q["identities"][k] for k in ("2","3"))
    h["restore"](model,opt,checkpoint,step2,torch,np)
    pre=state_digest()
    need(pre==q["expected_step2_after"],"restored digest")
    restored=compare_replay(h["snapshot"](model,opt,step2,checkpoint["loss"],torch,np),checkpoint,torch)
    write(OUT/"restore_precheck.json",dict(digests=pre,comparison=restored))
    need(restored["passed"],"restored state tolerance")
    del restored,checkpoint
    target=torch.load(exact(q["checkpoints"]["3"]),map_location="cpu",weights_only=True,mmap=True)
    need(target["identity"]==step3 and target["loss"]==q["expected_step3_loss"],"baseline step3 identity")
    pairs=[contract.load_pair(q["inputs"][n]) for n in step3["case_ids"]]
    d,g=[torch.from_numpy(np.stack(x)).cuda().contiguous() for x in zip(*pairs)]
    def array(t):
        return t.detach().cpu().contiguous().numpy().copy()
    p=dict(model.named_parameters())[KEY]
    selected={"before":array(p),"baseline_after":array(target["model"][KEY])}
    for k in ("exp_avg","exp_avg_sq"):
        selected["before_"+k]=array(opt.state[p][k])
    counts=dict(cd_forward=0,cd_backward=0,mst_forward=0,mst_backward=0)
    def observe(kind,operation):
        fn=getattr(modules[kind],operation)
        k=("cd" if kind=="chamfer" else kind)+"_"+operation
        def called(*args):
            counts[k]+=1
            out=fn(*args)
            if kind=="mst":
                need(out==1,"native MST return")
                torch.cuda.synchronize()
            return out
        return called
    def memory():
        f,t=torch.cuda.mem_get_info()
        need(f>=max(2<<30,(t+9)//10),"GPU free memory")
        return dict(free=f,total=t,allocated=torch.cuda.max_memory_allocated(),reserved=torch.cuda.max_memory_reserved())
    h["publish_step_attempt"](OUT/"resume_03_attempt.json",step3)
    torch.cuda.reset_peak_memory_stats()
    opt.zero_grad(set_to_none=True)
    with ExitStack() as stack:
        for kind in ("chamfer","mst"):
            for op in ("forward","backward"):
                stack.enter_context(patch.object(modules[kind],op,observe(kind,op)))
        write(OUT/"train_forward.json",step3)
        q512,p16=model(d)
        loss,terms,coords,aux=contract.objective(q512,p16,g,cdz,model.penalty_func)
        need(all(bool(torch.isfinite(x).all()) for x in (*coords,loss,*terms)),"finite training graph")
        write(OUT/"backward.json",step3)
        loss.backward()
        torch.cuda.synchronize()
    missing=[n for n,t in model.named_parameters() if t.requires_grad and t.grad is None]
    bad=[n for n,t in model.named_parameters() if t.grad is not None and not bool(torch.isfinite(t.grad).all())]
    write(OUT/"gradient_guard.json",dict(missing=missing,nonfinite=bad,native_calls=counts))
    need(not missing and not bad and all(x==2 for x in counts.values()),"gradient / native guard")
    selected["gradient_before_clip"]=array(p.grad)
    clip=float(torch.nn.utils.clip_grad_norm_(model.parameters(),10.,error_if_nonfinite=True))
    selected["gradient_after_clip"]=array(p.grad)
    mem_before=memory()
    write(OUT/"step_submitted.json",step3)
    opt.step()
    torch.cuda.synchronize()
    after=state_digest()
    need(after["parameters"]!=pre["parameters"],"parameter change")
    mem_after=memory()
    need(len(opt.state)==sum(t.requires_grad for t in model.parameters())
         and all(float(v["step"])==3 for v in opt.state.values()),"AdamW state step")
    for k in ("exp_avg","exp_avg_sq"):
        selected["after_"+k]=array(opt.state[p][k])
    selected["after"]=array(p)
    values=[float(t) for t in terms]; scalar=float(loss)
    opt.zero_grad(set_to_none=True)
    h["clear_transient"](model)
    del q512,p16,loss,terms,coords,aux,d,g,pairs
    diagnostics=dict(identity=step3,loss=scalar,raw_terms=values,grad_norm_before_clip=clip,
                     before=pre,after=after,fb=mem_before,post=mem_after,native_calls=counts)
    state=h["snapshot"](model,opt,step3,scalar,torch,np)
    persist_replay(OUT,state,target,diagnostics,selected,torch,np,h)


def main():
    need(len(sys.argv) in (3,4),"CLI")
    p,digest=Path(sys.argv[1]),sys.argv[2]
    import hashlib
    need(p==STAGE/REQUEST and p.resolve()==p,"request path")
    raw=p.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==digest,"request hash")
    q=json.loads(raw);validate(q)
    helper=Path(q["base_p0c_entry"]["path"])
    need(helper.resolve()==helper and helper.stat().st_size==q["base_p0c_entry"]["bytes"]
         and hashlib.sha256(helper.read_bytes()).hexdigest()==q["base_p0c_entry"]["sha256"],"helper identity")
    h=runpy.run_path(str(helper))
    if len(sys.argv)==4:
        need(sys.argv[3]=="worker" and os.environ.pop("P0C_REPLAY_PARENT",None)==str(os.getppid()),"worker parent")
        worker(q,h)
        return
    site=preflight(q,h)
    need(h["exact"](q["entry"])==Path(__file__).resolve(),"launcher identity")
    os.umask(0o077);OUT.mkdir(mode=0o700)
    scratch=OUT/"scratch";scratch.mkdir()
    prefix=Path(sys.executable).parent.parent
    cuda="/usr/local/cuda-11.8"
    env=dict(P0C_REPLAY_PARENT=str(os.getpid()),PATH=f"{prefix}/bin:{cuda}/bin:/usr/bin:/bin",
             LD_LIBRARY_PATH=f"{prefix}/lib/python3.10/site-packages/torch/lib:{cuda}/lib64:{prefix}/lib",
             CUDA_VISIBLE_DEVICES=q["gpu"][0],HOME=str(scratch),TMPDIR=str(scratch),XDG_CACHE_HOME=str(scratch),
             CUDA_CACHE_DISABLE="1",MPLBACKEND="Agg")
    status,error="PASS",None
    with (OUT/"worker.log").open("xb") as log, subprocess.Popen(
            [sys.executable,"-I","-S","-B",__file__,str(p),digest,"worker"],
            env=env,stdout=log,stderr=subprocess.STDOUT) as proc:
        t0=time.monotonic()
        try:
            while proc.poll() is None:
                elapsed=time.monotonic()-t0
                need(elapsed<q["budgets"]["worker_seconds"],"worker wall budget")
                if (OUT/"resume_03_attempt.ready").is_file():
                    h["check_step_budget"](OUT/"resume_03_attempt.json",q["budgets"]["step_seconds"])
                f,t=map(int,smi("gpu=memory.free,memory.total").split(", "))
                with (OUT/"device_memory.jsonl").open("a",encoding="utf-8") as dev:
                    dev.write(json.dumps(dict(elapsed=elapsed,free_mib=f,total_mib=t))+"\n")
                need(f>=max(2048,(t+9)//10),"sampled GPU free memory")
                time.sleep(1)
            report=OUT/"replay_comparison.json"
            need(proc.returncode==0 and report.is_file() and json.loads(report.read_bytes())["passed"],"worker or replay comparison failure")
        except Exception as exc:
            status,error="FAIL",repr(exc)
            if proc.poll() is None:
                proc.kill();proc.wait()
    counts={key:int((OUT/(key+".json")).is_file()) for key in ("train_forward","backward","step_submitted")}
    if status=="PASS" and any(x!=1 for x in counts.values()):
        status,error="FAIL","terminal count"
    h["write"](OUT/"completion.json",dict(status=status,error=error,request=digest,scope=SCOPE,counts=counts,
         eval_forward=0,post_fps=0,preflight=site,
         files={f.name:h["sha_file"](f) for f in OUT.iterdir() if f.is_file()}))
    if status!="PASS":
        raise SystemExit(1)


if __name__=="__main__":
    main()

