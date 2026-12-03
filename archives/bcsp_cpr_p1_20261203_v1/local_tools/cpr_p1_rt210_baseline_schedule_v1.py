"""RT-only non-learning baseline lock and shared sampler primitives."""
import hashlib
import math

import numpy as np
from scipy.stats import rankdata


def seed(s,cid):
    return int.from_bytes(hashlib.sha256(f"{s}|{cid}".encode()).digest()[:8],"big")


def scores(raw,cid):
    if raw.shape!=(16384,40) or not np.isfinite(raw).all():
        raise ValueError("raw geometry contract")
    rng=np.random.Generator(np.random.PCG64(seed(2026120202,cid)))
    own, cross, offset=(np.expm1(raw[:,i]) for i in (14,20,9))
    ranks=(rankdata(own,method="average")+rankdata(cross,method="average")-1.)/(2*16384)
    return np.stack((rng.random(16384),own,cross,offset,1-raw[:,11],ranks),axis=1)


def ap(labels,score):
    labels=np.asarray(labels,dtype=np.bool_)
    score=np.asarray(score)
    positives=int(labels.sum())
    if not 0<positives<len(labels):
        return None
    order=np.argsort(-score,kind="stable")
    ordered=score[order]
    ends=np.r_[np.flatnonzero(ordered[:-1]!=ordered[1:]),len(ordered)-1]
    cumulative=np.cumsum(labels[order],dtype=np.int64)[ends]
    increment=np.diff(cumulative,prepend=0)
    return float(np.sum((increment/positives)*(cumulative/(ends+1))))


def summarize(by_source):
    axes=("y","r")
    means={f"B{i}":{task:math.fsum(r[f"B{i}"][task] for r in by_source.values()
                                 if r[f"B{i}"][task] is not None) /
                  sum(r[f"B{i}"][task] is not None for r in by_source.values())
                  for task in axes} for i in range(6)}
    choice=max(means,key=lambda k:(means[k]["y"],means[k]["r"],-int(k[1:])))
    return choice,means


def schedule(sources,case_ids,sets):
    if len(sources)!=42 or len(case_ids)!=210 or len(set(case_ids))!=210:
        raise ValueError("RT source and case counts")
    rng=np.random.Generator(np.random.PCG64(2026120205))
    source_index=np.empty((400,8),np.uint8)
    case_index=np.empty((400,8),np.uint8)
    candidate=np.empty((400,8,2,512),np.uint16)
    for step in range(400):
        chosen=rng.choice(42,8,replace=False)
        source_index[step]=chosen
        for slot,source in enumerate(chosen):
            row=int(source)*5+int(rng.integers(5))
            case_index[step,slot]=row
            for part,pool in enumerate(sets[row]):
                candidate[step,slot,part]=rng.choice(pool,512,replace=False)
    perm=np.stack([np.random.Generator(np.random.PCG64(seed(2026120203,cid))).permutation(256)
                   for cid in case_ids]).astype(np.uint8)
    return dict(source_index=source_index,case_index=case_index,candidate=candidate,Hperm=perm)


def verify_schedule(table,sets):
    ci=table["case_index"]; si=table["source_index"]; iid=table["candidate"]
    if ci.shape!=(400,8) or si.shape!=(400,8) or iid.shape!=(400,8,2,512):
        raise ValueError("shared schedule shape")
    if not np.array_equal(ci//5,si) or not (np.diff(np.sort(si,axis=1),axis=1)>0).all() or np.max(ci)>=210:
        raise ValueError("8 distinct source identities per batch")
    mask=np.zeros((210,2,16384),bool)
    for i,group in enumerate(sets):
        for j,pool in enumerate(group):
            mask[i,j,pool]=True
    if not (np.diff(np.sort(iid,axis=-1),axis=-1)>0).all() or not mask[ci[:,:,None,None],np.arange(2)[None,None,:,None],iid].all():
        raise ValueError("sampled row membership/uniqueness")
    if not np.array_equal(np.sort(table["Hperm"],axis=1),np.broadcast_to(np.arange(256),(210,256))):
        raise ValueError("H permutation")

