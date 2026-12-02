"""Independent read-only Fold C reconstruction and source-aggregation audit."""
import argparse
from datetime import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
from statistics import fmean
import sys
import time

import numpy as np
import psutil

ARMS=("N","S","F","O1","Rand1")
PAIR_NAMES=("O1_minus_N","O1_minus_S","O1_minus_F","O1_minus_Rand1","F_minus_N","F_minus_S")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def record(p):
    with p.open("rb") as f:
        return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.file_digest(f,"sha256").hexdigest())


def bound(row):
    p=Path(row["path"])
    require(p.is_absolute() and p.resolve()==p and row==record(p), "frozen input "+str(p))
    return p


def read(p):
    return json.loads(p.read_bytes())


def load_module(row,name):
    path=bound(row)
    s=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def verify_aggregate(rows, source_ids, draws, summary, same):
    groups={s:[r for r in rows if r["source_id"]==s] for s in source_ids}
    require(len(groups)==21 and all(len(v)==5 for v in groups.values()) and len(rows)==105,"105 paired cases by source")
    require(set(summary)=={"cases","sources","paired","native_transitions","union_J2_capacity","formal_gate_executed"}
            and summary["sources"]==source_ids and summary["cases"]==105 and summary["formal_gate_executed"] is False
            and set(summary["paired"])==set(PAIR_NAMES) and set(summary["native_transitions"])==set(ARMS),
            "summary schema")

    def check(metric, value, sign):
        v=[fmean(value(r) for r in g) for g in groups.values()]
        sampled=np.sort(np.mean(np.asarray(v)[draws],axis=1))
        ci=[]
        for q in (.025,.975):
            x=(len(sampled)-1)*q
            j=int(x)
            ci.append(float(sampled[j]+(x-j)*(sampled[j+1]-sampled[j])))
        loo=[fmean(v[:i]+v[i+1:]) for i in range(21)]
        same(metric,dict(mean=fmean(v),CI95=ci,LOO=[min(loo),max(loo)],
                         improved_sources=sum(sign*x>0 for x in v),by_source=v),"source metric")

    for k in PAIR_NAMES:
        l,r=k.split("_minus_")
        metrics=summary["paired"][k]
        keys=set(rows[0]["results"]["N"]["dense"])
        require(set(metrics)==keys|{"severe"},"score keyset")
        for name in keys:
            scale=100 if "Cover_at" in name or name=="far20" else 1
            check(metrics[name],lambda v:scale*(v["results"][l]["dense"][name]-v["results"][r]["dense"][name]),
                  1 if "Cover_at" in name else -1)
        a,b=({v["case_id"] for v in rows if v["results"][c]["severe_geometry"]} for c in (l,r))
        same(metrics["severe"],dict(left=len(a),right=len(b),new=sorted(a-b),rescued=sorted(b-a),common=sorted(a&b)),"severe pair")
    for arm in ARMS:
        for tau in ("2.0","3.0"):
            for region in "EJ":
                for key in ("Gain","Loss","Retained","Miss","Net"):
                    check(summary["native_transitions"][arm][tau][region][key],
                          lambda v:v["transfers"][arm][tau][region][key],-1 if key=="Loss" else 1)
    for arm in "NS":
        check(summary["union_J2_capacity"]["U_minus_"+arm],
              lambda v:v["union_coverage_pp"][0][0]-100*v["results"][arm]["dense"]["J_Cover_at_2"],1)


def run(path, rid, audit_dir):
    require(sys.flags.isolated and sys.dont_write_bytecode,"isolated auditor")
    require(record(path)["sha256"]==rid,"exact request")
    q=read(path)
    require(Path(q["independent_audit"]["path"])==Path(__file__).resolve() and bound(q["independent_audit"]).is_file(),
            "bound independent audit")
    deadline=datetime.fromisoformat(q["deadline"])
    out=Path(q["output"])
    done=read(out/"completion.json")
    exit_info=read(out/"execution_exit.json")
    claim=read(out/"claim.json")
    require(claim["request_sha256"]==exit_info["request_sha256"]==rid and
            exit_info["status"]=="EXIT_ZERO_AWAITING_READONLY_FREEZE"
            and done["status"]=="C_FOLD_O1_F_COMPLETE_AWAITING_READONLY_AUDIT" and not (out/"failure.json").exists(),
            "finished execution")
    require((done["new_cases"],done["reused_cases"],done["new_CPU_scores"],done["total_score_rows"],
             done["model_forwards"],done["optimizer_steps"])==(104,1,520,525,0,0),"total counts")
    lim=q["limits"]
    require(exit_info["seconds"]<=claim["compute_seconds"]==5400-1080-lim["prior_pilot_seconds"],"execution wall")
    audit_allow=lim["total_seconds"]-lim["prior_pilot_seconds"]-exit_info["seconds"]
    audit_start=time.monotonic()
    sampler=psutil.Process()
    resource=[json.loads(line) for line in (out/"resources.jsonl").read_bytes().splitlines()]
    require(resource and all(0<=x["seconds"]<=exit_info["seconds"] and 0<=x["RSS_bytes"]<=lim["rss_bytes"]
            and 0<=x["bytes"]<=lim["output_bytes"] for x in resource),"resource record")
    ledger=[json.loads(line) for line in bound(done["case_ledger"]).read_bytes().splitlines()]
    summary=read(bound(done["summary"]))
    ind=load_module(q["pilot_auditor"],"cpr_independent_primitives")
    adapt=load_module(q["audit_case"],"cpr_foldc_case_audit")
    a=read(bound(q["p0a"]))["folds"]["C"]
    prior=read(bound(q["pilot_audit"]))
    by={x["case"]["case_id"]:x["case"] for x in a["cases"]}
    require([r["case_id"] for r in ledger]==q["case_ids"] and len(by)==len(ledger)==len(set(q["case_ids"]))==105,"canonical ledger")
    exact_files=set()
    recomputed={}
    for i,r in enumerate(ledger,1):
        cid=r["case_id"]
        reuse=cid==prior["cases"]["C"]["case_id"]
        require(r["ordinal"]==i and r["reused_pilot"] is reuse and r["source_id"]==by[cid]["source_id"],"row provenance")
        res,arrays=bound(r["result"]),bound(r["arrays"])
        if reuse:
            require(r["result"]==q["pilot_case"]["result"] and r["arrays"]==q["pilot_case"]["arrays"],"reuse hash")
            meta=dict(result_sha256=r["result"]["sha256"],seconds=prior["cases"]["C"]["seconds"],
                      sampled_peak_rss=prior["cases"]["C"]["sampled_peak_rss"])
        else:
            expected=out/"cases"/f"{i:03d}"
            require(res==expected/"case_result.json" and arrays==expected/"arrays.npz","case output paths")
            exact_files.update((res,arrays))
            meta=dict(result_sha256=r["result"]["sha256"],seconds=r["seconds"])
        recomputed[cid]=adapt.audit_case(ind,"C",a,cid,res.parent,meta,reused=reuse)
        v=read(bound(r["result"]))
        ind.same(r["results"],{k:v["results"][k] for k in ARMS},"ledger scores")
        ind.same(r["transfers"],{k:v["transfers"][k] for k in ARMS},"ledger transitions")
        ind.same(r["union_coverage_pp"],v["union_coverage_pp"],"ledger capacity")
        bound(r["arrays"])
        require(sampler.memory_info().rss<=lim["rss_bytes"] and time.monotonic()-audit_start<=audit_allow
                and datetime.now(deadline.tzinfo)<deadline,"audit wall / RSS / deadline")
    require(len(exact_files)==208 and exact_files=={p for p in (out/"cases").rglob("*") if p.is_file()},"exact new per-case artifacts")
    draws=np.load(bound(q["bootstrap_indices"]),allow_pickle=False)
    require(np.array_equal(draws,np.random.Generator(np.random.PCG64(2026112811)).integers(0,21,size=(2000,21),dtype=np.int64)),"draws")
    verify_aggregate(ledger,q["source_ids"],draws,summary,ind.same)
    bound(done["case_ledger"]);bound(done["summary"])
    require(time.monotonic()-audit_start<=audit_allow and datetime.now(deadline.tzinfo)<deadline,"final audit budget")
    audit_dir.mkdir(exist_ok=False)
    result=dict(status="PASS_FORMAL_CPR_P0C_FOLD_C_READONLY_FREEZE",request_sha256=rid,cases=105,new_cases=104,
                reused_cases=1,scoring_rows=525,elapsed_seconds=time.monotonic()-audit_start,
                recomputed=recomputed,score_summary=done["summary"],source_summaries_recomputed=True,
                model_forwards=0,formal_gate_executed=False)
    with (audit_dir/"formal_freeze_receipt_v1.json").open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,allow_nan=False,indent=2)
    print(result["status"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--request",type=Path,required=True)
    p.add_argument("--request-sha256",required=True)
    p.add_argument("--audit-directory",type=Path,required=True)
    a=p.parse_args()
    run(a.request.resolve(),a.request_sha256,a.audit_directory.resolve())

