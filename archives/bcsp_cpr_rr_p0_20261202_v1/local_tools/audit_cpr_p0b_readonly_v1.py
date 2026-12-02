"""Independent audit of the completed CPR P0b evidence, with no pilot imports."""
from pathlib import Path
import hashlib
import io
import json
import math
import tarfile
import time

import numpy as np
from scipy.spatial import cKDTree

BASE = Path(__file__).resolve().parents[1] / "outputs/bcsp_cpr_p0_20261202_v2"
REQUEST = BASE / "p0b_pending_request_v2/CPR_P0b_fixed_two_cases_execution_request_v2.json"
RID = "a7677866bfa1c5f8507044312bfa0649752208a64d2b3065417e82c1bcd71f19"
N = 8192
TAUS = (2., 3.)
LAYERS = {"O1": (1, "N"), "O2": (2, "O1"), "C1": (1, "O1"), "O3": (3, "O2"), "C2": (2, "O2")}
ARMS = ("N", "S", "F", *LAYERS, "Rand1", "Rand2", "Rand3")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def record(p):
    raw = p.read_bytes()
    return dict(path=str(p), bytes=len(raw), sha256=sha(raw))


def exact(binding):
    p = Path(binding["path"])
    raw = p.read_bytes()
    require(p.resolve() == p and (len(raw), sha(raw)) == (binding["bytes"], binding["sha256"]), p)
    return raw


def same(actual, expected, label):
    if isinstance(expected, dict):
        require(set(actual) == set(expected), label)
        for k in expected:
            same(actual[k], expected[k], f"{label}/{k}")
    elif isinstance(expected, list):
        require(len(actual) == len(expected), label)
        for i, (a, b) in enumerate(zip(actual, expected)):
            same(a, b, f"{label}/{i}")
    elif isinstance(expected, float):
        require(math.isclose(actual, expected, abs_tol=1e-10, rel_tol=1e-11), label)
    else:
        require(actual == expected, label)


def nearest(points, target_tree):
    return target_tree.query(points, workers=1)[0]


def stat(dist, weights):
    order = np.argsort(dist, kind="stable")
    mass = weights[order].cumsum()
    return dict(status="OK", mean_mm=float(np.average(dist, weights=weights)),
                p95_mm=float(dist[order[np.searchsorted(mass, .95*mass[-1])]]),
                max_mm=float(dist.max()),
                coverage={str(x): float(weights[dist <= x].sum()/weights.sum()) for x in (.5, 1., 2.)})


def endpoint(points, ref, rear, gt, gt_tree, dense):
    tree = cKDTree(points)
    dist = nearest(ref["a_centers"], tree)
    j, w = ref["a_is_j"], ref["a_weights"]
    geom = {name: stat(dist[mask], w[mask]) for name, mask in (("E", ~j), ("J", j))}
    reverse = stat(rear, np.ones(len(points)))
    fields = dict(reverse_A2_P95_mm=reverse["p95_mm"], far20=float((rear>20).mean()),
                  centroid_offset_mm=float(np.linalg.norm(points.mean(0)-gt.mean(0))))
    r, g = points-points.mean(0), gt-gt.mean(0)
    fields["radius_gyration_ratio"] = float(np.sqrt((r*r).sum(1).mean()/(g*g).sum(1).mean()))
    for name, mask in (("E", ~j), ("J", j)):
        fields[f"{name}_P95_mm"] = geom[name]["p95_mm"]
        for tau in (.5, 1., 2., 3.):
            fields[f"{name}_Cover_at_{tau:g}"] = float(w[mask & (dist<=tau)].sum()/w[mask].sum())
    if dense:
        fields["CD_L1_mm"] = float((nearest(points,gt_tree).mean()+nearest(gt,tree).mean())/2)
    return fields, dict(forward_A1=geom, reverse_A2=reverse,
                        bbox_mm=[points.min(0).tolist(),points.max(0).tolist()]), dist


def get_donors(binding, case):
    with tarfile.open(fileobj=io.BytesIO(exact(binding["assets"]["archive"])), mode="r:gz") as tar:
        clouds = []
        for arm in "NS":
            r = case["members"][arm]
            m = tar.getmember(r["name"])
            require(m.isfile() and m.size==r["bytes"], "member")
            raw = tar.extractfile(m).read()
            require(sha(raw)==r["sha256"], "donor hash")
            with np.load(io.BytesIO(raw), allow_pickle=False) as z:
                arrays = {k:z[k] for k in z.files}
            require({k:sha(a.tobytes()) for k,a in arrays.items()}==r["arrays_sha256"], "donor array hash")
            clouds.append(arrays)
    return clouds


def check_graph(points, centers, z):
    offsets, indices, low = (z[k] for k in ("csr_offsets","csr_faces","csr_inside2"))
    require(offsets.dtype==np.int64 and indices.dtype==np.int32 and low.dtype==np.bool_
            and len(offsets)==2*N+1 and offsets[0]==0 and offsets[-1]==len(indices)==len(low), "CSR schema")
    target = cKDTree(centers)
    for start in range(0,2*N,128):
        block = points[start:start+128]
        coo = cKDTree(block).sparse_distance_matrix(target,3.0+1e-9,output_type="coo_matrix")
        sort = np.lexsort((coo.col,coo.row))
        i, j = coo.row[sort],coo.col[sort]
        delta = points[start+i]-centers[j]
        d = np.sqrt((delta*delta).sum(axis=1))
        keep=d<=3.
        counts=np.bincount(i[keep],minlength=len(block))
        sl=slice(offsets[start],offsets[start+len(block)])
        require(np.array_equal(counts,np.diff(offsets[start:start+len(block)+1]))
                and np.array_equal(j[keep],indices[sl]) and np.array_equal(d[keep]<=2.,low[sl]),
                f"independent CSR edges at {start}")
    return offsets, indices, low


def edge_rows(csr, i):
    starts, ids, tags = csr
    sl=slice(starts[i],starts[i+1])
    return ids[sl][tags[sl]],ids[sl]


def masks_from(csr, selected, shape):
    counts = np.zeros(shape,np.int32)
    for i in selected:
        for t, ids in enumerate(edge_rows(csr, i)):
            counts[t,ids]+=1
    return counts


def replay(name, trace, start, end, csr, native, expected, weights, reverse):
    selected = set(start.tolist())
    counts = masks_from(csr,start,native.shape)
    layer = LAYERS[name][0]
    quota = np.bincount(start%N//32,minlength=256)
    far_cap = min(N,int((reverse[:N]>20).sum())+20)
    rcap = np.partition(reverse[:N],7782)[7782]+.5
    near, far = reverse<=rcap, reverse>20
    near_count,far_count = int(near[start].sum()),int(far[start].sum())
    require(not (native & (counts==0)).any() and near_count>=7783 and far_count<=far_cap,"start contract")
    previous=0
    rounds = trace["rounds"]
    cap=trace["proposals"]
    accepted=trace["accepted"]
    require(1<=len(rounds)<=4 and 0<=cap<=32768 and sum(r["evaluated"] for r in rounds)==cap
            and sum(r["accepted"] for r in rounds)==len(accepted)
            and sum(trace["rejection"].values())+len(accepted)<=cap,"trace ledger")
    bounds=np.cumsum([r["evaluated"] for r in rounds])
    for step in accepted:
        a,b=step["remove"],step["add"]
        sw=step["sweep"]
        require(a in selected and 0<=b<2*N and b not in selected and previous<step["evaluated"]<=cap
                and 1<=sw<=len(rounds) and (0 if sw==1 else bounds[sw-2])<step["evaluated"]<=bounds[sw-1],
                "trace ID/sweep")
        pa,pb=a%N//32,b%N//32
        require((layer!=1 or a%N==b%N) and (layer!=2 or pa==pb),"swap slot")
        quota[pa]-=1;quota[pb]+=1
        require((quota>=8).all() and (quota<=64).all() if layer==3 else (quota==32).all(),"parent quota")
        near_count+=int(near[b])-int(near[a]);far_count+=int(far[b])-int(far[a])
        require(near_count>=7783 and far_count<=far_cap,"reverse step risk")
        delta=[]
        for level,(remove,add) in enumerate(zip(edge_rows(csr,a),edge_rows(csr,b))):
            ids=np.unique(np.r_[remove,add])
            before=counts[level,ids]>0
            counts[level,remove]-=1
            counts[level,add]+=1
            require((counts[level,ids]>=native[level,ids]).all(),"native coverage step")
            after=counts[level,ids]>0
            delta.extend([float(w[ids[after & ~before]].sum()-w[ids[before & ~after]].sum()) for w in weights])
        same(delta,step["delta"],"independent swap gain")
        require(tuple(0 if abs(d)<=1e-10 else d for d in delta)>(0,0,0,0),"swap lexicographic gain")
        selected.remove(a);selected.add(b)
        previous=step["evaluated"]
    reason="proposal_cap" if cap==32768 else ("no_accept" if not rounds[-1]["accepted"] else "sweep_cap")
    require(trace["stop"]==reason and (reason!="sweep_cap" or len(rounds)==4),"termination")
    require(sorted(selected)==end.tolist() and np.array_equal(expected,counts>0),"trace endpoint mask")
    return len(accepted)


def audit_case(fold,binding,case_id,out,ledger):
    begin=time.perf_counter()
    case=next(c for c in binding["cases"] if c["case"]["case_id"]==case_id)
    result_raw=(out/"case_result.json").read_bytes()
    z_raw=(out/"arrays.npz").read_bytes()
    result=json.loads(result_raw)
    require(sha(result_raw)==ledger["result_sha256"] and sha(z_raw)==result["array_sha256"],"result anchors")
    require(result["case_id"]==case_id and result["fold"]==fold and set(result["results"])==set(ARMS),"case/arm identity")
    require(result["full_cpu_scores"]==11 and result["model_loads"]==result["forward_calls"]==result["optimizer_steps"]==0,"execution counts")
    both=get_donors(binding,case)
    k=case["case"]
    with np.load(io.BytesIO(exact(k["reference"])),allow_pickle=False) as f:ref={s:f[s] for s in f.files}
    with np.load(io.BytesIO(exact(k["point_file"])),allow_pickle=False) as f:gt=f["implant"]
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
    reverse=nearest(points,a2_tree)
    qc_r=nearest(q,a2_tree)
    coarse,cg,_=endpoint(q,ref,qc_r,gt,gt_tree,False)
    del a2_tree,a2
    hist={}
    for line in exact(binding["score_outputs"]["model_scores.jsonl"]).splitlines():
        row=json.loads(line)
        if row["case_id"]==case_id and row["arm"] in ("N","S"):
            hist[row["arm"]]=row
    require(set(hist)==set("NS"),"historical arms")
    with np.load(io.BytesIO(z_raw),allow_pickle=False) as arc:
        z={k:arc[k] for k in arc.files}
    require(np.array_equal(reverse,z["reverse"]),"raw reverse distances")
    csr=check_graph(points,ref["a_centers"],z)
    require(len(csr[1])==result["edges"],"CSR nnz")
    native=np.stack([nearest(ref["a_centers"],cKDTree(points[:N]))<=tau for tau in TAUS])
    umask=np.stack([nearest(ref["a_centers"],cKDTree(points))<=tau for tau in TAUS])
    require(np.array_equal(native,z["native"]) and np.array_equal(umask,z["union"]),"independent masks")
    same([(weights[:,m].sum(axis=1)).tolist() for m in umask],result["union_coverage_pp"],"union coverage")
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
    require(sorted(fps_ids)==ids["F"].tolist(),"FPS selection replay")
    for layer in (1,2,3):
        a,b=ids[f"O{layer}"],ids[f"Rand{layer}"]
        seed=hashlib.sha256(f"2026120201|{fold}|{case_id}|{layer}".encode("utf-8")).digest()
        rng=np.random.Generator(np.random.PCG64(int.from_bytes(seed[:16],"big")))
        if layer==1:
            require(len(np.unique(b%N))==N and (a>=N).sum()==(b>=N).sum(),"random O1 matching")
            want=np.arange(N,dtype=np.int64)
            want[rng.choice(N,int((a>=N).sum()),replace=False)]+=N
        else:
            bucket=lambda ids: np.bincount(ids//32,minlength=512)
            require(np.array_equal(bucket(a),bucket(b)),"random parent/donor quotas")
            want=np.concatenate([32*i+rng.choice(32,int(n),replace=False)
                                 for i,n in enumerate(bucket(a))])
        require(np.array_equal(np.sort(want),b),"random seed replay")
    replayed={}
    for name in ARMS:
        ix=ids[name]
        # Rand1 is produced by default np.arange, which is int32 in the frozen Windows runtime.
        allow_dtype=(np.dtype("int32"),np.dtype("int64")) if name=="Rand1" else (np.dtype("int64"),)
        require(ix.dtype in allow_dtype and ix.shape==(N,) and np.all((0<=ix)&(ix<2*N)) and (np.diff(ix)>0).all(),"selection IDs")
        dense,dg,dist=endpoint(points[ix],ref,reverse[ix],gt,gt_tree,True)
        require(np.array_equal(dist,z[f"distance_{name}"]),"final A1 distances")
        far=reverse[ix]>20
        far_p=qc_r[ix%N//32]>20
        geom=dict(coarse=cg,dense=dg,far_parent_child=dict(near_parent_far_child=int((far & ~far_p).sum()),
                   far_parent_far_child=int((far & far_p).sum()),far_children=int(far.sum()),children=N),
                  anchor_delta_mm_p50_p95=np.percentile(np.linalg.norm(both[0]["delta"].astype(np.float64),axis=1)*norm["scale"],[50,95]).tolist())
        severe=dense["E_P95_mm"]>20 or dense["J_Cover_at_2"]==0
        same(dict(coarse=coarse,dense=dense,geometry=geom,severe_geometry=severe),result["results"][name],"original endpoints "+name)
        if name in hist:
            for st,new in (("dense",dense),("coarse",coarse)):
                for key,val in new.items():
                    if key!="radius_gyration_ratio":
                        factor=100 if "Cover" in key or key=="far20" else 1
                        require(abs(val-hist[name][st][key])*factor<=1e-4,"historical endpoint")
            require(severe==hist[name]["severe_geometry"],"historical severe")
        mask=np.stack([dist<=tau for tau in TAUS])
        require(not (mask & ~umask).any(),"union upper bound")
        for lv,tau in enumerate(TAUS):
            old,new=native[lv],mask[lv]
            for w0,r in zip(weights,("J","E")):
                g,l,h,m=[float(w0[v].sum()) for v in (~old&new,old&~new,old&new,~old&~new)]
                same(dict(Gain=g,Loss=l,Retained=h,Miss=m,Net=g-l),result["transfers"][name][str(tau)][r],"transfer")
        if name in LAYERS:
            require(not (native & ~mask).any(),"final native mask loss")
            replayed[name]=replay(name,result["traces"][name],ids[LAYERS[name][1]],ix,csr,native,mask,weights,reverse)
    times=result["times"]
    require(all(v>=0 for v in times.values()) and sum(times.values())<=result["seconds"]<=ledger["seconds"]<=180,"timings")
    require(0<ledger["sampled_peak_rss"]<=8*2**30,"recorded sampled RSS")
    return dict(case_id=case_id,scores=11,accepted_swaps=replayed,edges=result["edges"],
                arrays_bytes=len(z_raw),times=times,seconds=ledger["seconds"],
                sampled_peak_rss=ledger["sampled_peak_rss"],audit_seconds=time.perf_counter()-begin)


def budget(cases):
    stages={"O1_or_F": ("O2","C1","O3","C2"),"O2_with_C1": ("O3","C2"),"O3_with_C2": ()}
    forecast={}
    for route, omit in stages.items():
        conservative=max(c["seconds"]-sum(c["times"][k] for k in omit) for c in cases.values())
        # Startup, all measured scoring and storage are retained in the estimate.
        # These are case projections. Audit capacity and work remain separate.
        work = 104 * 1.3 * conservative + 60
        audit_reserve = max(work/4,104 * 1.3 * max(c["audit_seconds"] for c in cases.values()))
        total=max(c["seconds"] for c in cases.values())+work+audit_reserve
        forecast[route]=dict(case_seconds=conservative,remaining_work_seconds=work,
                             audit_reserve_seconds=audit_reserve,total_seconds=total,fits_5400=total<=5400)
    return forecast


def main():
    require(sha(REQUEST.read_bytes())==RID,"exact request")
    require(REQUEST.with_suffix(".json.sha256").read_text().split()==[RID,REQUEST.name],"request sidecar")
    q=json.loads(REQUEST.read_bytes())
    for k in ("entry","core","plan","cpu_validation","p0a"):
        exact(q[k])
    for bind in q["supersedes_failed_attempt"].values():
        exact(bind)
    out=Path(q["output"])
    auth=REQUEST.parent/"CPR_P0b_user_authorization_v2.json"
    raw=auth.read_bytes()
    require(json.loads(raw)==dict(request_sha256=RID,explicit_user_authorization=True,scope="CPR_P0B_FIXED_TWO_CASES_ONCE"),"authorization")
    claim=json.loads((out/"claim.json").read_bytes())
    require(claim==dict(request_sha256=RID,authorization_sha256=sha(raw)),"claim")
    require({p.name for p in out.iterdir()}=={"claim.json","completion.json","C","D","C_worker.log","D_worker.log"},"output set")
    for f in "CD":
        require({p.name for p in (out/f).iterdir()}=={"arrays.npz","case_result.json"} and (out/f"{f}_worker.log").stat().st_size==0,"case output set")
    files=[p for p in sorted(out.rglob("*")) if p.is_file()]
    frozen=[record(p) for p in files]
    complete=json.loads((out/"completion.json").read_bytes())
    require(complete["status"]=="PILOT_PAIR_COMPLETE_AWAITING_FORMAL_AUDIT" and set(complete["cases"])=={"C","D"},"completion")
    binding=json.loads(exact(q["p0a"]))
    cases={}
    for f in "CD":
        cases[f]=audit_case(f,binding["folds"][f],q["cases"][f],out/f,complete["cases"][f])
        print(f,"independent audit passed",flush=True)
    require(frozen==[record(p) for p in files],"frozen artifacts changed")
    forecast=budget(cases)
    result=dict(status="PASS_FORMAL_CPR_P0B_READONLY_FREEZE",request_sha256=RID,auditor=record(Path(__file__).resolve()),
                files=frozen,cases=cases,scoring_rows=22,forecast=forecast,real_model_calls=0,original_files_modified=0,
                whole_fold_authorized=False,scientific_gate_executed=False,
                caveat="Two-case timing extrapolation, full budget path needs fresh resource checks. Accepted swaps checked, not all rejected proposals replayed.")
    dst=BASE/"p0b_formal_freeze_audit_v1"
    dst.mkdir()
    with (dst/"CPR_P0b_formal_readonly_freeze_receipt_v1.json").open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps(result["forecast"]),flush=True)


if __name__=="__main__":
    main()

