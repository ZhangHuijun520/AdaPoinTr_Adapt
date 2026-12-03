"""Formal read-only freeze of the HO evaluation, followed by local closeout."""
from collections import defaultdict
from contextlib import redirect_stdout
from datetime import datetime, timezone, timedelta
import hashlib
import io
import json
import math
from pathlib import Path
import runpy
import sys
import time

import numpy as np


REQUEST = "95ad6160978dc4312ed3c5e4880e5ad8bb416d90776806c5708ecf9c3216efd9"
AUTH = "83be3b67940031ac8dded7e1aaa22a6d79450fd30bde73ffa0820c43178567a6"
COMPLETION = "da6a37058e8689c8bcf378165717d1d76094b0da281d761d58ebc4222f69c769"
VISIBLE_AUDIT = "864329523a885627381dece1638743215716dc3991c333411e98482c0dc00c69"
RATES = ("SafePrec","SupportFDR","InsertFAR","InsertFar20")
ARMS = ("G","GD","GH","Full","Hperm")
BASES = tuple(f"B{i}" for i in range(6))
AXES = ("y_AP","r_AP","non_support_AP","insert_AP")
SEED = 2026120207


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def record(p):
    p=Path(p)
    need(p.resolve(strict=True)==p and p.is_file(),"exact file path")
    b=p.read_bytes()
    return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def read(p,digest):
    need(record(p)["sha256"]==digest,"SHA256 mismatch: "+p.name)
    return json.loads(p.read_bytes())


def paired(d,sources):
    valid=[s for s in sources if d[s] is not None]
    v=np.array([d[s] for s in valid],np.float64)
    n=len(v)
    if not n:
        return dict(n=0,point=None,CI=None,LOO_min=None,LOO_max=None,positive=0,sources=[],indices=[])
    idx=np.random.default_rng(SEED).integers(n,size=(2000,n))
    loo=[np.delete(v,i).mean() for i in range(n)] if n>1 else []
    return dict(n=n,point=v.mean(),CI=np.percentile(v[idx].mean(axis=1),(2.5,97.5)),
                LOO_min=min(loo) if loo else None,LOO_max=max(loo) if loo else None,
                positive=int((v>0).sum()),sources=valid,indices=idx)


def compare(saved,calc):
    for k,v in calc.items():
        if v is None or isinstance(v,str) or k=="sources":
            need(saved[k]==v,"matching field "+k)
        else:
            np.testing.assert_allclose(saved[k],v,atol=1e-12,rtol=1e-12,err_msg="matching field "+k)


def ap(ys,xs):
    truth=np.concatenate(ys)
    value=np.concatenate(xs)
    if not 0<truth.sum()<len(truth):
        return None
    _,index=np.unique(value,return_inverse=True)
    mass=np.bincount(index)[::-1]
    hits=np.bincount(index,weights=truth)[::-1]
    return math.fsum(hits*np.cumsum(hits)/np.cumsum(mass))/hits.sum()


def independent_ap_and_fixed(c,a):
    ledger=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    fixed=defaultdict(lambda:defaultdict(lambda:np.zeros(7)))
    budgets=(81,245,409)
    for r,row in zip(c["rows"],a["rows"],strict=True):
        src=r["source_id"]
        p=Path(r["artifact"]["path"])
        scores=Path(row["files"]["scores"]["path"])
        with np.load(p,allow_pickle=False) as lab,np.load(scores,allow_pickle=False) as z:
            f=z["F"]
            is_f=np.zeros(16384,bool);is_f[f]=True
            outside=np.flatnonzero(~is_f)
            x,rr,bb,y,far=(lab[k] for k in ("a","r","b","y","far20"))
            y_rules=((y,f),(rr,f),(~bb,f),(~rr,outside))
            for i,method in enumerate((*BASES,*ARMS)):
                if i<6:
                    score=z["B0_B5"][:,i]
                    vals=(score,score,score,-score)
                    t=f[np.argsort(-score[f],kind="stable")[:409]]
                    l=outside[np.argsort(score[outside],kind="stable")[:409]]
                else:
                    j=i-6
                    vals=(z["y_rank"][j],z["p_r"][j],1-z["p_b"][j],-z["a_hat"][j])
                    t=f[np.argsort(-vals[0][f],kind="stable")[:409]]
                    l=outside[np.argsort(-vals[-1][outside],kind="stable")[:409]]
                    np.testing.assert_array_equal(t,z["fixed409_T"][j])
                    np.testing.assert_array_equal(l,z["fixed409_L"][j])
                for axis,(g,ids),v in zip(AXES,y_rules,vals,strict=True):
                    ledger[src][method][axis].append((g[ids],v[ids]))
                for k in budgets:
                    d,i=t[:k],l[:k]
                    values=np.array([k,y[d].sum(),bb[d].sum(),rr[i].sum(),far[i].sum(),
                                     math.fsum(x[d]),math.fsum(x[i])])
                    np.testing.assert_allclose(values,r["fixed"][method][str(k)],rtol=1e-12,atol=1e-10)
                    if k==409:
                        fixed[method][src]+=values
    groups={}
    for src,methods in ledger.items():
        groups[src]={}
        for method,axes in methods.items():
            groups[src][method]={}
            for axis,vecs in axes.items():
                truth,scores=zip(*vecs)
                value=ap(truth,scores)
                target=c["source_readouts"][src][method][axis]["AP"]
                need((value is target is None) or (value is not None and target is not None and
                     math.isclose(value,target,rel_tol=1e-12,abs_tol=1e-12)),"independent AP")
                groups[src][method][axis]=value
    return groups,fixed


def check_gates(c,groups,fixed):
    sources=sorted(groups)
    match=c["matched_by_source"]
    match_p={}
    for name,metrics in c["matched_pairs"].items():
        match_p[name]={}
        for key,saved in metrics.items():
            def val(r):
                return r["distance_gain_mm"] if key=="distance_gain_mm" else r["metrics"][key]
            d={}
            for src in sources:
                a,b=val(match["GD_policy"][src]),val(match[name][src])
                d[src]=None if a is None or b is None else a-b
            match_p[name][key]=calc=paired(d,sources)
            compare(saved,calc)
    ap_p={}
    for name,metrics in c["source_AP_pairs"].items():
        arm,base=name.split("-")
        ap_p[name]={}
        for axis,saved in metrics.items():
            d={}
            for src in sources:
                a,b=groups[src][arm][axis],groups[src][base][axis]
                d[src]=None if a is None or b is None else a-b
            ap_p[name][axis]=calc=paired(d,sources)
            compare(saved,calc)
    eps=1e-12
    vals={}
    def put(group,key,v):
        vals[group,key]=v
    info=ap_p["GD-B2"]
    for axis in ("y_AP","r_AP","insert_AP"):
        put("P1-1",axis,info[axis]["n"])
    gd=c["matched"]["GD_policy"]["metrics"]
    put("P1-1","opportunity_sources",gd["opportunity_sources"])
    def ap_gate(g,base,d):
        for key,v in (("y_AP",d["point"]),("CI_lower",d["CI"][0]),("LOO_min",d["LOO_min"]),("positive",d["positive"])):
            put(g,base+"_"+key,v)
    d=info["y_AP"]
    for k,v in (("y_AP_increment",d["point"]),("y_AP_CI_lower",d["CI"][0]),("y_AP_LOO_min",d["LOO_min"]),
                ("y_AP_strict_positive",d["positive"]),("r_AP_increment",info["r_AP"]["point"]),
                ("insert_AP_increment",info["insert_AP"]["point"])):
        put("P1-3",k,v)
    def fixedrate(method,j):
        return float(np.mean([fixed[method][s][j]/fixed[method][s][0] for s in sources]))
    put("P1-3","fixed409_safe_increment",fixedrate("GD",1)-fixedrate("B2",1))
    for m in ("source_macro","row_micro"):
        for k in RATES:
            put("P1-5",m+"_"+k,gd[m][k])
    counts=np.stack([match["GD_policy"][s]["counts"] for s in sources])
    active=counts[:,0]>0
    gains=np.divide(counts[:,5]-counts[:,6],counts[:,0],out=np.zeros(len(sources)),where=active)
    indexes=np.random.default_rng(SEED).integers(11,size=(2000,11))
    np.testing.assert_array_equal(indexes,c["bootstrap_indices"])
    need(sources==c["bootstrap_sources"],"canonical bootstrap sources")
    valid=active[indexes].sum(1)
    boot=gains[indexes].sum(1)[valid>0]/valid[valid>0]
    put("P1-5","distance_gain_mm",gains[active].mean())
    put("P1-5","distance_gain_CI_lower_mm",np.percentile(boot,2.5))
    put("P1-5","opportunity_recall",gd["opportunity_recall"])
    put("P1-5","no_action_bootstrap",(valid==0).mean())
    for k in ("mean_k","active_sources","active_cases","opportunity_sources"):
        put("P1-6",k,gd[k])
    safe=match_p["B2"]["SafePrec"]
    for k,v in (("safe_vs_B2",safe["point"]),("safe_vs_B2_CI_lower",safe["CI"][0]),
                ("safe_vs_B2_LOO_min",safe["LOO_min"]),("safe_vs_B2_strict_positive",safe["positive"])):
        put("P1-7",k,v)
    for k in RATES[1:]:
        put("P1-7",k+"_vs_B2",match_p["B2"][k]["point"])
    put("P1-7","support_vs_Risk-only",match_p["Risk-only"]["SupportFDR"]["point"])
    put("P1-7","safe_vs_Risk-only",match_p["Risk-only"]["SafePrec"]["point"])
    for i,(m,x) in enumerate(zip(c["deletion_mean_pp"],c["deletion_max_pp"],strict=True)):
        name=("E" if i<4 else "J")+"@"+str((.5,1,2,3)[i%4])
        put("P1-8",name+"_mean",m);put("P1-8",name+"_max",x)
    put("P1-8","independent_bitmap_match",sum(r["deletion"]["verified"] for r in c["rows"]))
    put("P1-8","zero_support_deletion_implies_zero_loss",all(
        r["matched"]["GD_policy"][2] or not any(r["deletion"]["loss_pp"]) for r in c["rows"]))
    for base in ("GD","Hperm"):
        ap_gate("P1-9",base,ap_p["Full-"+base]["y_AP"])
        put("P1-9",base+"_fixed409_safe",fixedrate("Full",1)-fixedrate(base,1))
        put("P1-9",base+"_fixed409_support",fixedrate("Full",2)-fixedrate(base,2))
    thresholds={}
    def define(group,key,t):
        thresholds[group,key]=t
    for k in ("y_AP","r_AP","insert_AP","opportunity_sources"):
        define("P1-1",k,">=8")
    for k,t in (("y_AP_increment",">=0.05"),("y_AP_CI_lower",">0"),("y_AP_LOO_min",">0"),
                ("y_AP_strict_positive",">=8"),("r_AP_increment",">=0"),("insert_AP_increment",">=0"),
                ("fixed409_safe_increment",">=0")):
        define("P1-3",k,t)
    for m in ("source_macro","row_micro"):
        for k,t in zip(RATES,(">=0.9","<=0.05","<=0.05","<=0.01"),strict=True):
            define("P1-5",m+"_"+k,t)
    for k,t in (("distance_gain_mm",">0"),("distance_gain_CI_lower_mm",">0"),
                ("opportunity_recall",">=0.2"),("no_action_bootstrap","<=0.01")):
        define("P1-5",k,t)
    for k,t in (("mean_k",">=82"),("active_sources",">=8"),("active_cases",">=33"),("opportunity_sources",">=8")):
        define("P1-6",k,t)
    for k,t in (("safe_vs_B2",">=0.03"),("safe_vs_B2_CI_lower",">0"),("safe_vs_B2_LOO_min",">0"),
                ("safe_vs_B2_strict_positive",">=6"),("support_vs_Risk-only","<=0"),("safe_vs_Risk-only",">=0")):
        define("P1-7",k,t)
    for k in RATES[1:]:define("P1-7",k+"_vs_B2","<=0")
    for region in ("E","J"):
        for r in (.5,1,2,3):
            define("P1-8",f"{region}@{r}_mean","<=0.5")
            define("P1-8",f"{region}@{r}_max","<=2.0")
    define("P1-8","independent_bitmap_match","all 55")
    define("P1-8","zero_support_deletion_implies_zero_loss","true")
    for base in ("GD","Hperm"):
        for k,t in (("y_AP",">=0.02"),("CI_lower",">0"),("LOO_min",">0"),("positive",">=8"),
                    ("fixed409_safe",">=0"),("fixed409_support","<=0")):
            define("P1-9",base+"_"+k,t)
    saved={(r["gate_id"],r["key"]):r for r in c["gates"]}
    need(len(saved)==len(c["gates"]) and saved.keys()==vals.keys()==thresholds.keys(),"preregistered atomic gate inventory")
    groups_out=defaultdict(lambda:"PASS")
    for k,t in thresholds.items():
        r=saved[k]
        v=vals[k]
        need(r["applicable"] and r["threshold"]==t,"registered threshold")
        need(math.isclose(v,r["observed"],abs_tol=eps,rel_tol=eps),"independent observed value")
        # Exact ties compare at zero after the independent calculation is reconciled to roundoff.
        x=r["observed"]
        if t=="all 55":
            yes=x==55
        elif t=="true":
            yes=x is True
        elif t.startswith(">="):
            yes=x>=float(t[2:])
        elif t.startswith("<="):
            yes=x<=float(t[2:])
        else:
            yes=x>float(t[1:])
        status="PASS" if yes else "FAIL"
        need(status==r["status"],"atomic gate status")
        if status=="FAIL":groups_out[k[0]]="FAIL"
    out={g:groups_out[g] for g in c["group_status"]}
    need(out==c["group_status"],"group gate status")
    control=match_p["No-support-screen"]
    support=bool(control["SupportFDR"]["point"]<0 and control["SupportFDR"]["CI"][1]<0 and
                 control["SafePrec"]["point"]>=0)
    need(support==c["support_increment_supported"],"controlled support attribution")
    return out,len(saved)


def write_once(p,data):
    raw=(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf8")
    with p.open("xb") as stream:
        stream.write(raw)
    need(p.read_bytes()==raw,"new receipt readback")


def audit(directory):
    begin=time.monotonic()
    re=directory/"CPR_P1_HO55_label_evaluation_request_v1.json"
    auth=directory/"CPR_P1_HO55_label_evaluation_user_authorization_v1.json"
    done=directory/"once_HO55_label_evaluation_v1"/"completion.json"
    receipt=directory/"HO55_formal_post_evaluation_freeze_audit_v1.json"
    close=directory/"BCSP_CPR_P1_NO_ADVANCE_closeout_v1.json"
    need(not receipt.exists() and not close.exists(),"fresh freeze receipts")
    q=read(re,REQUEST)
    c=read(done,COMPLETION)
    need(read(auth,AUTH)==dict(request_sha256=REQUEST,explicit_user_authorization=True),"authorization chain")
    need(c["request_sha256"]==REQUEST and c["authorization_sha256"]==AUTH and
         c["visible_audit"]==q["visible_audit"] and q["visible_audit"]["sha256"]==VISIBLE_AUDIT,"evaluation provenance")
    attempt=read(done.parent/"attempt.json",record(done.parent/"attempt.json")["sha256"])
    need(attempt==dict(request_sha256=REQUEST,authorization_sha256=AUTH,visible_audit=q["visible_audit"],
                        CA_labels=0,HO55_authorized=True),"one attempt")
    frozen_inputs={k:q[k] for k in ("entry","frozen_plan","train_manifest","role_lock","CA_lock","RT_baseline_evidence",
                                 "visible_request","visible_audit","CPU_test")}
    frozen_inputs.update(q["modules"])
    for name,r in frozen_inputs.items():
        need(record(Path(r["path"]))==r,"bound input SHA256: "+name)
    a=read(Path(q["visible_audit"]["path"]),VISIBLE_AUDIT)
    need([r["case_id"] for r in q["rows"]]==a["case_order"] and len(q["rows"])==55 and
         len({r["source_id"] for r in q["rows"]})==11,"frozen cohort")
    need(0<c["elapsed_s"]<=q["limits"]["wall_seconds"] and 0<c["sampled_peak_rss_bytes"]<=q["limits"]["rss_bytes"]
         and c["label_bytes"]+done.stat().st_size+(done.parent/"attempt.json").stat().st_size<=q["limits"]["output_bytes"],
         "evaluation resource cap")
    verifier_path=Path(__file__).resolve().with_name("cpr_p1_ho55_verify_evaluation_v1.py")
    verification=runpy.run_path(str(verifier_path))["verify"]
    report=io.StringIO()
    with redirect_stdout(report):
        verification(done)
    basic=json.loads(report.getvalue())
    groups,fixed=independent_ap_and_fixed(c,a)
    gates,gate_count=check_gates(c,groups,fixed)
    need(gates["P1-1"]=="PASS" and any(gates[g]=="FAIL" for g in ("P1-3","P1-5","P1-6","P1-7","P1-8")) and
         c["scientific_decision_pending_freeze"]=="NO_ADVANCE","preregistered disposition")
    stamp=datetime.now(timezone(timedelta(hours=8))).isoformat()
    result=dict(status="HO55_FORMAL_POST_EVALUATION_FREEZE_AUDIT_PASS",time_bjt=stamp,request=record(re),
           authorization=record(auth),completion=record(done),evaluation_attempt=record(done.parent/"attempt.json"),
           audited_inputs=frozen_inputs,visible_audit=q["visible_audit"],audit_entry=record(Path(__file__).resolve()),
           independent_verifier=record(verifier_path),case_artifacts=[r["artifact"] for r in c["rows"]],
           scope=dict(cases=55,sources=11,labels=55,matched_controls=715,fixed_budgets=[81,245,409],
                      deletion_bitmap_groups_per_case=8,source_bootstrap=2000,atomic_gates=gate_count),
           audit_resources=dict(elapsed_s=time.monotonic()-begin,evaluation_wall_s=c["elapsed_s"],
                                evaluation_sampled_RSS_bytes=c["sampled_peak_rss_bytes"],
                                evaluation_bytes=c["label_bytes"]+done.stat().st_size+(done.parent/"attempt.json").stat().st_size),
           gates=gates,independent_recalculation=basic,new_raw_label_volume_reads=0,new_model_calls=0,
           new_training=0,remote_writes=0,scientific_disposition="NO_ADVANCE")
    write_once(receipt,result)
    write_once(close,dict(status="BCSP_CPR_P1_CLOSED_NO_ADVANCE",time_bjt=stamp,decision="NO_ADVANCE",
          audit=record(receipt),completion=record(done),frozen_policy=c["rows"][0]["k"] is not None and a["policy"],
          frozen_baseline=q["RT_main_baseline"],HO_cases=55,HO_sources=11,gate_groups=gates,
          core_failures=[g for g in ("P1-3","P1-5","P1-6","P1-7","P1-8") if gates[g]=="FAIL"],
          supported=dict(GD_B2_safe_deletion_AP_gain=basic["y_AP_gain"],
                         same_budget_safe_precision_gain=basic["matched_safe_gain"],
                         support_screen_increment=basic["support_increment"]),
          outcome_boundary=dict(P2_started=False,complete_reallocated_output_scored=False,
                                independent_generator_test=False,case_attribution_run=False),
          conclusion="The locked GD selection does not satisfy preregistered decision precision and shared-wall deletion protection."))
    print(json.dumps(dict(audit=record(receipt),closeout=record(close),gates=gates,atomic=gate_count,
                          disposition="NO_ADVANCE",elapsed_s=result["audit_resources"]["elapsed_s"])))


if __name__=="__main__":
    audit(Path(sys.argv[1]).resolve(strict=True))
