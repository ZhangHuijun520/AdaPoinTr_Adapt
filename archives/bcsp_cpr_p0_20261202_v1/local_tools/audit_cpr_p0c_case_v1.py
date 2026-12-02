"""Independent per-case audit adapted from the frozen CPR pilot auditor."""
import hashlib
import io
import json
import time

import numpy as np
from scipy.spatial import cKDTree

N = 8192
TAUS = (2., 3.)

def audit_case(ind, fold, binding, case_id, out, ledger, *, reused=False):
    ARMS = ind.ARMS if reused else ("N","S","F","O1","Rand1")
    LAYERS = ind.LAYERS if reused else {"O1":ind.LAYERS["O1"]}
    begin=time.perf_counter()
    case=next(c for c in binding["cases"] if c["case"]["case_id"]==case_id)
    result_raw=(out/"case_result.json").read_bytes()
    z_raw=(out/"arrays.npz").read_bytes()
    result=json.loads(result_raw)
    ind.require(ind.sha(result_raw)==ledger["result_sha256"] and ind.sha(z_raw)==result["array_sha256"],"result anchors")
    ind.require(result["case_id"]==case_id and result["fold"]==fold and set(result["results"])==set(ARMS),"case/arm identity")
    ind.require(result["full_cpu_scores"]==len(ARMS) and result["model_loads"]==result["forward_calls"]==result["optimizer_steps"]==0,"execution counts")
    both=ind.get_donors(binding,case)
    k=case["case"]
    with np.load(io.BytesIO(ind.exact(k["reference"])),allow_pickle=False) as f:ref={s:f[s] for s in f.files}
    with np.load(io.BytesIO(ind.exact(k["point_file"])),allow_pickle=False) as f:gt=f["implant"]
    norm=k["normalization"]
    def world(p):
        return p.astype(np.float64)*norm["scale"]+norm["center"]
    gt=world(gt);gt_tree=cKDTree(gt)
    points=world(np.concatenate([x["prediction"] for x in both]))
    q=world(both[0]["coarse"])
    j,w=ref["a_is_j"],ref["a_weights"]
    weights=np.stack([np.where(m,w*(100/w[m].sum()),0) for m in (j,~j)])
    A,axes=ref["affine"],ref["a_axes"]
    dirs=np.asarray([[-.25,-.25],[-.25,.25],[.25,-.25],[.25,.25]])
    offsets=dirs[None,:,0,None]*A[(axes+1)%3,None,:]+dirs[None,:,1,None]*A[(axes+2)%3,None,:]
    a2=(ref["a_centers"][:,None,:]+offsets).reshape(-1,3)
    a2_tree=cKDTree(a2)
    reverse=ind.nearest(points,a2_tree)
    qc_r=ind.nearest(q,a2_tree)
    coarse,cg,_=ind.endpoint(q,ref,qc_r,gt,gt_tree,False)
    del a2_tree,a2
    hist={}
    for line in ind.exact(binding["score_outputs"]["model_scores.jsonl"]).splitlines():
        row=json.loads(line)
        if row["case_id"]==case_id and row["arm"] in ("N","S"):
            hist[row["arm"]]=row
    ind.require(set(hist)==set("NS"),"historical arms")
    with np.load(io.BytesIO(z_raw),allow_pickle=False) as arc:
        z={k:arc[k] for k in arc.files}
    ind.require(np.array_equal(reverse,z["reverse"]),"raw reverse distances")
    csr=ind.check_graph(points,ref["a_centers"],z)
    ind.require(len(csr[1])==result["edges"],"CSR nnz")
    native=np.stack([ind.nearest(ref["a_centers"],cKDTree(points[:N]))<=tau for tau in TAUS])
    umask=np.stack([ind.nearest(ref["a_centers"],cKDTree(points))<=tau for tau in TAUS])
    ind.require(np.array_equal(native,z["native"]) and np.array_equal(umask,z["union"]),"independent masks")
    ind.same([(weights[:,m].sum(axis=1)).tolist() for m in umask],result["union_coverage_pp"],"union coverage")
    ids={"N":np.arange(N,dtype=np.int64),"S":np.arange(N,2*N,dtype=np.int64)}
    ids.update({a:z[f"ids_{a}"] for a in ARMS if a not in ids})
    fps_ids=[]
    d2=np.full(2*N,np.inf)
    pick=0
    for _ in range(N):
        fps_ids.append(pick)
        disp=points-points[pick]
        np.minimum(d2,np.einsum("ij,ij->i",disp,disp),out=d2)
        d2[pick]=-np.inf
        pick=int(d2.argmax())
    ind.require(sorted(fps_ids)==ids["F"].tolist(),"FPS selection replay")
    for layer in ((1,2,3) if reused else (1,)):
        a,b=ids[f"O{layer}"],ids[f"Rand{layer}"]
        seed=hashlib.sha256(f"2026120201|{fold}|{case_id}|{layer}".encode("utf-8")).digest()
        rng=np.random.Generator(np.random.PCG64(int.from_bytes(seed[:16],"big")))
        if layer==1:
            ind.require(len(np.unique(b%N))==N and (a>=N).sum()==(b>=N).sum(),"random O1 matching")
            want=np.arange(N,dtype=np.int64)
            want[rng.choice(N,int((a>=N).sum()),replace=False)]+=N
        else:
            bucket=lambda ids: np.bincount(ids//32,minlength=512)
            ind.require(np.array_equal(bucket(a),bucket(b)),"random parent/donor quotas")
            want=np.concatenate([32*i+rng.choice(32,int(n),replace=False)
                                 for i,n in enumerate(bucket(a))])
        ind.require(np.array_equal(np.sort(want),b),"random seed replay")
    replayed={}
    for name in ARMS:
        ix=ids[name]
        # Rand1 is produced by default np.arange, which is int32 in the frozen Windows runtime.
        allow_dtype=(np.dtype("int32"),np.dtype("int64")) if name=="Rand1" else (np.dtype("int64"),)
        ind.require(ix.dtype in allow_dtype and ix.shape==(N,) and np.all((0<=ix)&(ix<2*N)) and (np.diff(ix)>0).all(),"selection IDs")
        dense,dg,dist=ind.endpoint(points[ix],ref,reverse[ix],gt,gt_tree,True)
        ind.require(np.array_equal(dist,z[f"distance_{name}"]),"final A1 distances")
        far=reverse[ix]>20
        far_p=qc_r[ix%N//32]>20
        geom=dict(coarse=cg,dense=dg,far_parent_child=dict(near_parent_far_child=int((far & ~far_p).sum()),
                   far_parent_far_child=int((far & far_p).sum()),far_children=int(far.sum()),children=N),
                  anchor_delta_mm_p50_p95=np.percentile(np.linalg.norm(both[0]["delta"].astype(np.float64),axis=1)*norm["scale"],[50,95]).tolist())
        severe=dense["E_P95_mm"]>20 or dense["J_Cover_at_2"]==0
        ind.same(dict(coarse=coarse,dense=dense,geometry=geom,severe_geometry=severe),result["results"][name],"original endpoints "+name)
        if name in hist:
            for st,new in (("dense",dense),("coarse",coarse)):
                for key,val in new.items():
                    if key!="radius_gyration_ratio":
                        factor=100 if "Cover" in key or key=="far20" else 1
                        ind.require(abs(val-hist[name][st][key])*factor<=1e-4,"historical endpoint")
            ind.require(severe==hist[name]["severe_geometry"],"historical severe")
        mask=np.stack([dist<=tau for tau in TAUS])
        ind.require(not (mask & ~umask).any(),"union upper bound")
        for lv,tau in enumerate(TAUS):
            old,new=native[lv],mask[lv]
            for w0,r in zip(weights,("J","E")):
                g,l,h,m=[float(w0[v].sum()) for v in (~old&new,old&~new,old&new,~old&~new)]
                ind.same(dict(Gain=g,Loss=l,Retained=h,Miss=m,Net=g-l),result["transfers"][name][str(tau)][r],"transfer")
        if name in LAYERS:
            ind.require(not (native & ~mask).any(),"final native mask loss")
            replayed[name]=ind.replay(name,result["traces"][name],ids[LAYERS[name][1]],ix,csr,native,mask,weights,reverse)
    times=result["times"]
    ind.require(all(v>=0 for v in times.values()) and sum(times.values()) <= result["seconds"] <= ledger["seconds"],"timings")
    if reused:
        ind.require(0<ledger["sampled_peak_rss"]<=8*2**30,"recorded sampled RSS")
    return dict(case_id=case_id,scores=len(ARMS),accepted_swaps=replayed,edges=result["edges"],
                arrays_bytes=len(z_raw),times=times,seconds=ledger["seconds"],
                sampled_peak_rss=ledger.get("sampled_peak_rss"),audit_seconds=time.perf_counter()-begin)


