"""Authorized single-use CA50 supervision and policy screening."""
import argparse
import hashlib
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import shutil
import sys
import time

import numpy as np
import psutil


def record(p):
    p=Path(p)
    assert p.resolve(strict=True)==p and p.is_file()
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(2**20),b""):h.update(b)
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())


def exact(r):
    p=Path(r["path"])
    if record(p)!=r:
        raise ValueError("bound input changed")
    return p


def doc(r):
    return json.loads(exact(r).read_bytes())


def load(r,name):
    spec=importlib.util.spec_from_file_location(name,exact(r))
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def emit(p,data):
    with p.open("x",encoding="utf8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False);f.write("\n")


def atomic_npz(path,cap,**data):
    b=io.BytesIO()
    np.savez_compressed(b,**data)
    if b.tell()>cap or os.path.lexists(path):
        raise ValueError("new atom or output budget")
    buf=b.getvalue()
    tmp=path.with_suffix(".tmp")
    with tmp.open("xb") as f:
        f.write(buf);f.flush();os.fsync(f.fileno())
    if tmp.read_bytes()!=buf:
        raise ValueError("memory/write comparison")
    os.rename(tmp,path)
    return record(path)


def main(q,rh,authorization):
    start=time.monotonic()
    if (q["schema"]!="bcsp-cpr-p1-ca50-policy-execution-v1" or q["execution_authorized"] is not False
            or authorization!=dict(request_sha256=rh,explicit_user_authorization=True)):
        raise ValueError("CA50 supervision authorization")
    audit=doc(q["visible_audit"]); c=doc(q["visible_completion"])
    if audit["status"]!="FORMAL_READONLY_CA50_VISIBLE_FREEZE_PASS" or audit["completion"]!=q["visible_completion"]:
        raise ValueError("frozen visible phase")
    if audit["scope_boundary"]["CA_labels_access"]!=0 or not audit["all_policy_records_match"]:
        raise ValueError("visible output admission")
    ids=[r["case_id"] for r in q["rows"]]
    assert len(ids)==len(set(ids))==50 and ids==[r["case_id"] for r in c["rows"]]
    assert [r["case_id"] for r in audit["case_audit"]]==ids and len(q["sources"])==10
    grid=c["grid"];assert len(grid)==144
    files=[r["artifacts"] for r in audit["case_audit"]]
    assert all(f["scores"]==r["scores"] and f["visible"]==r["visible"]
               for f,r in zip(files,c["rows"],strict=True))
    paths={r[k]["path"] for r in q["rows"] for k in ("defective","implant")}
    paths|={r[k]["path"] for r in c["rows"] for k in ("visible","scores")}
    out=Path(q["output"])
    assert out.parent.resolve(strict=True)==out.parent and not os.path.lexists(out) and shutil.disk_usage(out.parent).free>=16*2**30
    limits=q["limits"]
    assert limits==dict(wall_seconds=900,rss_bytes=8*2**30,output_bytes=1024*2**20)
    p=psutil.Process()
    peak=0
    used=0
    def check():
        nonlocal peak
        peak=max(peak,p.memory_info().rss)
        if (peak>limits["rss_bytes"] or time.monotonic()-start>=limits["wall_seconds"]
                or shutil.disk_usage(out).free<8*2**30 or used>limits["output_bytes"]):
            raise ValueError("CA50 resource limit")
    score=load(q["scoring_core"],"ca_policy")
    pilot=load(q["pilot"],"ca_geometry")
    kernel=load(q["kernel"],"ca_labels")
    timing=load(q["timing"],"ca_distances")
    reader=pilot.raw_reader(q["reader"])
    metric=pilot.load_source(q["metrics"],"ca_reference_kernel")
    out.mkdir()
    emit(out/"attempt.json",dict(request_sha256=rh,visible_audit_sha256=q["visible_audit"]["sha256"]))
    safe_case_ids=set(ids)
    def guard(event,args):
        if event=="open" and not isinstance(args[0],int):
            path=Path(os.fsdecode(args[0])).resolve()
            flags=args[2]
            if path.suffix.lower() in (".nrrd",".nhdr",".npz",".npy",".pth",".pt"):
                if path.parent==out and path.stem.removesuffix("_supervision") in safe_case_ids and path.suffix==".npz":
                    return
                if str(path) not in paths or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
                    raise PermissionError("CA exact read-only supervision path")
    sys.addaudithook(guard)
    done=[]; all_counts=[];all_opp=[];all_sup=[];all_donors=[]
    try:
        for r,v in zip(q["rows"],c["rows"],strict=True):
            check()
            cid=r["case_id"]
            tick=time.monotonic()
            assert r["source_id"]==v["source_id"]
            ref,_=pilot.geometry(r,reader,metric)
            frame=np.column_stack((ref["affine"],ref["origin"]))
            assert hashlib.sha256(frame.tobytes()).hexdigest()==r["affine_sha256"]
            with np.load(exact(v["visible"]),allow_pickle=False) as vv,np.load(exact(v["scores"]),allow_pickle=False) as sv:
                f=vv["F"]
                assert np.array_equal(f,sv["F"]) and np.array_equal(sv["candidate_id"],np.arange(16384))
                labels=kernel.supervision_case(vv["world"],f,ref,timing)
                counts,donors,opp,support=score.case_counts(sv,labels,f)
                tol=np.array([int((np.abs(labels["a"]-float(labels["line"]))<=.01).sum()),
                              int((np.abs(labels["d1"]-3)<=.01).sum())])
                cross=np.array([[int(((labels["r"]==rr)&(labels["b"]==bb)&m).sum())
                                for rr in (0,1) for bb in (0,1)]
                               for m in (np.isin(np.arange(16384),f),~np.isin(np.arange(16384),f))])
            atom=atomic_npz(out/(cid+"_supervision.npz"),limits["output_bytes"]-used,**labels)
            used+=atom["bytes"]
            done.append(dict(case_id=cid,source_id=r["source_id"],artifact=atom,S_scores=v["scores"],
                A1_rows=len(ref["A1"]),A2_rows=len(ref["A2"]),opportunities=opp.tolist(),
                support=support.tolist(),near_threshold_0p01_mm=tol.tolist(),risk_support_by_F=cross.tolist(),
                elapsed_s=time.monotonic()-tick))
            all_counts.append(counts);all_opp.append(opp);all_sup.append(support);all_donors.append(donors)
        counts=np.stack(all_counts).reshape(10,5,144,7)
        opp=np.stack(all_opp).reshape(10,5,4)
        sup=np.stack(all_sup).reshape(10,5,3)
        donors=np.stack(all_donors).reshape(10,5,144,2,8)
        assert [r["source_id"] for r in done]==[s for s in q["sources"] for _ in range(5)]
        positive=sup.sum(1)
        checks=dict(F_r=int(((positive[:,0]>0)&(positive[:,0]<40960)).sum()),
                    F_y=int(((positive[:,1]>0)&(positive[:,1]<40960)).sum()),
                    F_out_not_r=int(((positive[:,2]>0)&(positive[:,2]<40960)).sum()),
                    opportunity=int((opp[:,:,0].sum(1)>0).sum()))
        cap=np.minimum(409,opp[:,:,:3]).sum((0,1))
        req=np.array([math.ceil(k*82*50) for k in (.9,.95,.99)])
        sufficient=min(checks.values())>=7 and bool((cap>=req).all())
        table=score.table(grid,counts,opp[:,:,0])
        selected,arm_best=score.choose(table) if sufficient else (None,{})
        canonical=np.argsort(q["sources"],kind="stable")
        rng=np.random.Generator(np.random.PCG64(2026120206))
        bidx=rng.integers(0,10,size=(2000,10))
        intervals={str(j):score.bootstrap(counts[canonical,:,j],opp[canonical,:,0],bidx)
                   for j in range(144)}
        leave_one=[]
        for i,src in enumerate(q["sources"]):
            keep=np.arange(10)!=i
            reduced=score.table(grid,counts[keep],opp[keep,:,0])
            chosen,_=score.choose(reduced)
            leave_one.append(dict(omitted=src,feasible_configs=sum(not r["failures"] for r in reduced),
                selected_config=chosen["config"] if chosen else None))
        out_counts=out/"CA50_policy_counts.npz"
        with out_counts.open("xb") as f:
            np.savez_compressed(f,counts=counts,opportunities=opp,support=sup,counts_by_donor=donors,
                                bootstrap_source_order=canonical,bootstrap_indices=bidx)
        used+=out_counts.stat().st_size
        check()
        status=("SUPPORT_INSUFFICIENT" if not sufficient else
                "CA_POLICY_SELECTED_AWAITING_FREEZE" if selected else "CALIBRATION_NO_FEASIBLE_POLICY")
        freeze=dict(status=status,request_sha256=rh,case_order=ids,sources=q["sources"],counts=record(out_counts),
            per_case=done,source_support=checks,necessary_capacity=cap.tolist(),required_capacity=req.tolist(),
            table=table,intervals=intervals,source_leave_one_out=leave_one,
            LOO_note="Descriptive P1-4 replay: keep per-case mean gate; active count gates scaled as ceilings of 70% sources / 60% cases.",
            opportunities_definition="source has positive sum of per-case capped deletion opportunities",
            feasible_count=sum(not r["failures"] for r in table),selected_policy=selected,per_arm_selected=arm_best,
            fields=list(score.FIELDS),donor_fields=["delete","insert","safe","support","risk_insert","far20","remove_mm","insert_mm"],
            elapsed_s=time.monotonic()-start,peak_sampled_rss_bytes=peak,local_bytes=used,
            CA_cases=50,HO_labels_access=0,new_training=0,new_forward=0,visible_files_mutated=0)
        emit(out/"completion.json",freeze)
        print(json.dumps(dict(status=status,feasible=freeze["feasible_count"],selected=selected,
                         source_support=checks,elapsed=freeze["elapsed_s"]),allow_nan=False))
    except BaseException as e:
        emit(out/"failure.json",dict(status="FAILED_STOP_NO_RETRY",error=str(e),completed=done,
            elapsed_s=time.monotonic()-start))
        raise


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for k in ("request","sha256","authorization","authorization-sha256"):
        ap.add_argument("--"+k,required=True)
    a=ap.parse_args()
    assert sys.flags.isolated and sys.dont_write_bytecode
    raw=Path(a.request).read_bytes(); auth=Path(a.authorization).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==a.sha256 and hashlib.sha256(auth).hexdigest()==a.authorization_sha256
    q=json.loads(raw)
    assert exact(q["entry"])==Path(__file__).resolve()
    main(q,a.sha256,json.loads(auth))
