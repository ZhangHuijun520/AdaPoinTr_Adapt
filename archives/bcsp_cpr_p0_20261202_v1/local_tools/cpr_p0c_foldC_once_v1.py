"""One isolated Fold C CPR-P0c O1/F worker with monitored execution."""
import argparse
from datetime import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

os.environ.update(CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1")
import numpy as np
import psutil
import scipy

FOLD = "C"
PILOT_ID = "train__001__bilateral"
ARMS = ("N","S","F","O1","Rand1")
PAIRS = (("O1","N"),("O1","S"),("O1","F"),("O1","Rand1"),("F","N"),("F","S"))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()


def record(path):
    path=path.resolve()
    with path.open("rb") as stream:
        h=hashlib.file_digest(stream,"sha256").hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=h)


def bound(value):
    p=Path(value["path"])
    require(p.is_absolute() and p.resolve()==p and record(p)==value, f"frozen bytes {p}")
    return p


def module(r, name):
    p=bound(r)
    spec=importlib.util.spec_from_file_location(name,p)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod
    exec(compile(p.read_bytes(),str(p),"exec"),mod.__dict__)
    return mod


def load(p):
    return json.loads(p.read_bytes())


def save(p,value):
    data=(json.dumps(value,allow_nan=False,ensure_ascii=False)+"\n").encode()
    with p.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    require(p.read_bytes()==data,"written record verification")
    return record(p)


def checked_inputs(q):
    binding=load(bound(q["p0a"]))["folds"]["C"]
    cases=binding["cases"]
    ids=[r["case"]["case_id"] for r in cases]
    require(len(ids)==len(set(ids))==105 and ids==q["case_ids"] and PILOT_ID in ids,"canonical case order")
    require(ids.count(PILOT_ID)==1 and {r["case"]["fold"] for r in cases}=={"C"},"Fold C identity")
    pilot=load(bound(q["pilot_audit"]))
    require(pilot["status"]=="PASS_FORMAL_CPR_P0B_READONLY_FREEZE" and pilot["cases"]["C"]["case_id"]==PILOT_ID,
            "formal pilot audit")
    pre=q["pilot_case"]
    require(all(r in pilot["files"] for r in pre.values()),"pilot artifact bindings")
    p=bound(pre["result"])
    bound(pre["arrays"])
    x=load(p)
    require(x["fold"]=="C" and x["case_id"]==PILOT_ID and x["array_sha256"]==pre["arrays"]["sha256"] and
            x["full_cpu_scores"]==11 and all(a in x["results"] for a in ARMS),"pilot reuse identity")
    for k in ("archive","scorer","metrics","case_index"):
        bound(binding["assets"][k])
    bound(binding["score_outputs"]["model_scores.jsonl"])
    draws=np.load(bound(q["bootstrap_indices"]),allow_pickle=False)
    expected=np.random.Generator(np.random.PCG64(2026112811)).integers(0,21,size=(2000,21),dtype=np.int64)
    require(np.array_equal(draws,expected),"exact frozen bootstrap")
    return binding,cases,draws


def project_case(x, cid, source):
    require(x["fold"]=="C" and x["case_id"]==cid and all(k in x["results"] and k in x["transfers"] for k in ARMS),
            "complete case arms")
    return dict(case_id=cid,source_id=source,results={k:x["results"][k] for k in ARMS},
                transfers={k:x["transfers"][k] for k in ARMS},union_coverage_pp=x["union_coverage_pp"])


def estimate(v, draws, direction):
    v=np.asarray(v,dtype=np.float64)
    loo=(v.sum()-v)/(len(v)-1)
    return dict(mean=float(v.mean()),CI95=np.percentile(v[draws].mean(axis=1),[2.5,97.5]).tolist(),
                LOO=[float(loo.min()),float(loo.max())],improved_sources=int((direction*v>0).sum()),
                by_source=v.tolist())


def aggregate(rows, ids, sources, draws):
    require([r["case_id"] for r in rows]==ids and len(rows)==len(set(ids))==105,"105 unique cases in frozen order")
    src=[r["source_id"] for r in rows]
    require(sorted(set(src))==sources and len(sources)==21 and all(src.count(k)==5 for k in sources),"balanced sources")
    groups=[np.flatnonzero(np.asarray(src)==k) for k in sources]

    def params(series,direction=1):
        return estimate([np.mean([series[i] for i in group]) for group in groups],draws,direction)

    metrics={}
    for left,right in PAIRS:
        metrics[left+"_minus_"+right]={}
        for key in rows[0]["results"]["N"]["dense"]:
            factor=100 if "Cover_at" in key or key=="far20" else 1
            delta=[factor*(r["results"][left]["dense"][key]-r["results"][right]["dense"][key]) for r in rows]
            metrics[left+"_minus_"+right][key]=params(delta,1 if "Cover_at" in key else -1)
        l={r["case_id"] for r in rows if r["results"][left]["severe_geometry"]}
        r={r["case_id"] for r in rows if r["results"][right]["severe_geometry"]}
        metrics[left+"_minus_"+right]["severe"]=dict(left=len(l),right=len(r),new=sorted(l-r),
                                                      rescued=sorted(r-l),common=sorted(l&r))
    transfer={}
    for arm in ARMS:
        transfer[arm]={t:{r:{k:params([cell["transfers"][arm][t][r][k] for cell in rows],-1 if k=="Loss" else 1)
                             for k in ("Gain","Loss","Retained","Miss","Net")} for r in "JE"} for t in ("2.0","3.0")}
    capacity={}
    for a in ("N","S"):
        capacity["U_minus_"+a]=params([r["union_coverage_pp"][0][0]-100*r["results"][a]["dense"]["J_Cover_at_2"]
                                          for r in rows])
    return dict(cases=len(rows),sources=sources,paired=metrics,native_transitions=transfer,union_J2_capacity=capacity,
                formal_gate_executed=False)


def make_row(path, cid, source, reused, q):
    result=load(path)
    require(result["full_cpu_scores"]==(11 if reused else 5),"case score count")
    arr=Path(q["pilot_case"]["arrays"]["path"]) if reused else path.parent/"arrays.npz"
    r=record(arr)
    require(r["sha256"]==result["array_sha256"],"saved geometry hash")
    return dict(reused_pilot=reused,result=record(path),arrays=r,**project_case(result,cid,source))


def worker(q,out):
    pilot=module(q["pilot_entry"],"cpr_frozen_pilot")
    core=module(q["core"],"cpr_core")
    adapter=module(q["case_entry"],"cpr_fold_c_case")
    binding,cases,draws=checked_inputs(q)
    output=out/"cases"
    output.mkdir()
    all_rows=[]
    with (out/"case_ledger.jsonl").open("x",encoding="utf-8") as ledger:
        for ordinal, c in enumerate(cases,1):
            cid=c["case"]["case_id"]
            reused=cid==PILOT_ID
            if reused:
                path=bound(q["pilot_case"]["result"])
            else:
                started=time.monotonic()
                folder=output/f"{ordinal:03d}"
                folder.mkdir()
                args=dict(c,archive=binding["assets"]["archive"],assets=binding["assets"],
                          score_outputs=binding["score_outputs"])
                adapter.score_case(pilot,core,args,cid,folder)
                path=folder/"case_result.json"
            row=make_row(path,cid,c["case"]["source_id"],reused,q)
            all_rows.append(row)
            ledger.write(json.dumps(dict(row,ordinal=ordinal,seconds=0 if reused else time.monotonic()-started),
                                    allow_nan=False,ensure_ascii=False)+"\n")
            ledger.flush()
    require(sum(r["reused_pilot"] for r in all_rows)==1,"exact reuse count")
    result=aggregate(all_rows,q["case_ids"],q["source_ids"],draws)
    summary=save(out/"fold_summary.json",result)
    save(out/"completion.json",dict(status="C_FOLD_O1_F_COMPLETE_AWAITING_READONLY_AUDIT", summary=summary,
          case_ledger=record(out/"case_ledger.jsonl"),new_cases=104,reused_cases=1,
          new_CPU_scores=520,total_score_rows=525,model_forwards=0,optimizer_steps=0))


def resource_guard(proc,out,q,allowed,deadline):
    started=time.monotonic()
    with (out/"resources.jsonl").open("x",encoding="utf-8") as log:
        while proc.poll() is None:
            try:
                process=psutil.Process(proc.pid)
                rss=process.memory_info().rss+sum(c.memory_info().rss for c in process.children(recursive=True))
            except psutil.NoSuchProcess:
                rss=0
            elapsed=time.monotonic()-started
            size=sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
            log.write(json.dumps(dict(seconds=elapsed,RSS_bytes=rss,bytes=size))+"\n")
            log.flush()
            require(elapsed<=allowed and rss<=q["limits"]["rss_bytes"] and size<=q["limits"]["output_bytes"]
                    and (deadline-datetime.now(deadline.tzinfo)).total_seconds()>=q["limits"]["audit_reserve_seconds"],
                    "wall / RSS / output / audit reserve limit")
            time.sleep(1)
    return time.monotonic()-started


def argv_check(a):
    require(sys.flags.isolated and sys.dont_write_bytecode,"isolated CPU runtime")
    request=Path(a.request).resolve(strict=True)
    require(record(request)["sha256"]==a.request_sha256,"request SHA256")
    auth_path=Path(a.authorization).resolve(strict=True)
    require(record(auth_path)["sha256"]==a.authorization_sha256,"authorization SHA256")
    auth=load(auth_path)
    require(auth==dict(request_sha256=a.request_sha256,explicit_user_authorization=True,scope="CPR_P0C_FOLD_C_O1_F_ONCE"),
            "exact single authorization")
    q=load(request)
    require(q["schema"]=="bcsp-cpr-p0c-c-o1-f-v1" and q["scope"]==dict(
            fold="C",arms=["N","S","U","F","O1","Rand1"],cases=105,new_cases=104,reused_cases=1,
            model_calls=0,training_updates=0) and q["single_attempt"] is True and q["execution_authorized"] is False,
            "exact C scope")
    require(q["runtime"]==dict(executable=str(Path(sys.executable).resolve()),python=sys.version.split()[0],
            numpy=np.__version__,scipy=scipy.__version__,psutil=psutil.__version__),"frozen runtime")
    require(Path(q["entry"]["path"])==Path(__file__).resolve(),"launcher identity")
    bound(q["entry"])
    deadline=datetime.fromisoformat(q["deadline"])
    output=Path(q["output"])
    require(output.is_absolute() and output.resolve()==output and output.parent.is_dir(),"output path")
    return q,deadline,output


def supervise(q,deadline,out,a):
    require(not os.path.lexists(out),"fresh output")
    for k in ("entry","pilot_entry","core","case_entry","plan","cpu_contract","independent_audit","audit_case","pilot_auditor"):
        bound(q[k])
    _,_,_=checked_inputs(q)
    lim=q["limits"]
    require(lim["total_seconds"]==5400 and lim["audit_reserve_seconds"]==1080
            and 0<lim["rss_bytes"]<=8*2**30 and 0<lim["output_bytes"]<=16*2**30
            and lim["min_disk_bytes"]>=24*2**30,"frozen limits")
    allow=lim["total_seconds"]-lim["audit_reserve_seconds"]-lim["prior_pilot_seconds"]
    require((deadline-datetime.now(deadline.tzinfo)).total_seconds()>=lim["total_seconds"]-lim["prior_pilot_seconds"]
            and shutil.disk_usage(out.parent).free>=lim["min_disk_bytes"]
            and psutil.virtual_memory().available>=lim["rss_bytes"],"launch resource readiness")
    out.mkdir()
    claim=dict(request_sha256=a.request_sha256,authorization_sha256=a.authorization_sha256,compute_seconds=allow)
    save(out/"claim.json",claim)
    cmd=[sys.executable,"-I","-B",str(Path(__file__).resolve()),"--request",a.request,
         "--request-sha256",a.request_sha256,"--authorization",a.authorization,
         "--authorization-sha256",a.authorization_sha256,"--worker"]
    try:
        with (out/"worker.log").open("xb") as log, subprocess.Popen(cmd,stdout=log,stderr=log) as proc:
            try:
                elapsed=resource_guard(proc,out,q,allow,deadline)
                require(proc.returncode==0 and elapsed<=allow,"worker exit or elapsed limit")
            except BaseException:
                if proc.poll() is None:
                    proc.kill();proc.wait()
                raise
        done=load(out/"completion.json")
        require(done["status"]=="C_FOLD_O1_F_COMPLETE_AWAITING_READONLY_AUDIT","worker completion")
        bound(done["summary"]);bound(done["case_ledger"])
        require(sum(p.stat().st_size for p in out.rglob("*") if p.is_file())<=lim["output_bytes"]
                and (deadline-datetime.now(deadline.tzinfo)).total_seconds()>=lim["audit_reserve_seconds"],
                "final output and audit reserve")
        save(out/"execution_exit.json",dict(status="EXIT_ZERO_AWAITING_READONLY_FREEZE",seconds=elapsed,
                                            request_sha256=a.request_sha256))
    except BaseException as e:
        save(out/"failure.json",dict(status="FAILED_STOP_NO_RETRY",error=repr(e)))
        raise


def main():
    p=argparse.ArgumentParser()
    for n in ("request","request-sha256","authorization","authorization-sha256"):
        p.add_argument("--"+n,required=True)
    p.add_argument("--worker",action="store_true")
    a=p.parse_args()
    q,deadline,out=argv_check(a)
    if a.worker:
        claim=load(out/"claim.json")
        require(claim["request_sha256"]==a.request_sha256 and claim["authorization_sha256"]==a.authorization_sha256
                and not (out/"cases").exists() and not (out/"execution_exit.json").exists()
                and not (out/"failure.json").exists(),"supervisor claim and unused worker")
        worker(q,out)
    else:
        supervise(q,deadline,out,a)


if __name__=="__main__":
    main()

