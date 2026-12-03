"""One bounded attribution of the frozen HO J@2/J@3 deletion loss."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import statistics
import sys
import time

import numpy as np
import psutil
from scipy.spatial import cKDTree


REQUEST="95ad6160978dc4312ed3c5e4880e5ad8bb416d90776806c5708ecf9c3216efd9"
COMPLETION="da6a37058e8689c8bcf378165717d1d76094b0da281d761d58ebc4222f69c769"
AUDIT="b3bb3ec288ed22e9dd57a8d847cbc72e17ca226f9e28284b6299ce792aac4eee"
CLOSEOUT="3cabcee1d60340a671402a8c51fd7d57c9d63ac3009e42b7176ea071a3b68b83"
SCOPE="HO55_J23_attribution_scope_v1.json"
REPORT="HO55_J23_attribution_result_v1.json"
KINDS=("sole","multiple","unresolved")


def need(ok,label):
    if not ok:
        raise ValueError(label)


def record(p):
    p=Path(p)
    need(p.resolve(strict=True)==p and p.is_file(),"exact path "+p.name)
    data=p.read_bytes()
    return dict(path=str(p),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def doc(r):
    p=Path(r["path"])
    need(record(p)==r,"changed evidence "+p.name)
    return json.loads(p.read_bytes())


def bound(p,sha):
    r=record(p)
    need(r["sha256"]==sha,"frozen identity "+p.name)
    return r,doc(r)


def module(r,name):
    p=Path(r["path"])
    need(record(p)==r,"changed source "+p.name)
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def save(path,value):
    data=(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode("utf-8")
    with path.open("xb") as f:
        f.write(data)
    need(path.read_bytes()==data,"evidence readback")
    return record(path)


def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def setup(p):
    qr,q=bound(p/"CPR_P1_HO55_label_evaluation_request_v1.json",REQUEST)
    cr,c=bound(p/"once_HO55_label_evaluation_v1"/"completion.json",COMPLETION)
    ar,a=bound(p/"HO55_formal_post_evaluation_freeze_audit_v1.json",AUDIT)
    zr,close=bound(p/"BCSP_CPR_P1_NO_ADVANCE_closeout_v1.json",CLOSEOUT)
    need(a["status"]=="HO55_FORMAL_POST_EVALUATION_FREEZE_AUDIT_PASS" and close["audit"]==ar and
         close["decision"]=="NO_ADVANCE" and a["completion"]==cr and a["request"]==qr,"frozen audit and closeout")
    visible=doc(q["visible_audit"])
    need(len(c["rows"])==55 and [r["case_id"] for r in c["rows"]]==visible["case_order"]==
         [r["case_id"] for r in q["rows"]],"frozen cohort order")
    return (qr,cr,ar,zr),q,c,visible


def select(rows):
    failed=[r for r in rows if max(r["deletion"]["loss_pp"][6:8])>2]
    sources=list(dict.fromkeys(r["source_id"] for r in failed))
    bad={r["case_id"] for r in failed}
    result=[dict(case_id=r["case_id"],source_id=r["source_id"],group="exceedance",k=r["k"]) for r in failed]
    for src in sources:
        matched=[r for r in failed if r["source_id"]==src]
        target=statistics.median(r["k"] for r in matched)
        options=[r for r in rows if r["source_id"]==src and r["case_id"] not in bad]
        need(bool(options),"same-source control exists")
        control=min(options,key=lambda r:(abs(r["k"]-target),r["case_id"]))
        result.append(dict(case_id=control["case_id"],source_id=src,group="control",k=control["k"],
                           matching_k=target,exceedance_cases=[r["case_id"] for r in matched]))
    need(len(result)==len({x["case_id"] for x in result})==13 and len(failed)==8 and len(sources)==5,
         "frozen bounded diagnostic size")
    return result


def freeze(p):
    records,_,c,_=setup(p)
    out=dict(status="HO55_J23_SCOPE_FROZEN",time_bjt=now(),request=records[0],completion=records[1],
             formal_audit=records[2],closeout=records[3],entry=record(Path(__file__).resolve()),
             selection_rule="All frozen J@2 or J@3 case losses >2.00 pp. For each affected source use one "
             "non-exceeding control from the same source, nearest k to the median k of its exceedance cases, "
             "ties broken by case ID. Preserve frozen source/case order for exceedances.",
             cases=select(c["rows"]),thresholds_mm=[2,3],max_cases=13,max_raw_volumes=26,
             wall_seconds=300,max_sampled_RSS_bytes=8*2**30,model_calls=0,training=0,
             added_ids_evaluated=0,new_reallocation=0)
    print(json.dumps(save(p/SCOPE,out)))


def reference(row,reader,metrics):
    d,a,o=reader(Path(row["defective"]["path"]))
    g,aa,oo=reader(Path(row["implant"]["path"]))
    need(np.array_equal(a,aa) and np.array_equal(o,oo),"physical frame agreement")
    need(hashlib.sha256(np.column_stack((a,o)).tobytes()).hexdigest()==row["affine_sha256"],"frozen physical frame")
    return metrics.surface_references(g,d,a,o)


def points_in_balls(centers,points,radius):
    """Independent direct support count for the face rows flagged as lost."""
    parts=[]
    for i in range(0,len(centers),16):
        ds=centers[i:i+16,None]-points
        parts.extend(np.flatnonzero(keep) for keep in np.linalg.norm(ds,axis=2)<=radius)
    return parts


def attribution(world,f,delete,centers,area,start,end,radius):
    given=np.flatnonzero(start&~end)
    retain=np.setdiff1d(f,delete,assume_unique=True)
    prior=cKDTree(world[f]).query(centers,workers=1)[0]<=radius
    later=cKDTree(world[retain]).query(centers,workers=1)[0]<=radius
    j_weight=float(area.sum())
    groups={k:dict(faces=0,area_mm2=0.0) for k in KINDS}
    counts=Counter()
    evidence=[]
    in_t=np.zeros(len(world),bool);in_t[delete]=True
    checked=points_in_balls(centers[given],world[f],radius)
    n_disagree=int(np.count_nonzero(prior!=start)+np.count_nonzero(later!=end))
    for i,neighbors in zip(given,checked,strict=True):
        ids=f[neighbors]
        m=len(ids)
        kind="unresolved"
        if prior[i] and not later[i] and m and in_t[ids].all():
            kind="sole" if m==1 else "multiple"
            counts[m]+=1
        groups[kind]["faces"]+=1
        groups[kind]["area_mm2"]+=float(area[i])
        evidence.append(dict(J_face_index=int(i),kind=kind,support_ids=ids.tolist()))
    lost=float(area[given].sum())
    need(np.isclose(sum(v["area_mm2"] for v in groups.values()),lost,rtol=1e-12,atol=1e-10),"lost area conservation")
    for r in groups.values():
        r["fraction_of_lost_area"]=r["area_mm2"]/lost if lost else None
    return dict(radius_mm=radius,J_area_mm2=j_weight,lost_area_mm2=lost,lost_faces=len(given),
                loss_pp=100*lost/j_weight,groups=groups,resolved_support_count_histogram=dict(sorted(counts.items())),
                mismatched_bitmap_entries=n_disagree,face_evidence=evidence)


def aggregate(rows,group,radius):
    a=[r["radii"][str(radius)] for r in rows if r["group"]==group]
    losses=sum(r["lost_area_mm2"] for r in a)
    total=sum(r["J_area_mm2"] for r in a)
    cats={}
    for k in KINDS:
        cats[k]=dict(faces=sum(r["groups"][k]["faces"] for r in a),
                     area_mm2=sum(r["groups"][k]["area_mm2"] for r in a))
        cats[k]["share"]=cats[k]["area_mm2"]/losses if losses else None
    sourced={}
    for r in rows:
        if r["group"]==group:
            sourced.setdefault(r["source_id"],[]).append(r["radii"][str(radius)])
    by_source={}
    for src,recs in sourced.items():
        areas={k:sum(r["groups"][k]["area_mm2"] for r in recs) for k in KINDS}
        ls=sum(areas.values())
        by_source[src]=dict(lost_area_mm2=ls,shares={k:v/ls for k,v in areas.items()} if ls else None)
    return dict(cases=len(a),positive_loss_cases=sum(r["lost_faces"]>0 for r in a),
                total_J_area_mm2=total,lost_area_mm2=losses,pooled_loss_pp=100*losses/total,groups=cats,
                by_source=by_source,bitmap_disagreements=sum(r["mismatched_bitmap_entries"] for r in a))


def run(p,scope_hash):
    started=time.monotonic()
    records,q,c,v=setup(p)
    sr,scope=bound(p/SCOPE,scope_hash)
    need(scope["entry"]==record(Path(__file__).resolve()) and scope["cases"]==select(c["rows"]) and
         tuple(scope[k] for k in ("request","completion","formal_audit","closeout"))==records,"fixed analysis scope")
    labels={r["case_id"]:r for r in q["rows"]}
    frozen={r["case_id"]:r for r in v["rows"]}
    evaluated={r["case_id"]:r for r in c["rows"]}
    members=scope["cases"]
    pilot=module(q["modules"]["pilot"],"bounded_J23_pilot")
    reader=pilot.raw_reader(q["modules"]["reader"])
    metrics=pilot.load_source(q["modules"]["metrics"],"bounded_J23_reference")
    allowed={}
    for i in members:
        cid=i["case_id"]
        bound_paths=[labels[cid][x] for x in ("defective","implant")]
        bound_paths+=[frozen[cid]["files"][x] for x in ("visible","scores")]+[evaluated[cid]["artifact"]]
        allowed[cid]={Path(x["path"]):x for x in bound_paths}
    need(not (p/REPORT).exists(),"fresh bounded outcome")
    save(p/"HO55_J23_attribution_attempt_v1.json",dict(scope=sr,time_bjt=now(),single_attempt=True))
    reads=set()
    active=set()
    def guard(event,args):
        if event=="open" and not isinstance(args[0],int):
            path=Path(os.fsdecode(args[0])).resolve()
            if path.suffix.lower() in (".nrrd",".nhdr",".npz",".npy",".pth",".pt"):
                if path not in active or args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
                    raise PermissionError("outside exact attribution read scope")
                if path.suffix.lower() in (".nrrd",".nhdr"):reads.add(path)
    proc=psutil.Process()
    sys.addaudithook(guard)
    out=[]
    peak=0
    for m in members:
        need(time.monotonic()-started<scope["wall_seconds"],"attribution time cap")
        cid=m["case_id"]
        active.clear(); active.update(allowed[cid])
        for r in allowed[cid].values():
            need(record(r["path"])==r,"approved case evidence")
        lab=labels[cid]
        row=frozen[cid]
        old=evaluated[cid]
        ref=reference(lab,reader,metrics)
        with (np.load(row["files"]["visible"]["path"],allow_pickle=False) as vv,
              np.load(row["files"]["scores"]["path"],allow_pickle=False) as ss,
              np.load(old["artifact"]["path"],allow_pickle=False) as ev):
            f=vv["F"]
            k=int(ss["GD_k"])
            need(k==m["k"]==row["k"] and np.array_equal(f,ss["F"]),"frozen GD k and F")
            world=vv["world"]
            t=ss["GD_T"][:k]
            need(len(set(t))==k and np.isin(t,f).all(),"frozen GD deletion set")
            n=int(ev["deletion_A1_count"])
            j=ref["a_is_j"]
            need(n==len(j) and int(j.sum())==old["E_J_faces"][1],"A1 index count")
            np.testing.assert_array_equal(np.unpackbits(ev["deletion_is_J"],count=n).astype(bool),j)
            np.testing.assert_array_equal(ev["deletion_area"],ref["a_weights"])
            start,end=[np.unpackbits(ev["deletion_"+name],axis=1,count=n).astype(bool)[:,j]
                       for name in ("F","retained")]
            data={}
            for k_idx,radius in ((2,2),(3,3)):
                a=attribution(world,f,t,ref["a_centers"][j],ref["a_weights"][j],start[k_idx],end[k_idx],radius)
                need(np.isclose(a["loss_pp"],old["deletion"]["loss_pp"][4+k_idx],rtol=1e-12,atol=1e-10),
                     "frozen J loss reproduced")
                need(a["lost_faces"]==old["deletion"]["lost_faces"][4+k_idx],"frozen J lost face count")
                data[str(radius)]=a
        out.append(dict(**m,radii=data))
        peak=max(peak,proc.memory_info().rss)
        need(peak<=scope["max_sampled_RSS_bytes"],"attribution RSS cap")
    active.clear()
    need(len(reads)==scope["max_raw_volumes"] and len(out)==scope["max_cases"] and
         time.monotonic()-started<=scope["wall_seconds"],"exact final diagnostic count and time")
    summary={g:{str(r):aggregate(out,g,r) for r in (2,3)} for g in ("exceedance","control")}
    report=dict(status="HO55_J23_ATTRIBUTION_COMPLETE",time_bjt=now(),scope=sr,rows=out,summary=summary,
                case_count=len(out),unique_raw_volumes=len(reads),new_forward=0,training=0,
                reassigned_points=0,replacement_score_calls=0,elapsed_s=time.monotonic()-started,
                sampled_RSS_bytes=peak,closeout_unchanged=CLOSEOUT)
    print(json.dumps(dict(receipt=save(p/REPORT,report),summary=summary),ensure_ascii=False))


if __name__=="__main__":
    base=Path(sys.argv[1]).resolve(strict=True)
    if sys.argv[2]=="freeze":
        freeze(base)
    elif sys.argv[2]=="run":
        run(base,sys.argv[3])
    else:
        raise ValueError("unknown command")
