"""Execute only the frozen, fully paired A3-R E2E-WARM block."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import threading
import time


STAGE = Path("/home/jovyan/pv_ssm_a3_r_e2e_warm_inputs_v1")
OUT = Path("/home/jovyan/pv_ssm_a3_r_e2e_warm_results_v1")
REQUEST = "SSM_A3_R_E2E_WARM_1l68oj_request_v1.json"
ARMS = ("M8","T8","Ada8-DN","S8")
CASES = ("train__000__bilateral","train__018__frontoorbital","train__023__random_1")
JOBS = tuple((fold, session, arm) for fold in ("D","C") for session, arms in
             ((1,ARMS),(2,ARMS[::-1])) for arm in arms)
COUNTS = dict(forward=1920, warmup=480, measured=1440, post_fps=480, backward=0, optimizer_step=0)
LIMITS = dict(wall_seconds=600,unit_seconds=180,disk_bytes=1<<30,ram_bytes=8<<30,output_bytes=64<<20)
CUBLAS = "CUBLAS_WORKSPACE_CONFIG"
CUBLAS_VALUE = ":4096:8"
DEVICE_SAMPLE_INTERVAL_SECONDS = .25


def need(ok, label):
    if not ok:
        raise ValueError(label)


def schedule():
    return [dict(path="E2E-WARM",fold=fold,session=session,arm=arm,case_id=case,warmup=10,measured=30)
            for fold,session,arm in JOBS for case in CASES]


def read_request(path, digest):
    raw=path.read_bytes()
    need(path.resolve()==path and hashlib.sha256(raw).hexdigest()==digest,"request SHA256")
    q=json.loads(raw)
    need(q["schema"]=="SSM_A3_R_E2E_WARM_V1" and q["stage"]==STAGE.as_posix() and q["output"]==OUT.as_posix()
         and q["schedule"]==schedule() and q["jobs"]==[list(x) for x in JOBS]
         and q["counts"]==COUNTS and q["limits"]==LIMITS and set(q["inputs"])==set(CASES)
         and not q["automatic_retry"] and q["execution_authorized"] is False and q["net_hot_authorized"] is False
         and q["child_env"].get(CUBLAS)==CUBLAS_VALUE,"E2E-WARM request scope")
    return q


def constructor(pin):
    path=Path(pin["path"])
    need(path.resolve()==path and path.is_file(),"constructor path")
    raw=path.read_bytes()
    need(len(raw)==pin["bytes"] and hashlib.sha256(raw).hexdigest()==pin["sha256"],"constructor identity")
    spec=importlib.util.spec_from_file_location("a3r_e2e_constructor",path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module


def line(stream,row):
    stream.write(json.dumps(row,separators=(",",":"),allow_nan=False)+"\n")
    stream.flush()


def e2e_forward(torch,np,normalize,world,center,scale,model,decode):
    normalized=normalize(np,world,center,scale)
    device_input=torch.from_numpy(normalized).cuda()
    gpu_output=decode(model(device_input))
    physical=tuple(value.cpu().numpy().astype(np.float64)*scale+center for value in gpu_output)
    torch.cuda.synchronize()
    return gpu_output,physical


def worker(q, helper, index, digest):
    import resource

    fold,session,arm=JOBS[index]
    tag=f"{index:02d}"
    start=time.monotonic()
    calibration=helper.source("a3r_e2e_calibration",q["calibration_entry"])
    torch,np,model,decode,state,expected=calibration.assemble(q,helper,fold,arm)
    torch.cuda.synchronize()
    need(torch.cuda.current_stream()==torch.cuda.default_stream(),"default stream")
    setup=time.monotonic()-start
    rng=(random.getstate(),repr(np.random.get_state()),torch.get_rng_state(),torch.cuda.get_rng_state())
    completed=[]; cells=[]
    with (OUT/(tag+"_calls.jsonl")).open("x",encoding="utf-8") as stream, torch.inference_mode():
        for case in CASES:
            pin=q["inputs"][case]
            x=np.fromfile(helper.exact(pin["remote"]),dtype="<f4").reshape(1,8192,3)
            center=np.asarray(pin["transform"]["center"],dtype=np.float64)
            scale=pin["transform"]["scale"]
            world=x.astype(np.float64)*scale+center
            need(np.array_equal(x,calibration.normalize(np,world,center,scale)) and
                 hashlib.sha256(world.astype("<f8").tobytes()).hexdigest()==pin["physical_cpu_sha256"],"D8 identity")
            cell_start=time.monotonic_ns()
            for repeat in range(40):
                call=dict(case=case,repeat=repeat,warmup=repeat<10)
                line(stream,dict(kind="submitted",**call))
                torch.cuda.synchronize()
                free0,total=torch.cuda.mem_get_info()
                allocated0=torch.cuda.memory_allocated()
                reserved0=torch.cuda.memory_reserved()
                torch.cuda.reset_peak_memory_stats()
                started_ns=time.monotonic_ns()
                gpu_output,physical=e2e_forward(torch,np,calibration.normalize,world,center,scale,model,decode)
                ended_ns=time.monotonic_ns()
                peak_a=torch.cuda.max_memory_allocated()
                peak_r=torch.cuda.max_memory_reserved()
                free1,_=torch.cuda.mem_get_info()
                need(min(free0,free1)>=max(2<<30,(total+9)//10) and peak_r<=total*.9,"GPU headroom")
                need(ended_ns>started_ns,"positive elapsed time")
                shapes=[list(v.shape) for v in physical]
                need(shapes==[[1,128 if arm=="S8" else 256,3],[1,8192,3]] and
                     all(v.dtype==torch.float32 for v in gpu_output) and
                     all(v.dtype==np.float64 and np.isfinite(v).all() for v in physical),"physical Q/P identity")
                line(stream,dict(kind="complete",**call,start_ns=started_ns,end_ns=ended_ns,
                    wall_ms=(ended_ns-started_ns)/1e6,event_ms=None,allocated=allocated0,reserved=reserved0,
                    peak_allocated=peak_a,peak_reserved=peak_r,added_allocated=peak_a-allocated0,
                    added_reserved=peak_r-reserved0,device_free_before=free0,device_free_after=free1,output_shapes=shapes,
                    post_fps=int(arm=="S8")))
                completed.append(call)
                del gpu_output,physical
            cells.append(dict(case=case,start_ns=cell_start,end_ns=time.monotonic_ns()))
            need(stream.tell()<=q["limits"]["output_bytes"]//len(JOBS),"unit evidence byte budget")
    after=state()
    need(after==expected,"effective model state changed")
    need(random.getstate()==rng[0] and repr(np.random.get_state())==rng[1] and
         torch.equal(torch.get_rng_state(),rng[2]) and torch.equal(torch.cuda.get_rng_state(),rng[3]),
         "inference RNG changed")
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    need(rss<=LIMITS["ram_bytes"] and len(completed)==120,"unit resource or call count")
    counts=dict(forward=len(completed),warmup=sum(v["warmup"] for v in completed),
                measured=sum(not v["warmup"] for v in completed),post_fps=len(completed) if arm=="S8" else 0,
                backward=0,optimizer_step=0)
    helper.write(OUT/(tag+"_result.json"),dict(request_sha256=digest,fold=fold,session=session,arm=arm,
        counts=counts,case_windows=cells,setup_seconds=setup,total_seconds=time.monotonic()-start,
        state_before=expected,state_after=after,rng_preserved=True,host_rss_bytes=rss,
        cublas_workspace_config=os.environ[CUBLAS],ledger_sha256=helper.sha(OUT/(tag+"_calls.jsonl"))))


def sample_device(q, stream, stop, errors):
    fields="uuid,memory.used,memory.free,memory.total,temperature.gpu,clocks.sm,clocks.mem,power.draw,utilization.gpu"
    command=["/usr/bin/nvidia-smi",f"--id={q['gpu'][0]}",f"--query-gpu={fields}","--format=csv,noheader,nounits"]
    previous=0
    try:
        while not stop.is_set():
            started=time.monotonic_ns()
            raw=subprocess.check_output(command,text=True,timeout=5).strip().split(", ")
            ended=time.monotonic_ns()
            need(len(raw)==9 and raw[0]==q["gpu"][0] and started>=previous,"device sample identity")
            line(stream,dict(start_ns=started,end_ns=ended,uuid=raw[0],used_mib=int(raw[1]),free_mib=int(raw[2]),
                total_mib=int(raw[3]),temperature_c=raw[4],sm_mhz=raw[5],memory_mhz=raw[6],
                power_w=raw[7],utilization_pct=raw[8]))
            previous=ended
            stop.wait(DEVICE_SAMPLE_INTERVAL_SECONDS)
    except Exception as exc:
        errors.append(str(exc))


def check_unit(row, job, digest, ledger, helper):
    need(tuple(row[k] for k in ("fold","session","arm"))==job and row["request_sha256"]==digest,
         "unit identity")
    need(row["ledger_sha256"]==helper.sha(ledger),"unit ledger identity")
    need(row["counts"]==dict(forward=120,warmup=30,measured=90,post_fps=120 if job[-1]=="S8" else 0,
                             backward=0,optimizer_step=0),"unit counts")
    need([x["case"] for x in row["case_windows"]]==list(CASES) and row["cublas_workspace_config"]==CUBLAS_VALUE,
         "unit timing windows and environment")


def run(q, helper, digest):
    need(not os.path.lexists(OUT),"exclusive attempt")
    helper.OUT=OUT
    helper.preflight(q)
    os.umask(0o077)
    OUT.mkdir(mode=0o700)
    helper.write(OUT/"attempt.json",dict(request_sha256=digest,automatic_retry=False,
                                        cublas_workspace_config=CUBLAS_VALUE))
    start=time.monotonic()
    results=[]; errors=[]; stop=threading.Event()
    try:
        with (OUT/"device_samples.jsonl").open("x",encoding="utf-8") as telemetry:
            sampler=threading.Thread(target=sample_device,args=(q,telemetry,stop,errors))
            sampler.start()
            try:
                for index,job in enumerate(JOBS):
                    tag=f"{index:02d}"
                    scratch=OUT/(tag+"_scratch"); scratch.mkdir()
                    env=dict(q["child_env"],A3R_E2E_PARENT=str(os.getpid()),HOME=str(scratch),TMPDIR=str(scratch),
                             XDG_CACHE_HOME=str(scratch),MPLCONFIGDIR=str(scratch))
                    need(env.get(CUBLAS)==CUBLAS_VALUE and not errors,"launch environment or device sampler")
                    remaining=LIMITS["wall_seconds"]-(time.monotonic()-start)
                    need(remaining>0,"E2E-WARM wall limit")
                    helper.write(OUT/(tag+"_attempt.json"),dict(job=job))
                    with (OUT/(tag+".stdout")).open("xb") as out,(OUT/(tag+".stderr")).open("xb") as err:
                        proc=subprocess.run([sys.executable,"-I","-S","-B",__file__,digest,str(index)],env=env,
                                            stdout=out,stderr=err,timeout=min(remaining,LIMITS["unit_seconds"]))
                    need(proc.returncode==0,f"{job} failed ({proc.returncode})")
                    log=[json.loads(x.partition("=")[2]) for x in (OUT/(tag+".stdout")).read_text(
                        encoding="utf-8",errors="replace").splitlines() if x.startswith("A3R_E2E_WORKER_ENV=")]
                    need(log==[dict(index=index,CUBLAS_WORKSPACE_CONFIG=CUBLAS_VALUE)],"worker environment evidence")
                    row=json.loads((OUT/(tag+"_result.json")).read_bytes())
                    check_unit(row,job,digest,OUT/(tag+"_calls.jsonl"),helper)
                    results.append(row)
            finally:
                stop.set(); sampler.join()
        need(not errors,f"device sampler failed: {errors}")
        with (OUT/"device_samples.jsonl").open(encoding="utf-8") as f:
            device_rows=[json.loads(x) for x in f]
        need(all(any(c["start_ns"]<=x["start_ns"]<=x["end_ns"]<=c["end_ns"] for x in device_rows)
                 for r in results for c in r["case_windows"]),"device telemetry coverage")
        counts={key:sum(row["counts"][key] for row in results) for key in COUNTS}
        elapsed=time.monotonic()-start
        need(counts==COUNTS and elapsed<=LIMITS["wall_seconds"],"aggregate count or deadline")
        need(sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())<=LIMITS["output_bytes"],"total evidence bytes")
        helper.write(OUT/"completion.json",dict(status="COMPLETE_PENDING_READONLY_AUDIT",
            request_sha256=digest,counts=counts,elapsed_seconds=elapsed,units=results,
            device_samples=len(device_rows),device_samples_sha256=helper.sha(OUT/"device_samples.jsonl")))
    except Exception as exc:
        helper.write(OUT/"failure.json",dict(request_sha256=digest,completed_units=len(results),
                                              device_sampler_errors=errors,error=str(exc)))
        raise


def main():
    need(len(sys.argv) in (2,3) and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,"isolated launch")
    digest=sys.argv[1]
    q=read_request(STAGE/REQUEST,digest)
    index=None
    if len(sys.argv)==3:
        need(os.environ.pop("A3R_E2E_PARENT",None)==str(os.getppid()) and os.environ.get(CUBLAS)==CUBLAS_VALUE,
             "worker parent or cuBLAS workspace")
        index=int(sys.argv[2])
        need(0<=index<len(JOBS),"worker index")
        print("A3R_E2E_WORKER_ENV="+json.dumps(dict(index=index,CUBLAS_WORKSPACE_CONFIG=os.environ[CUBLAS])),flush=True)
    helper=constructor(q["construct_entry"])
    need(helper.exact(q["entry"])==Path(__file__) and helper.exact(q["python"])==Path(sys.executable).resolve()
         and os.uname().nodename==q["host"] and os.getuid()==1000 and STAGE.stat().st_dev==q["mount_dev"],
         "entry and resource identity")
    if index is None:
        run(q,helper,digest)
    else:
        worker(q,helper,index,digest)


if __name__=="__main__":
    main()
