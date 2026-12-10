"""Unified PV1-CB CPU scoring. All weights remain outside the scoring process."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile
import time

import numpy as np
import psutil
import scipy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from pv1_cb_native420_once import exact,file_pin,require,sha,validate_scope,write_json

SCHEMA="PV1_CB_CD_NATIVE840_CPU_SCORE_V1"
ARMS=("PCN8","Ada8-DN","M8","T8")
BASELINES=ARMS[:2]
PAIRS=tuple((a,b) for a in ARMS[2:] for b in BASELINES)
STAGES=("coarse","dense")
COUNTS=dict(folds=2,cases=210,new_predictions=420,historical_predictions=420,model_rows=840,stage_rows=1680,pair_cases=840)
# Frozen replay tolerances apply only to the same historical prediction and metric.
REPLAY_ATOL=1e-9


def asset(pin):
    return json.loads(exact(pin).read_bytes())


def archive(path,manifest_bytes):
    manifest=json.loads(manifest_bytes)
    require(len(manifest["rows"]) in (210,420),"archive scope")
    found={}
    with tarfile.open(path,"r|gz") as tar:
        entry=next(iter(tar))
        require(entry.name=="prediction_manifest.json" and entry.isfile() and entry.size==len(manifest_bytes)
                and tar.extractfile(entry).read()==manifest_bytes,"embedded manifest")
        for info in manifest["rows"]:
            member=tar.next()
            a=info["member"]
            require(member is not None and member.isfile() and Path(member.name).name==member.name==a["name"]
                    and member.size==a["bytes"] and 0<member.size<8<<20,"archive inventory")
            raw=tar.extractfile(member).read()
            require(sha(raw)==a["sha256"],"prediction member SHA256")
            key=(info.get("fold"),info["arm"],info["case_id"])
            require(key not in found,"duplicate case/arm")
            found[key]=(raw,info)
        require(tar.next() is None,"extra archive member")
    return found


def decode_baseline(raw,row,arm):
    children=16 if arm=="PCN8" else 32
    with np.load(io.BytesIO(raw),allow_pickle=False) as arr:
        q,p,parent,slot=(arr[k] for k in ("coarse","dense","parent_index","child_slot"))
        center,scale=arr["center"],arr["scale"]
    require(q.shape==(8192//children,3) and p.shape==(8192,3) and q.dtype==p.dtype==np.float32
            and np.isfinite(q).all() and np.isfinite(p).all(),"baseline Q/P")
    j=np.arange(8192)
    require(np.array_equal(parent,j//children) and np.array_equal(slot,j%children),"baseline parent and child order")
    norm=row["normalization"]
    require(np.array_equal(center,norm["center"]) and scale.shape==() and float(scale)==norm["scale"],"world transform")
    return dict(coarse=q,prediction=p,parent_index=parent)


def transfer(vectors,ref):
    c=vectors["coarse"]["A1_to_pred"]
    p=vectors["dense"]["A1_to_pred"]
    weights=ref["a_weights"]
    joint=ref["a_is_j"].astype(bool)
    out={}
    for label,mask in (("E",~joint),("J",joint)):
        w=weights[mask]
        den=float(w.sum())
        for threshold in (2.,3.):
            x,y=c[mask]<=threshold,p[mask]<=threshold
            a={key:float(w[where].sum()) for key,where in
               (("S00",~x&~y),("S01",~x&y),("S10",x&~y),("S11",x&y))}
            require(np.isclose(sum(a.values()),den,atol=1e-9,rtol=1e-12),"transition area conservation")
            initially_uncovered=a["S00"]+a["S01"]
            initially_covered=a["S10"]+a["S11"]
            out[label+f"@{int(threshold)}"]=dict(area_mm2=a,total_mm2=den,
                gain_all=a["S01"]/den if den else None,loss_all=a["S10"]/den if den else None,
                recovery_given_coarse_miss=a["S01"]/initially_uncovered if initially_uncovered else None,
                loss_given_coarse_hit=a["S10"]/initially_covered if initially_covered else None)
    return out


def replay(actual,old):
    require(actual["legacy"]["severe_geometry"]==old["legacy"]["severe_geometry"],"historical severe replay")
    for stage in STAGES:
        x,y=actual["stages"][stage]["metrics"],old["stages"][stage]["metrics"]
        require(x.keys()==y.keys() and all(abs(x[k]-y[k])<=REPLAY_ATOL for k in x),"historical metric replay")


def summarize(rows,cases,source_ids,draws,helper):
    by={(r["case_id"],r["arm"]):r for r in rows}
    require(len(by)==len(rows)==4*len(cases),"score pairing")
    groups=[[c for c in cases if c["source_id"]==s] for s in source_ids]
    require(len(groups)==21 and all(len(g)==5 for g in groups),"source groups")
    def report(x):
        return dict(mean=float(x.mean()),CI95=np.percentile(x[draws].mean(axis=1),[2.5,97.5]).tolist(),
                    by_source=x.tolist(),cases=105,sources=21)
    def caseval(c,arm,stage,key):
        return by[c["case_id"],arm]["stages"][stage]["metrics"][key]
    absolute={s:{} for s in STAGES}
    differences={f"{a}_minus_{b}":{s:{} for s in STAGES} for a,b in PAIRS}
    pairs={f"{a}_minus_{b}":[] for a,b in PAIRS}
    for a,b in PAIRS:
        for c in cases:
            x,y=(by[c["case_id"],k] for k in (a,b))
            pairs[f"{a}_minus_{b}"].append(dict(case_id=c["case_id"],source_id=c["source_id"],
              candidate_severe=x["legacy"]["severe_geometry"],baseline_severe=y["legacy"]["severe_geometry"],
              raw={s:{k:(val-y["stages"][s]["metrics"][k])*helper.units(k)[0]
                      for k,val in x["stages"][s]["metrics"].items()} for s in STAGES}))
    for s in STAGES:
        keys=rows[0]["stages"][s]["metrics"].keys()
        require(all(r["stages"][s]["metrics"].keys()==keys for r in rows),"common metric fields")
        for k in keys:
            factor,abs_unit,diff_unit=helper.units(k)
            vals={a:np.array([np.mean([caseval(c,a,s,k) for c in group])*factor for group in groups]) for a in ARMS}
            absolute[s][k]=dict(unit=abs_unit,arms={a:report(x) for a,x in vals.items()})
            for a,b in PAIRS:
                raw=np.array([np.mean([caseval(c,a,s,k)-caseval(c,b,s,k) for c in group])*factor for group in groups])
                oriented=None if k=="radius_gyration_ratio" else -raw if helper.favorable_up(k) else raw
                z=oriented if oriented is not None else raw
                leave=(z.sum()-z)/20
                differences[f"{a}_minus_{b}"][s][k]=dict(unit=diff_unit,raw=report(raw),oriented=None if oriented is None else report(oriented),
                    strictly_improved_sources=None if oriented is None else int((oriented<0).sum()),
                    leave_one_source_range=[float(leave.min()),float(leave.max())],
                    defect_raw_means={d:float(np.mean([caseval(c,a,s,k)-caseval(c,b,s,k) for c in cases
                                      if c["case_id"].split("__")[-1]==d])*factor)
                                      for d in sorted({c["case_id"].split("__")[-1] for c in cases})})
    severe={}
    for key,seq in pairs.items():
        severe[key]={name:[r["case_id"] for r in seq if (r["candidate_severe"],r["baseline_severe"])==flags]
                     for name,flags in (("new",(True,False)),("rescued",(False,True)),("common",(True,True)),("neither",(False,False)))}
    return pairs,dict(source_ids=source_ids,absolute=absolute,differences=differences,
                      severe=severe,confidence_intervals="descriptive frozen 2000-draw source bootstrap")


def preflight(q):
    require(q["schema"]==SCHEMA and q["counts"]==COUNTS and q["automatic_retry"] is False,"request scope")
    require(Path(sys.executable).resolve()==exact(q["python"]) and
            q["versions"]==dict(numpy=np.__version__,scipy=scipy.__version__,psutil=psutil.__version__),"CPU environment")
    for rec in (q["entry"],q["native_helpers"],q["plan"]):exact(rec)
    a=asset(q["prediction_audit"])
    d=asset(q["download_receipt"])
    require(d["prediction_audit_sha256"]==q["prediction_audit"]["sha256"] and d["member_count"]==421
            and a["scope_sha256"]==q["scope"]["sha256"],"new predictions provenance")
    for pin in d["files"].values():exact(pin)
    scope=asset(q["scope"])
    validate_scope(scope)
    require(set(q["folds"])=={"D","C"},"scoring folds")
    for fold,f in q["folds"].items():
        for pin in (*f["implementation"].values(),*f["history_predictions"].values(),f["history_scores"],
                    f["bootstrap"],f["history_audit"]):exact(pin)
        cases=asset(f["case_index"])["cases"]
        for row,native in zip(cases,scope[fold],strict=True):
            require(all(row[k]==native[k] for k in ("case_id","source_id","normalization"))
                    and row["point_file"]["sha256"]==native["input"]["sha256"],"frozen scorer identity")
        draws=np.load(exact(f["bootstrap"]),allow_pickle=False)
        require(draws.shape==(2000,21) and draws.dtype.kind in "iu" and 0<=draws.min()<=draws.max()<21,"bootstrap")
    return d,scope


def run(q,digest,download,scope):
    out=Path(q["output"])
    out.mkdir()
    t0=time.monotonic()
    process=psutil.Process()
    count=0
    try:
        write_json(out/"attempt_started.json",dict(request_sha256=digest,automatic_retry=False))
        files=download["files"]
        new=archive(exact(files["predictions.tar.gz"]),exact(files["prediction_manifest.json"]).read_bytes())
        with (out/"model_scores.jsonl").open("x",encoding="utf-8",newline="\n") as log:
            for fold, config in q["folds"].items():
                sys.path.insert(0,str(Path(config["implementation"]["entry"]["path"]).parent))
                helper=load_frozen(config["implementation"]["entry"])
                mods={k:helper.load_module(config["implementation"][k]) for k in ("m0_helper","geometry","legacy","pv_metric")}
                metric,legacy,pv=(mods[k] for k in ("geometry","legacy","pv_metric"))
                old=config["history_predictions"]
                history=archive(exact(old["predictions.tar.gz"]),exact(old["prediction_manifest.json"]).read_bytes())
                with exact(config["history_scores"]).open(encoding="utf-8") as f:
                    prior={(r["arm"],r["case_id"]):r for r in map(json.loads,f)}
                require(len(prior)==len(history)==210,"reference replay scope")
                cases=asset(config["case_index"])["cases"]
                draw=np.load(exact(config["bootstrap"]),allow_pickle=False)
                rows=[]
                for row in cases:
                    require(time.monotonic()-t0<q["limits"]["wall_s"] and process.memory_info().rss<q["limits"]["max_rss_bytes"],"CPU resource guard")
                    cid=row["case_id"]
                    with np.load(exact(row["point_file"]),allow_pickle=False) as payload:
                        target=payload["implant"]
                    require(target.shape==(8192,3) and target.dtype==np.float32 and np.isfinite(target).all()
                            and sha(target.tobytes())==row["target_array_sha256"],"G8 identity")
                    with np.load(exact(row["reference"]),allow_pickle=False) as f:
                        ref={k:f[k] for k in f.files}
                    a2,weights,regions=metric.a2_reference(ref)
                    np.testing.assert_array_equal(weights.reshape(-1,4).sum(1),ref["a_weights"])
                    np.testing.assert_array_equal(regions,np.repeat(ref["a_is_j"],4))
                    gt=metric.world_points(target,row["normalization"])
                    for arm in ARMS:
                        old_arm=arm not in BASELINES
                        if old_arm:
                            raw,info=history.pop((None,arm,cid))
                            array=helper.decode(raw,row,info["trace"])
                        else:
                            raw,info=new.pop((fold,arm,cid))
                            array=decode_baseline(raw,row,arm)
                        require(info["source_id"]==row["source_id"],"source identity")
                        scores,vectors,old_metrics=helper.score_one(array,row["normalization"],ref,a2,gt,metric,legacy,pv)
                        scored=dict(fold=fold,arm=arm,case_id=cid,source_id=row["source_id"],
                                  stages=scores,legacy=old_metrics,coverage_transition=transfer(vectors,ref),
                                  prediction_sha256=sha(raw),reference_sha256=row["reference"]["sha256"],historical_reference=old_arm)
                        if old_arm:
                            prev=prior.pop((arm,cid))
                            require(prev["prediction_sha256"]==scored["prediction_sha256"] and
                                    prev["reference_sha256"]==scored["reference_sha256"],"historical score provenance")
                            replay(scored,prev)
                        log.write(json.dumps(scored,separators=(",",":"),allow_nan=False)+"\n")
                        rows.append(scored)
                        count+=1
                require(not history and not prior,"remaining historical predictions")
                pairs,summary=summarize(rows,cases,config["source_ids"],draw,helper)
                write_json(out/f"{fold}_paired_cases.json",pairs)
                write_json(out/f"{fold}_source_summary.json",summary)
                sys.path.pop(0)
        require(not new and count==840,"final score counts")
        write_json(out/"completion.json",dict(status="COMPLETE_PENDING_READONLY_AUDIT",
            request_sha256=digest,counts=COUNTS,elapsed_s=time.monotonic()-t0,
            files={x.name:file_pin(x) for x in sorted(out.iterdir())}))
    except BaseException as exc:
        write_json(out/"failure.json",dict(request_sha256=digest,rows=count,error=f"{type(exc).__name__}: {exc}"))
        raise


def load_frozen(pin):
    import importlib.util
    path=exact(pin)
    spec=importlib.util.spec_from_file_location(path.stem,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[path.stem]=module
    spec.loader.exec_module(module)
    return module


def main():
    p=argparse.ArgumentParser()
    p.add_argument("request",type=Path)
    p.add_argument("sha256")
    p.add_argument("authorization",type=Path)
    a=p.parse_args()
    rb=a.request.read_bytes()
    require(sha(rb)==a.sha256,"request SHA256")
    q=json.loads(rb)
    require(json.loads(a.authorization.read_bytes())==dict(schema=SCHEMA+"_AUTHORIZATION",
            request_sha256=a.sha256,explicit_user_authorization=True),"separate scoring authorization")
    out=Path(q["output"])
    require(out.parent==HERE and not os.path.lexists(out) and
            psutil.virtual_memory().available>=q["limits"]["min_host_available_bytes"] and
            shutil.disk_usage(HERE).free>=q["limits"]["min_disk_bytes"],"CPU output and resources")
    download,scope=preflight(q)
    run(q,a.sha256,download,scope)


if __name__=="__main__":
    main()
