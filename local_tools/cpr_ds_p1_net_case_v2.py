"""Isolated per-case P1-NET scoring. The visible phase accepts frozen P1 outputs only."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
from time import monotonic
from types import FunctionType

import numpy as np


THRESHOLDS = (.5, 1., 2., 3.)
ARMS = ("N", "S", "F", "GD-NET", "B2-NET", "No-support-NET")
CONTROL_INDEX = {"B2-NET": 2, "No-support-NET": 12}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fixed_bytes(rec):
    p = Path(rec["path"])
    require(p.is_absolute() and p.resolve(strict=True) == p and p.is_file(), "canonical input path")
    raw = p.read_bytes()
    require(len(raw) == rec["bytes"] and sha(raw) == rec["sha256"], "input bytes changed")
    return raw


def module(rec, name):
    code = fixed_bytes(rec)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader=None))
    m.__file__ = rec["path"]
    exec(compile(code, rec["path"], "exec"), m.__dict__)
    return m


def npz(rec, keys):
    with np.load(io.BytesIO(fixed_bytes(rec)), allow_pickle=False) as z:
        require(set(keys) <= set(z.files), "frozen archive fields")
        return [z[key] for key in keys]


def candidate_ids(values, n):
    require(values.ndim == 1 and values.dtype.kind in "iu" and np.all(values >= 0) and
            np.all(values < n) and len(np.unique(values)) == len(values), "candidate ID identity")
    return values.astype(np.int64, copy=False)


def swapped(f, t, l, k, n):
    require(t.shape == l.shape == (409,) and t.dtype.kind in "iu" and l.dtype.kind in "iu" and
            0 <= k <= 409 and np.all(t[k:] == -1) and np.all(l[k:] == -1), "frozen padding or k")
    t, l = candidate_ids(t[:k], n), candidate_ids(l[:k], n)
    require(np.isin(t, f).all() and not np.isin(l, f).any(), "delete/insert role")
    retained = np.setdiff1d(f, t, assume_unique=True)
    final = np.sort(np.concatenate((retained, l)))
    require(len(final) == len(f) and len(retained) == len(f) - k, "fixed output cardinality")
    return retained, final, t, l


def visible(q):
    world, f = npz(q["visible"], ("world", "F"))
    fields = ("F", "candidate_id", "GD_k", "GD_T", "GD_L", "controls_T", "controls_L")
    sf, pool, k, t, l, ct, cl = npz(q["scores"], fields)
    require(world.shape == (16384, 3) and world.dtype == np.float64 and np.isfinite(world).all(), "world pool")
    require(np.array_equal(pool, np.arange(len(world))) and len(f) == 8192 and
            np.array_equal(f, sf) and np.all(f[1:] > f[:-1]), "frozen F and pool")
    f = candidate_ids(f, len(world))
    require(k.shape == () and k.dtype.kind in "iu" and int(k) == q["k"], "fixed k")
    require(ct.shape == cl.shape == (13, 409) and q["control_order"][2] == "B2" and
            q["control_order"][12] == "No-support-screen", "frozen controls")
    artifact = dict(world=world, F=f, k=k)
    for arm, (trow, lrow) in (("GD-NET", (t,l)), *((a,(ct[i],cl[i])) for a,i in CONTROL_INDEX.items())):
        for kind, ids in zip(("retained","final","T","L"), swapped(f,trow,lrow,int(k),len(world)), strict=True):
            artifact[f"{arm}_{kind}"] = ids
    return artifact


def partition(start, retained, final, weights):
    require(start.shape == retained.shape == final.shape == weights.shape and
            not np.any(retained & ~start) and not np.any(retained & ~final), "coverage monotonicity")
    base = float(weights.sum())
    require(base > 0 and np.isfinite(weights).all() and np.all(weights > 0), "physical areas")
    deleted = start & ~retained
    restored = deleted & final
    lost = start & ~final
    gained = final & ~start
    require(np.array_equal(deleted & ~restored, lost), "area partition")
    a, b, c, d = (float(weights[m].sum()) for m in (deleted, restored, lost, gained))
    net = float(weights[final].sum() - weights[start].sum())
    require(abs(net - (d - c))*100/base <= 1e-8, "net area identity")
    return dict(deleted_pp=100*a/base, restored_pp=100*b/base, loss_pp=100*c/base,
                gain_pp=100*d/base, net_pp=100*net/base, recovery_fraction=b/a if a else None)


def score_with_distances(metric, points, ref, gt, a2_parts, forward, reverse):
    """Bind exact precomputed vectors to the original scorer's matching calls."""
    a1=ref["a_centers"]
    a2=a2_parts[0]
    cache={(id(a1),id(points)):forward,(id(points),id(a2)):reverse}

    def nearest(query, target):
        key=id(query),id(target)
        if key in cache:
            return cache[key]
        value=metric.nearest(query,target)
        if (query is points and target is gt) or (query is gt and target is points):
            cache[key]=value
        return value

    original=metric.score_cloud
    namespace=dict(original.__globals__,nearest=nearest,a2_reference=lambda _:a2_parts)
    score=FunctionType(original.__code__,namespace,original.__name__)(points,ref,gt)
    return score, float(cache[id(points),id(gt)].mean()), float(cache[id(gt),id(points)].mean())


def net_scores(data, ref, gt, metric, old):
    world,f,k=data["world"],data["F"],int(data["k"])
    a1,weights,j=(ref[x] for x in ("a_centers","a_weights","a_is_j"))
    a2_parts=metric.a2_reference(ref)
    risk=metric.nearest(world,a2_parts[0])
    sets=dict(N=np.arange(8192),S=np.arange(8192,16384),F=f)
    sets.update({arm:data[f"{arm}_final"] for arm in ARMS[3:]})
    distances={key:metric.nearest(a1,world[ids]) for key,ids in sets.items()}
    def mask(key):
        return np.asarray(THRESHOLDS)[:,None] >= distances[key]
    original=mask("F")
    if old is not None:
        old_n, old_j, old_w, old_f, old_after=old
        n=len(a1)
        require(int(old_n)==n and np.array_equal(weights,old_w) and
                np.array_equal(j,np.unpackbits(old_j,count=n).astype(bool)) and
                np.array_equal(original,np.unpackbits(old_f,axis=1,count=n).astype(bool)), "historical A1 identity")
    result=dict(k=k,arms={},geometry={})
    for arm,ids in sets.items():
        points=world[ids]
        arm_risk=risk[ids]
        score,pd,gd=score_with_distances(metric,points,ref,gt,a2_parts,distances[arm],arm_risk)
        g=score["regions"]["A1"]
        require(abs(score["CD_L1_mm"]-(pd+gd)/2)<1e-8,"historical CD directions")
        score.update(CD_P_to_G_mm=pd,CD_G_to_P_mm=gd,
                     severe=bool(g["E"]["p95_mm"]>20 or g["J"]["coverage"]["2.0"]==0))
        score["A1_coverage_pct"]={
            name:{f"{t:g}":float(np.average(distances[arm][region]<=t,weights=weights[region])*100)
                  for t in THRESHOLDS}
            for name,region in (("E",~j),("J",j))}
        ordered=np.sort(arm_risk)
        score["A2_rank_quantiles_mm"]={
            str(p):float(ordered[(p*len(ids)+99)//100-1]) for p in (50,90,95,99)}
        require(abs(score["A2_rank_quantiles_mm"]["95"]-
                    score["reverse_discrete_reference"]["A2"]["p95_mm"])<1e-10,"historical A2 P95")
        score["A2_far20_fraction"]=float(np.mean(arm_risk>20))
        result["arms"][arm]=score
    for arm in ARMS[3:]:
        retained=metric.nearest(a1,world[data[f"{arm}_retained"]])
        retained_mask=np.asarray(THRESHOLDS)[:,None]>=retained
        if old is not None and arm=="GD-NET":
            require(np.array_equal(retained_mask,np.unpackbits(old_after,axis=1,count=len(a1)).astype(bool)),
                    "historical GD deletion bitmap")
        final=mask(arm)
        native=mask("N")
        t,l=data[f"{arm}_T"],data[f"{arm}_L"]
        gain=float((risk[t].sum()-risk[l].sum())/len(f))
        require(abs(float(risk[f].mean()-risk[sets[arm]].mean())-gain)<1e-10,"A2 exchange mean identity")
        by_region={}
        for name,region in (("E",~j),("J",j)):
            for i,r in enumerate(THRESHOLDS):
                w=weights[region]
                bits=original[i,region],retained_mask[i,region],final[i,region]
                native_i=native[i,region]
                native_loss=float(w[native_i & ~bits[2]].sum()*100/w.sum())
                native_gain=float(w[bits[2] & ~native_i].sum()*100/w.sum())
                by_region[f"{name}@{r:g}"]=dict(**partition(*bits,w),native_loss_pp=native_loss,
                                                  native_gain_pp=native_gain,native_net_pp=native_gain-native_loss)
        result["geometry"][arm]=dict(reference_F=by_region,A2_mean_gain_mm=gain)
    return result


def guard(inputs, output):
    allowed = {Path(p).resolve(strict=True) for p in inputs}
    def hook(event, args):
        if event != "open" or isinstance(args[0],int):
            return
        p=Path(os.fsdecode(args[0])).resolve()
        flags=args[2]
        write=flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)
        if write and p != output:
            raise PermissionError("outside case output path")
        if not write and p.suffix.lower() in (".npz",".npy",".nrrd",".nhdr",".pt",".pth",".json",".jsonl") and p not in allowed|{output}:
            raise PermissionError("outside exact case read paths")
    sys.addaudithook(hook)


def run(q, mode):
    out=Path(q["output"])
    require(out.is_absolute() and out.parent.resolve(strict=True)==out.parent and not os.path.lexists(out),
            "fresh case output")
    if mode=="visible":
        require(set(q)=={"case_id","visible","scores","k","control_order","output"},"strict visible job schema")
        guard([q[k]["path"] for k in ("visible","scores")],out)
        b=io.BytesIO()
        np.savez(b,**visible(q))
        raw=b.getvalue()
    else:
        require(set(q)=={"case_id","selected","world_frame","target","target_array_sha256","raw",
                         "metric","pilot","reader","frozen_deletion","output"},"strict evaluator job schema")
        metric=module(q["metric"],"p1_net_metric")
        pilot=module(q["pilot"],"p1_net_geometry")
        reader=pilot.raw_reader(q["reader"])
        # Import lazy dependencies before the output and data guard.
        import skimage.measure
        allowed=[q[k]["path"] for k in ("selected","target","frozen_deletion")]
        allowed.extend(q["raw"][k]["path"] for k in ("defective","implant"))
        guard(allowed,out)
        with np.load(io.BytesIO(fixed_bytes(q["selected"])),allow_pickle=False) as z:
            data={name:z[name] for name in z.files}
        g,=npz(q["target"],("implant",))
        require(g.shape==(8192,3) and g.dtype==np.float32 and np.isfinite(g).all() and
                sha(g.tobytes())==q["target_array_sha256"],"ordered G target sample")
        gt=metric.world_points(g,q["world_frame"])
        d,aff,o=reader(pilot.verified_path(q["raw"]["defective"]))
        implant,ga,go=reader(pilot.verified_path(q["raw"]["implant"]))
        require(np.array_equal(aff,ga) and np.array_equal(o,go) and
                sha(np.column_stack((aff,o)).tobytes())==q["raw"]["affine_sha256"],"D/G physical affine")
        ref=metric.surface_references(implant,d,aff,o)
        del d,implant
        for region,mask in (("E",~ref["a_is_j"]),("J",ref["a_is_j"])):
            require(mask.any() and np.isclose(ref["a_weights"][mask].sum(),
                    q["raw"]["reference_expectation"][region+"_area_mm2"],rtol=1e-12,atol=0),
                    "historical physical area")
        old=npz(q["frozen_deletion"],("deletion_A1_count","deletion_is_J","deletion_area",
                                     "deletion_F","deletion_retained"))
        values=net_scores(data,ref,gt,metric,old)
        raw=(json.dumps(dict(case_id=q["case_id"],**values),allow_nan=False)+"\n").encode()
    with out.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    require(out.read_bytes()==raw,"case output readback")
    return dict(path=str(out),bytes=len(raw),sha256=sha(raw))


if __name__=="__main__":
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.optimize==0,"isolated invocation")
    start=monotonic()
    mode=sys.argv[1]
    require(mode in ("visible","evaluate") and len(sys.argv)==2,"fixed case phase")
    job=json.load(sys.stdin)
    print(json.dumps(dict(**run(job,mode),elapsed_s=monotonic()-start)),flush=True)
