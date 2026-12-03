"""CA visible-only feature scoring and policy proposals."""
import hashlib
import itertools
from pathlib import Path

import numpy as np

GRID=tuple((arm,r,b,i) for arm,r,b,i in itertools.product(
    range(4),(.50,.70,.90,.95),(.05,.10,.20),(.05,.10,.20)))


def need(valid,message):
    if not valid:
        raise ValueError(message)


def policy(a,r,b,f,grid=GRID):
    """Visible-only aligned prefix. Pad unused IDs with -1."""
    size=len(a[0])
    membership=np.zeros(size,bool)
    membership[f]=True
    T=np.full((len(grid),409),-1,np.int32);L=T.copy()
    K=np.empty(len(grid),np.int16)
    for row,(arm,tr,tb,ti) in enumerate(grid):
        inside=np.flatnonzero(membership & (r[arm]>=tr) & (b[arm]<=tb))
        outside=np.flatnonzero(~membership & (r[arm]<=ti))
        inside=inside[np.lexsort((inside,b[arm,inside],-r[arm,inside],-a[arm,inside]))]
        outside=outside[np.lexsort((outside,r[arm,outside],a[arm,outside]))]
        n=min(409,len(inside),len(outside))
        stop=np.flatnonzero(a[arm,inside[:n]]<=a[arm,outside[:n]])
        k=int(stop[0]) if len(stop) else n
        T[row,:k]=inside[:k]
        L[row,:k]=outside[:k]
        K[row]=k
    return T,L,K


def readout(torch,model_fn,load_path,records):
    outputs={}
    for rec in records:
        pack=torch.load(load_path(rec["checkpoint"]),map_location="cpu",weights_only=True)
        code=rec["arm"],rec["task"]
        need((pack["arm"],pack["task"])==code and pack["step"]==400 and code not in outputs,"readout head identity")
        model=model_fn(torch)
        model.load_state_dict(pack["state"],strict=True)
        model.eval().requires_grad_(False)
        outputs[code]=model
    need(len(outputs)==15,"15 frozen readout heads")
    return outputs


def score(x,reference,baseline_scores,clip,cid,torch,models,readout_kernel):
    pool=np.arange(16384,dtype=np.int64)
    perm=np.random.Generator(np.random.PCG64(int.from_bytes(hashlib.sha256(("2026120203|"+cid).encode()).digest()[:8],"big"))).permutation(256)[None]
    arrays=np.empty((5,3,16384),np.float32)
    with torch.inference_mode():
        for i,arm in enumerate(readout_kernel.ARMS):
            features=readout_kernel.masked(x[None],np.array([0]),pool[None],perm,arm)
            X=torch.from_numpy(features)
            for j,task in enumerate(readout_kernel.TASKS):
                y=models[arm,task](X).flatten()
                need(bool(torch.isfinite(y).all()),"nonfinite CA readout")
                if j==0:
                    need(bool((y<=np.log1p(1e6)).all()),"CA risk distance exceeds limit")
                    arrays[i,j]=torch.expm1(y.clamp_min(0)).numpy()
                else:
                    arrays[i,j]=torch.sigmoid(y).numpy()
    T,L,k=policy(arrays[:,0],arrays[:,1],arrays[:,2],reference)
    need(T.shape==L.shape==(144,409) and len(k)==144,"registered grid")
    return dict(candidate_id=pool.astype(np.int32),F=reference,a_hat=arrays[:,0],p_r=arrays[:,1],p_b=arrays[:,2],
                y_rank=np.minimum(arrays[:,1],1-arrays[:,2]),B0_B5=baseline_scores,
                T=T,L=L,k=k,clipped=clip)
