"""Single authorized HO55 label evaluation. No model loading or policy search."""
import argparse
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sys
import time

import numpy as np
import psutil
from scipy.spatial import cKDTree
from scipy.stats import rankdata


ARMS=("G","GD","GH","Full","Hperm")
BASELINES=tuple(f"B{i}" for i in range(6))
CONTROLS=(*BASELINES,*ARMS,"Risk-only","No-support-screen")
THRESHOLDS=np.array([.5,1,2,3])


def need(test, message):
    if not test:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def record(p):
    p=Path(p)
    need(p.resolve(strict=True)==p and p.is_file(),"bound path: "+p.name)
    raw=p.read_bytes()
    return dict(path=str(p),bytes=len(raw),sha256=sha(raw))


def exact(r):
    p=Path(r["path"])
    need(record(p)==r,"bound bytes: "+p.name)
    return p


def load(r,name):
    spec=importlib.util.spec_from_file_location(name,exact(r))
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def json_record(r):
    return json.loads(exact(r).read_bytes())


def emit(p,data):
    with p.open("x",encoding="utf8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")


def case_count(t,l,k,f,labels,padded=True):
    if padded:
        need(t.shape==l.shape==(409,) and np.all(t[k:]==-1) and np.all(l[k:]==-1),"frozen selection padding")
    t,l=t[:k],l[:k]
    need(0<=k<=409 and len(t)==len(l)==len(set(t))==len(set(l))==k and
         np.all((t>=0)&(t<16384)) and np.all((l>=0)&(l<16384)) and
         np.isin(t,f).all() and not np.isin(l,f).any(),"fixed swap membership/cardinality")
    a,b,r,y,far=(labels[key] for key in ("a","b","r","y","far20"))
    counts=[k,int(y[t].sum()),int(b[t].sum()),int(r[l].sum()),int(far[l].sum()),
            float(a[t].sum()),float(a[l].sum())]
    donors=[]
    for donor in (0,1):
        dt=t[t//8192==donor]
        dl=l[l//8192==donor]
        donors.append([len(dt),len(dl),int(y[dt].sum()),int(b[dt].sum()),int(r[dl].sum()),
                       int(far[dl].sum()),float(a[dt].sum()),float(a[dl].sum())])
    return counts,donors


def case_tables(score,labels):
    f=score["F"]
    k=int(score["GD_k"])
    def measure(t,l,n,padded=True):
        return case_count(t,l,n,f,labels,padded)
    c,d=measure(score["GD_T"],score["GD_L"],k)
    matched={"GD_policy":c}
    donors={"GD_policy":d}
    for i,name in enumerate(CONTROLS):
        matched[name],donors[name]=measure(score["controls_T"][i],score["controls_L"][i],k)
    policies={}
    for i,name in enumerate(("G","GD","GH","Full")):
        policies[name],_=measure(score["CA_arm_T"][i],score["CA_arm_L"][i],int(score["CA_arm_k"][i]))
    need(policies["GD"]==matched["GD_policy"],"GD policy count identity")
    inside=f
    outside=np.setdiff1d(np.arange(16384),f,assume_unique=True)
    fixed={}
    fixed_donors={}
    for i,name in enumerate(BASELINES):
        b=score["B0_B5"][:,i]
        t=inside[np.lexsort((inside,-b[inside]))[:409]]
        l=outside[np.lexsort((outside,b[outside]))[:409]]
        measured={str(n):measure(t,l,n,False) for n in (81,245,409)}
        fixed[name]={n:v[0] for n,v in measured.items()}
        fixed_donors[name]={n:v[1] for n,v in measured.items()}
    for i,name in enumerate(ARMS):
        t,l=score["fixed409_T"][i],score["fixed409_L"][i]
        measured={str(n):measure(t,l,n,False) for n in (81,245,409)}
        fixed[name]={n:v[0] for n,v in measured.items()}
        fixed_donors[name]={n:v[1] for n,v in measured.items()}
    a,r=score["a_hat"][1],score["p_r"][1]
    t=inside[np.lexsort((inside,-a[inside],-r[inside]))[:409]]
    measured={str(n):measure(t,score["fixed409_L"][1],n,False) for n in (81,245,409)}
    fixed["Risk-only"]={n:v[0] for n,v in measured.items()}
    fixed_donors["Risk-only"]={n:v[1] for n,v in measured.items()}
    return matched,donors,policies,fixed,fixed_donors


def deletion_geometry(world,f,t,ref,zero_support):
    a1,area,is_j=(ref[k] for k in ("A1","A1_area","A1_is_J"))
    keep=np.setdiff1d(f,t,assume_unique=True)
    def bitmap(points):
        tree=cKDTree(points)
        distance=tree.query(a1,workers=1)[0]
        return distance[None]<=THRESHOLDS[:,None]
    start,end,native=(bitmap(x) for x in (world[f],world[keep],world[:8192]))
    for points,primary in ((world[f],start),(world[keep],end)):
        tree=cKDTree(points[::-1],balanced_tree=False)
        independent=np.stack([tree.query_ball_point(a1,float(r),workers=1,return_length=True)>0
                              for r in THRESHOLDS])
        np.testing.assert_array_equal(independent,primary,err_msg="closed-ball bitmap independence")
    need(not (end&~start).any(),"deletion monotonicity")
    lost=start&~end
    need(not zero_support or not lost.any(),"zero support deletions caused area losses")
    masks=(~is_j,is_j)
    def stats(m):
        return [float(100*area[v&z].sum()/area[z].sum()) for z in masks for v in m]
    result=dict(verified=True,loss_pp=stats(lost),N_F_shared_loss_pp=stats(lost&native),
                N_covered_already_missing_in_F_pp=stats(native&~start),
                lost_faces=[int((v&z).sum()) for z in masks for v in lost],
                E_area_mm2=float(area[~is_j].sum()),J_area_mm2=float(area[is_j].sum()))
    return result,dict(A1_count=np.array(len(a1)),F=np.packbits(start,axis=1),
                       retained=np.packbits(end,axis=1),N=np.packbits(native,axis=1),
                       is_J=np.packbits(is_j),area=area)


def descriptive(scores,labels,projected):
    a=labels["a"]; b=labels["b"]
    t=scores["GD_T"][:int(scores["GD_k"])]
    bands=np.searchsorted([3.,5.,10.,20.],a,side="left")
    near=[dict(candidates=int((bands==i).sum()),support=int(((bands==i)&b).sum()),
               deletions=int((bands[t]==i).sum()),support_deletions=int(((bands[t]==i)&b[t]).sum()))
          for i in range(5)]
    with np.load(exact(projected),allow_pickle=False) as z:
        parent=z["parent_id"]
    need(parent.shape==(8192,) and parent.dtype.kind in "iu" and np.unique(parent).size==256,"real parent IDs")
    pid=np.concatenate((parent,parent))
    g=np.argsort(pid,kind="stable").reshape(256,64)
    f=scores["F"]
    fmask=np.zeros(16384,bool); fmask[f]=True
    def rho(x,y):
        x=rankdata(x); y=rankdata(y)
        dx=x-x.mean(); dy=y-y.mean()
        scale=np.linalg.norm(dx)*np.linalg.norm(dy)
        return float(dx@dy/scale) if scale else None
    details={}
    for i,arm in enumerate(ARMS):
        pred=scores["a_hat"][i]
        within=[rho(pred[mem],a[mem]) for ids in g if len(mem:=ids[fmask[ids]])>=2]
        within=[v for v in within if v is not None]
        groups=[mem for ids in g if len(mem:=ids[fmask[ids]])]
        details[arm]=dict(within_parent_mean_rho=float(np.mean(within)) if within else None,
                          within_parent_effective=len(within),
                          across_parent_means_rho=rho([pred[ids].mean() for ids in groups],
                                                      [a[ids].mean() for ids in groups]))
    return dict(distance_strata=near,parent_rank=details)


def main(q,rh,ah):
    started=time.monotonic()
    need(q["schema"]=="bcsp-cpr-p1-ho55-d3-evaluation-v1","evaluation schema")
    a=json_record(q["visible_audit"])
    v=json_record(q["visible_request"])
    need(a["status"]=="HO55_VISIBLE_FORMAL_POST_EXECUTION_FREEZE_AUDIT_PASS" and
         a["HO_labels_access"]==0 and a["request_sha256"]==q["visible_request"]["sha256"] and
         a["policy"]==v["selected_policy"]==dict(config=51,arm="GD",tau_r=.70,tau_b=.20,tau_i=.05) and
         tuple(a["control_order"])==CONTROLS,"visible freeze admission")
    need([r["case_id"] for r in q["rows"]]==a["case_order"]==[r["case_id"] for r in a["rows"]] and
         len(set(a["case_order"]))==len(q["rows"])==55 and a["source_count"]==11,"exact frozen HO cohort")
    need(q["RT_main_baseline"]=="B2","frozen B2 baseline")
    need(len({r[key]["path"] for r in q["rows"] for key in ("defective","implant")})==110,"exact label paths")
    for r,s in zip(q["rows"],a["rows"],strict=True):
        need(r["source_id"]==s["source_id"],"frozen source")
        for k in ("visible","scores","projected"):
            exact(s["files"][k])
        for key in ("defective","implant"):
            bound=Path(r[key]["path"])
            need(bound.resolve(strict=True)==bound and bound.is_file() and bound.stat().st_size==r[key]["bytes"],
                 "label path and size")
    out=Path(q["output"])
    cap=q["limits"]
    need(out.parent.resolve(strict=True)==out.parent and not os.path.lexists(out) and
         shutil.disk_usage(out.parent).free>=16*2**30,"fresh result and resource readiness")
    mods=q["modules"]
    pilot=load(mods["pilot"],"ho_label_geometry")
    kernel=load(mods["kernel"],"ho_label_kernel")
    timing=load(mods["timing"],"ho_timing")
    core=load(mods["counts"],"frozen_source_summaries")
    stats=load(mods["stats"],"ho_statistics")
    reader=pilot.raw_reader(mods["reader"])
    metric=pilot.load_source(mods["metrics"],"ho_reference_metric")
    allow={Path(r[k]["path"]) for r in q["rows"] for k in ("defective","implant")}
    allow|={Path(r["files"][k]["path"]) for r in a["rows"] for k in ("visible","scores","projected")}
    out.mkdir()
    emit(out/"attempt.json",dict(request_sha256=rh,authorization_sha256=ah,visible_audit=q["visible_audit"],
                                CA_labels=0,HO55_authorized=True))
    products={out/(r["case_id"]+".npz") for r in q["rows"]}
    def guard(event,args):
        if event=="open" and not isinstance(args[0],int):
            p=Path(os.fsdecode(args[0])).resolve()
            if p.suffix.lower() in (".nrrd",".nhdr",".npz",".npy",".pth",".pt") and p not in products:
                if p not in allow or args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
                    raise PermissionError("outside frozen HO evaluation paths")
    sys.addaudithook(guard)
    ledger=[]
    readouts={}
    in_source=[]
    peak=0
    output_bytes=0
    process=psutil.Process()
    def limits():
        nonlocal peak
        peak=max(peak,process.memory_info().rss)
        need(peak<=cap["rss_bytes"] and time.monotonic()-started<cap["wall_seconds"] and
             output_bytes<=cap["output_bytes"] and shutil.disk_usage(out).free>=8*2**30,"HO resource bounds")
    try:
        for row,s in zip(q["rows"],a["rows"],strict=True):
            limits()
            tick=time.monotonic()
            cid=row["case_id"]
            ref,times=pilot.geometry(row,reader,metric)
            frame=np.column_stack((ref["affine"],ref["origin"]))
            need(sha(frame.tobytes())==row["affine_sha256"],"raw D/G affine")
            with np.load(exact(s["files"]["visible"]),allow_pickle=False) as visible:
                world=visible["world"]
                f=visible["F"]
            with np.load(exact(s["files"]["scores"]),allow_pickle=False) as z:
                score={key:z[key] for key in z.files}
            np.testing.assert_array_equal(score["F"],f)
            need(int(score["GD_k"])==s["k"],"audited k")
            labels=kernel.supervision_case(world,f,ref,timing)
            matched,donors,policies,fixed,fixed_donors=case_tables(score,labels)
            deletion,bitmaps=deletion_geometry(world,f,score["GD_T"][:s["k"]],ref,matched["GD_policy"][2]==0)
            extra=descriptive(score,labels,s["files"]["projected"])
            raw=io.BytesIO()
            np.savez_compressed(raw,**labels,**{"deletion_"+k:v for k,v in bitmaps.items()})
            blob=raw.getvalue()
            target=out/(cid+".npz")
            need(output_bytes+len(blob)<=cap["output_bytes"],"label output limit")
            with target.open("xb") as handle:
                handle.write(blob)
            atom=record(target)
            need(atom["sha256"]==sha(blob),"case atom readback")
            output_bytes+=atom["bytes"]
            ledger.append(dict(case_id=cid,source_id=row["source_id"],artifact=atom,k=s["k"],
                               E_J_faces=[int((~ref["A1_is_J"]).sum()),int(ref["A1_is_J"].sum())],
                               A2_rows=len(ref["A2"]),line=float(labels["line"]),opportunities=labels["counts"].tolist(),
                               partition_by_donor_and_F=[
                                   [int(((np.arange(16384)//8192==donor)&mask&value).sum())
                                    for value in (np.ones(16384,bool),labels["r"],labels["b"],labels["y"],labels["far20"])]
                                   for donor in (0,1) for mask in (np.isin(np.arange(16384),f),~np.isin(np.arange(16384),f))],
                               matched=matched,matched_by_donor=donors,policies=policies,fixed=fixed,
                               fixed_by_donor=fixed_donors,deletion=deletion,descriptive=extra,
                               reference_timing=times,elapsed_s=time.monotonic()-tick))
            in_source.append((score,labels))
            if len(in_source)==5:
                source=row["source_id"]
                need(all(r["source_id"]==source for r in ledger[-5:]) and source not in readouts,"source grouping")
                readouts[source]=stats.readouts(in_source,(*BASELINES,*ARMS),ARMS)
                in_source.clear()
                limits()
                print(json.dumps({"cases_evaluated":len(ledger)}),flush=True)
        result=stats.evaluate(ledger,readouts,core)
        limits()
        final=dict(status="HO55_LABEL_EVALUATION_COMPLETE_AWAITING_FREEZE",request_sha256=rh,
                   authorization_sha256=ah,visible_audit=q["visible_audit"],HO_cases=55,
                   sources=list(readouts),label_atoms=55,matched_comparators=715,
                   new_forward=0,training=0,CA_label_reads=0,complete_reallocated_output_scores=0,
                   sampled_peak_rss_bytes=peak,label_bytes=output_bytes,
                   elapsed_s=time.monotonic()-started,rows=ledger,**result)
        emit(out/"completion.json",final)
        print(json.dumps(dict(status=final["status"],cases=len(ledger),elapsed_s=final["elapsed_s"],
                              receipt=record(out/"completion.json"))),flush=True)
    except BaseException as error:
        emit(out/"failure.json",dict(status="FAILED_STOP_NO_RETRY",request_sha256=rh,error=str(error),
                                    completed=ledger,elapsed_s=time.monotonic()-started))
        raise


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for key in ("request","request-sha256","authorization","authorization-sha256"):
        parser.add_argument("--"+key,required=True)
    args=parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.optimize==0,"isolated guarded execution")
    raw=Path(args.request).read_bytes()
    auth=Path(args.authorization).read_bytes()
    need(sha(raw)==args.request_sha256 and sha(auth)==args.authorization_sha256 and
         json.loads(auth)==dict(request_sha256=args.request_sha256,explicit_user_authorization=True),
         "explicit evaluation authorization")
    request=json.loads(raw)
    need(exact(request["entry"])==Path(__file__).resolve(),"evaluation entry")
    main(request,args.request_sha256,args.authorization_sha256)
