"""Run four frozen MST sanitizer units; never modifies model files."""
import hashlib,json,os,re,shutil,socket,subprocess,sys,time
from pathlib import Path

SCHEDULE=[("memcheck",16),("memcheck",64),("racecheck",16),("racecheck",64)]


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def verify(pin):
    p=Path(pin["path"])
    need(p.resolve()==p and p.is_file(),"identity "+str(p))
    x=p.read_bytes()
    need(len(x)==pin["bytes"] and hashlib.sha256(x).hexdigest()==pin["sha256"],"hash "+str(p))
    return x


def validate(q,fixtures):
    need(q["schema"]=="RD4_MST_SANITIZER_V1" and q["status"]=="AWAITING_EXPLICIT_EXECUTION_AUTHORIZATION","unbound request")
    need(q["scope"]==dict(memcheck=2,racecheck=2,mst_forward=4,mst_backward=4,model_forward=0,updates=0,retry=False),"scope")
    need(q["worker_timeout_s"]==120 and q["wall_s"]==600,"timeout")
    need([(x["tool"],x["group"]) for x in fixtures]==SCHEDULE and len({x["id"] for x in fixtures})==4,"schedule")
    for f in fixtures:
        n=f["group"]
        need(f["kind"]=="mst" and f["case"]=="two_groups" and len(f["x"])==1 and len(f["x"][0])==2*n
             and all(len(x)==3 for x in f["x"][0]) and f["alpha"]==({16:.5,64:1.2}[n]),"fixture")


def verdict(tool,code,log):
    if tool=="memcheck":
        matches=re.findall(r"ERROR SUMMARY:\s*(\d+) errors?",log)
        if len(matches)==1 and code in (0,86):
            errors=int(matches[0])
            if code==0 and errors==0:return "PASS"
            if code==86 and errors>0:return "SAFETY_FAIL"
    elif tool=="racecheck":
        matches=re.findall(r"RACECHECK SUMMARY:\s*(\d+).*?\((\d+)\s+errors?,\s*(\d+)\s+warnings?\)",log)
        if len(matches)==1 and code in (0,86):
            hazards,errors,warnings=map(int,matches[0])
            if code==0 and hazards==errors==warnings==0:return "PASS"
            if max(hazards,errors,warnings)>0:return "SAFETY_FAIL"
    return "TECH_FAIL"


def main():
    request=Path(sys.argv[1]);raw=request.read_bytes()
    need(request.resolve()==request and hashlib.sha256(raw).hexdigest()==sys.argv[2],"request")
    q=json.loads(raw);fixtures=json.loads(verify(q["fixtures"]));validate(q,fixtures)
    h=Path("/home/jovyan");stage=Path(q["stage"]);out=Path(q["output"])
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"interpreter mode")
    need(str(request)==q["remote_request_path"] and stage==request.parent and stage.parent==h
         and stage.resolve()==stage and str(out)=="/tmp/pv_ssm_a3_rd4_mst_sanitizer_results_v1"
         and not os.path.lexists(out),"paths")
    need(Path("/tmp").stat().st_dev==q["scratch_device"],"scratch device")
    need(socket.gethostname()==q["host"] and os.getuid()==1000 and h.stat().st_dev==q["device"],"host")
    need(Path(sys.executable).resolve()==Path(q["interpreter"]["path"])
         and Path(__file__).resolve()==Path(q["launcher"]["path"]),"entry")
    for k in ("interpreter","launcher","worker","reference","sanitizer","readiness_receipt"):
        verify(q[k])
    audit=json.loads(verify(q["readiness_receipt"]))
    need(audit["status"]=="PASS" and audit["request_sha256"]==q["numeric_request_sha256"] and
         audit["counts"]==dict(forward=54,backward=54,layout_rejects=6),"numeric audit")
    for pin in (q["modules"]["mst"],q["wrappers"]["mst"],q["original"],*q["tool_support_files"]):
        verify(pin)
    for pin in q["runtime_pins"]:
        p=Path(pin["path"])
        need(p.resolve(strict=True)==p and p.stat().st_size==pin["bytes"],"runtime path or size")
        digest=hashlib.sha256()
        with p.open("rb") as f:
            for block in iter(lambda:f.read(4<<20),b""):
                digest.update(block)
        need(digest.hexdigest()==pin["sha256"],"runtime hash")
    tool=q["sanitizer"]["path"]
    version=subprocess.check_output([tool,"--version"],text=True,timeout=10)
    need("Version 2022.3.0" in version,"sanitizer version")
    def smi(k):
        return subprocess.check_output(['/usr/bin/nvidia-smi','--query-'+k,'--format=csv,noheader,nounits'],text=True,timeout=10).strip()
    gpu=smi("gpu=uuid,compute_cap,driver_version,memory.free").split(", ")
    cg=Path("/sys/fs/cgroup/memory")
    ram=int((cg/"memory.limit_in_bytes").read_text())-int((cg/"memory.usage_in_bytes").read_text())
    need(gpu[:3]==q["gpu"] and int(gpu[3])>=20480 and not smi("compute-apps=pid") and
         ram>=12<<30 and shutil.disk_usage(h).free>=(8<<30)+(4<<20) and shutil.disk_usage("/tmp").free>=20<<30,"resources")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    scratch=out/"scratch"
    scratch.mkdir()
    prefix=Path(sys.executable).parent.parent
    env=dict(CUDA_VISIBLE_DEVICES=q["gpu"][0],HOME=str(scratch),TMPDIR=str(scratch),CUDA_CACHE_DISABLE="1",
       PATH=f"{prefix}/bin:/usr/local/cuda-11.8/bin:/usr/bin:/bin",
       LD_LIBRARY_PATH=q["ld_library_path"])
    t0=time.monotonic()
    rows=[];failure=None;attempted=[]
    try:
        for i,f in enumerate(fixtures):
            mode=f["tool"];case=out/f["id"];log=out/(f["id"]+".log")
            cmd=[tool,"--tool",mode,"--error-exitcode","86","--target-processes","application-only"]
            if mode=="racecheck":cmd+=["--racecheck-report","all"]
            cmd += [sys.executable,"-I","-B",q["worker"]["path"],str(request),sys.argv[2],str(i),str(case)]
            remaining=q["wall_s"]-(time.monotonic()-t0)
            need(remaining>0,"overall timeout")
            with (out/"attempts.jsonl").open("a") as a:
                a.write(json.dumps(dict(index=i,id=f["id"],argv=cmd))+"\n")
                a.flush()
                os.fsync(a.fileno())
            attempted.append(f["id"])
            with log.open("x") as l:
                run=subprocess.run(cmd,env=env,stdout=l,stderr=subprocess.STDOUT,timeout=min(remaining,q["worker_timeout_s"]))
            classification=verdict(mode,run.returncode,log.read_text(errors="replace"))
            statusfile=case/"result.json"
            worker=json.loads(statusfile.read_bytes()) if statusfile.is_file() else None
            row=dict(id=f["id"],tool=mode,group=f["group"],exit=run.returncode,sanitizer=classification,worker=worker)
            rows.append(row)
            need(classification!="TECH_FAIL","sanitizer incomplete "+f["id"])
            need(worker is not None and worker["status"]=="PASS" and worker["counts"]==dict(forward=1,backward=1)
                 and worker["updates"]==0,"MST worker failure "+f["id"])
            if classification=="SAFETY_FAIL":
                break
    except Exception as e:
        failure=repr(e)
    status="TECH_FAIL" if failure else ("SAFETY_FAIL" if any(r["sanitizer"]=="SAFETY_FAIL" for r in rows) else "PASS")
    record=dict(status=status,error=failure,rows=rows,request=sys.argv[2],scope=q["scope"],version=version,gpu=gpu,
                completed=len(rows),attempted=attempted,unconfirmed_attempts=len(attempted)-len(rows),
                observed_counts={k:sum(r["worker"]["counts"][k] for r in rows if r["worker"] is not None)
                                 for k in ("forward","backward")},
                elapsed_s=time.monotonic()-t0,unrun=[f["id"] for f in fixtures[len(attempted):]],updates=0,model_forward=0)
    record["files"]={x.relative_to(out).as_posix():hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(out.rglob("*"))
                     if x.is_file() and scratch not in x.parents}
    with (out/"completion.json").open("x") as f:json.dump(record,f,indent=2,allow_nan=False)
    if status!="PASS":raise SystemExit(1)


if __name__=="__main__":
    main()
