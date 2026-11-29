"""FP64 CPU reference for point-only direction and fixed offline controls."""
import hashlib
import numpy as np
from lgcs_d_replay_v1 import require

def direction(points,center):
    points=np.asarray(points,np.float64); center=np.asarray(center,np.float64)
    require(points.ndim==2 and points.shape[1]==3 and np.isfinite(points).all(),'finite point-only coordinates')
    d=np.linalg.norm(points-center,axis=1)
    order=np.lexsort((np.arange(len(points)),d))
    seen=set(); ids=[]
    for i in order:
        key=tuple(points[i])
        if d[i]==0 or key in seen: continue
        ids.append(int(i)); seen.add(key)
        if len(ids)==24: break
    if len(ids)<24: return dict(rho=0.,normal=np.zeros(3),reason='LESS_THAN_24_UNIQUE_NONZERO',indices=ids)
    if d[ids[-1]]>20: return dict(rho=0.,normal=np.zeros(3),reason='RADIUS_OVER_20MM',indices=ids)
    normals=[]; planarities=[]; valid=True
    for k in (12,24):
        x=points[ids[:k]]; x=x-x.mean(0)
        values,vectors=np.linalg.eigh(x.T@x/k)
        require(values[0]>=-1e-10,'nonnegative PCA spectrum')
        values=np.maximum(values,0)
        p=float((values[1]-values[0])/(values[2]+1e-12))
        valid &= values[1]>=1e-6 and p>=.25
        normals.append(vectors[:,0]); planarities.append(p)
    agreement=float(abs(normals[0]@normals[1]))
    valid &= agreement>=np.cos(np.pi/9)
    rho=np.clip(min(planarities)*agreement,0,1) if valid else 0.
    return dict(rho=float(rho),normal=normals[0],reason='VALID' if valid else 'PCA_FALLBACK',indices=ids,planarity=planarities,agreement=agreement)

def weights(distance2,h):
    require(h>0 and np.isfinite(h),'positive bandwidth')
    a=-np.asarray(distance2,np.float64)/(2*h*h)
    require(a.ndim==1 and len(a)>0 and np.isfinite(a).all(),'nonempty finite kernel')
    a=np.exp(a-a.max()); return a/a.sum()

def ess(w):
    return float(1/np.sum(np.asarray(w)**2))

def controls(offsets,normal,rho,beta=3.):
    offsets=np.asarray(offsets,np.float64); d2=np.sum(offsets**2,axis=1)
    require(offsets.ndim==2 and offsets.shape[1]==3 and np.isfinite(offsets).all(),'finite offsets')
    require(0<=rho<=1 and beta>=0,'fixed kernel domain')
    positive=np.sqrt(d2[d2>1e-12])
    if not len(positive): return dict(valid=False,reason='NO_POSITIVE_DISTANCE',zero_effect=True)
    h=float(np.median(positive)); C0=weights(d2,h)
    if rho==0 or beta==0:
        L=C0.copy()  # Do not inspect or project an undefined fallback normal.
    else:
        require(np.asarray(normal).shape==(3,) and np.isfinite(normal).all() and abs(np.linalg.norm(normal)-1)<=1e-10,'active unit direction')
        L=weights(d2+beta*rho*(offsets@normal)**2,h)
    target=ess(L); lo,hi=h/64,h*64
    tolerance=max(.05,.01*target)
    if rho==0 or beta==0:
        return dict(valid=True,reason='IDENTITY',C0=C0,C=C0.copy(),L=L,h=h,h_C=h,ess_error=0.,zero_effect=True)
    if abs(ess(C0)-target)<=tolerance:
        return dict(valid=True,reason='ORIGINAL_BANDWIDTH_WITHIN_TOLERANCE',C0=C0,C=C0.copy(),L=L,h=h,h_C=h,ess_error=abs(ess(C0)-target),zero_effect=False)
    if not (ess(weights(d2,lo))-tolerance<=target<=ess(weights(d2,hi))+tolerance):
        nearest=lo if target<ess(weights(d2,lo)) else hi
        return dict(valid=False,reason='ESS_UNREACHABLE',C0=C0,C=weights(d2,nearest),L=L,h=h,h_C=nearest,zero_effect=True)
    for _ in range(40):
        mid=np.sqrt(lo*hi)
        if ess(weights(d2,mid))<target: lo=mid
        else: hi=mid
    hC=np.sqrt(lo*hi); C=weights(d2,hC); error=abs(ess(C)-target)
    return dict(valid=error<=tolerance,reason='MATCHED' if error<=tolerance else 'ESS_UNMATCHED',C0=C0,C=C,L=L,h=h,h_C=hC,ess_error=error,zero_effect=error>tolerance)

def null_axis(case_id,row,replicate):
    require(0<=replicate<16 and row>=0,'fixed direction null identity')
    raw=hashlib.sha256(('LGCS-P0-axis-null-v2|'+case_id+'|'+str(row)+'|'+str(replicate)).encode()).digest()
    v=np.array([2*int.from_bytes(raw[i:i+8],'big')/(2**64-1)-1 for i in (0,8,16)])
    norm=np.linalg.norm(v)
    return v/norm if norm>1e-12 else np.array([1.,0.,0.])
