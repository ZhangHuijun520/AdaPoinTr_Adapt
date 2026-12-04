"""Single-run continuation of the frozen P1-NET HO55 engineering pilot."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import sys
import time

import psutil


def need(ok,message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def subset(rec):
    return {k:rec[k] for k in ("path","bytes","sha256")}


def exact(rec):
    p=Path(rec["path"])
    need(p.is_absolute() and p.resolve(strict=True)==p and p.is_file() and
         p.stat().st_size==rec["bytes"] and sha(p)==rec["sha256"],"frozen launcher "+p.name)
    return p


def validate(q,helper):
    checked=helper["checked"]
    need(q["schema"]=="cpr-ds-p1-net-ho55-continuation-v2" and
         q["status"]=="AWAITING_EXPLICIT_AUTHORIZATION","continuation identity")
    for r in q["bindings"].values():checked(r)
    b=read(checked(q["bindings"]["budget_revision"]))
    a=read(checked(q["bindings"]["retiming_audit"]))
    need(b["cumulative_cap_s"]==2400 and b["final_audit_reserve_s"]==360 and
         b["retiming_audit"]==q["bindings"]["retiming_audit"] and
         b["charged_before_dispatch_s"]==a["budget"]["elapsed_s"],"amended budget")
    need(b["remaining_50_projection_s"]==a["budget"]["remaining_50_projection_s"] and
         b["charged_before_dispatch_s"]+b["remaining_50_projection_s"]+360<=2400,"budget readiness")
    visible=read(checked(q["bindings"]["visible_audit"]))
    expected=visible["case_order"]
    need(q["case_order"]==expected and len(expected)==len(set(expected))==55,"HO source order")
    reused=q["reused"]
    jobs=q["jobs"]
    new=[x["visible"]["case_id"] for x in jobs]
    ids=[x["case_id"] for x in reused]
    need(len(jobs)==len(set(new))==50 and len(reused)==len(set(ids))==5 and
         set(ids).isdisjoint(new) and [i for i in expected if i not in ids]==new and
         set(ids)|set(new)==set(expected),"complete disjoint continuation")
    need(q["counts"]==dict(new_cases=50,reused_cases=5,new_complete_scores=300,
         new_independent_scores=300,model_calls=0,new_selection=0),"workload contract")
    prior={r["case_id"]:r for r in a["cases"]}
    for r in reused:
        row=prior[r["case_id"]]
        need(r["selected"]["sha256"]==row["selected_sha256"] and
             r["evaluation"]["sha256"]==row["full_score_sha256"] and
             r["independent"]==subset(row["independent_receipt"]),"reused freeze identity")
        for k in ("selected","evaluation","independent"):checked(r[k])
    return b


def execute(q,helper,rh,ah):
    start=time.monotonic()
    b=validate(q,helper)
    checked,save,managed=(helper[k] for k in ("checked","save","managed"))
    out=Path(q["output"])
    limits=q["limits"]
    worker=checked(q["worker"])
    need(out.parent.resolve(strict=True)==out.parent and not out.exists(),"fresh full-fold output")
    need(psutil.virtual_memory().available>=limits["min_available_RAM_bytes"] and
         shutil.disk_usage(out.parent).free>=limits["min_free_disk_bytes"],"startup resources")
    deadline=start+b["cumulative_cap_s"]-b["charged_before_dispatch_s"]-b["final_audit_reserve_s"]
    out.mkdir()
    save(out/"attempt.json",dict(request_sha256=rh,authorization_sha256=ah))
    rows=[]
    try:
        for row in q["jobs"]:
            tick=time.monotonic()
            need(tick<deadline,"remaining execution budget")
            v,e=row["visible"].copy(),row["evaluate"].copy()
            cid=v["case_id"]
            v.update(output=str(out/(cid+"_selected.npz")))
            vv=managed([sys.executable,"-I","-B",str(worker),"visible"],v,out,cid+"_visible",deadline,limits["worker_RSS_bytes"])
            e.update(selected=subset(vv["receipt"]),output=str(out/(cid+"_evaluation.json")))
            ev=managed([sys.executable,"-I","-B",str(worker),"evaluate"],e,out,cid+"_evaluation",deadline,limits["worker_RSS_bytes"])
            payload=dict(evaluate=e,visible_job=v,worker=q["worker"],result=subset(ev["receipt"]),
                         output=str(out/(cid+"_audit.json")))
            argv=[sys.executable,"-I","-B",q["bindings"]["independent_entry"]["path"],"--independent"]
            au=managed(argv,payload,out,cid+"_audit",deadline,limits["worker_RSS_bytes"])
            rows.append(dict(case_id=cid,visible=vv,evaluation=ev,independent=au,wall_s=time.monotonic()-tick))
            need(time.monotonic()<deadline and sum(p.stat().st_size for p in out.iterdir())<=limits["output_bytes"]
                 and shutil.disk_usage(out).free>=8*2**30,"production resource cap")
            if len(rows)%5==0:print(json.dumps(dict(completed=len(rows))),flush=True)
        elapsed=time.monotonic()-start
        by_id={r["case_id"]:dict(case_id=r["case_id"],origin="new",evaluation=subset(r["evaluation"]["receipt"]),
            selected=subset(r["visible"]["receipt"]),independent=subset(r["independent"]["receipt"])) for r in rows}
        by_id.update({r["case_id"]:dict(r,origin="reused") for r in q["reused"]})
        save(out/"completion.json",dict(status="HO55_NET_COMPLETE_AWAITING_READONLY_FREEZE",rows=rows,
             exact_case_index=[by_id[i] for i in q["case_order"]],counts=q["counts"],elapsed_s=elapsed,
             charged_before_dispatch_s=b["charged_before_dispatch_s"],final_audit_reserve_s=360,
             request_sha256=rh,authorization_sha256=ah,scientific_gate="NOT_RUN"))
    except BaseException as exc:
        save(out/"failure.json",dict(status="FAILED_STOP_NO_RETRY",error=str(exc),rows=rows,elapsed_s=time.monotonic()-start))
        raise


if __name__=="__main__":
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.optimize==0,"isolated launcher")
    p=argparse.ArgumentParser()
    for key in ("request","request-sha256","authorization","authorization-sha256"):
        p.add_argument("--"+key,required=True)
    args=p.parse_args()
    need(sha(args.request)==args.request_sha256 and sha(args.authorization)==args.authorization_sha256 and
         read(args.authorization)==dict(request_sha256=args.request_sha256,explicit_user_authorization=True),
         "authorization")
    q=read(args.request)
    need(exact(q["entry"])==Path(__file__).resolve() and Path(sys.executable).resolve()==Path(q["python"]),
         "runtime identity")
    helper=runpy.run_path(str(exact(q["bindings"]["independent_entry"])))
    execute(q,helper,args.request_sha256,args.authorization_sha256)
