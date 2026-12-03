"""Score immutable CA proposals against separately authorized CA supervision."""
import hashlib
import math

import numpy as np

ARMS=("G","GD","GH","Full")
METRICS=("SafePrec","SupportFDR","InsertFAR","InsertFar20")
LIMITS=(.90,.05,.05,.01)
FIELDS=("k","safe","support","risk_insert","far20","remove_distance","insert_distance")


def case_counts(scores, labels, f):
    T,L,K=[scores[x] for x in ("T","L","k")]
    if T.shape!=L.shape or T.shape!=(144,409) or K.shape!=(144,):
        raise ValueError("frozen policy shapes")
    a,b,r,y,far=[labels[x] for x in ("a","b","r","y","far20")]
    inside=np.zeros(16384,bool)
    inside[f]=True
    opportunities=np.array([int(y[inside].sum()),int((~r&~inside).sum()),
       int(((a<=20)&~inside).sum()),int(((a<=20)&~r&~inside).sum())],np.int64)
    support=np.array([r[inside].sum(),y[inside].sum(),(~r[~inside]).sum()],np.int64)
    counts=np.zeros((144,7),np.float64)
    donors=np.zeros((144,2,8),np.float64)
    for j,k in enumerate(K):
        if not 0<=k<=409:
            raise ValueError("policy size")
        t,l=T[j,:k],L[j,:k]
        if (not (T[j,k:]==-1).all() or not (L[j,k:]==-1).all() or
            len(set(t))!=k or len(set(l))!=k or ((t<0)|(t>=16384)).any() or ((l<0)|(l>=16384)).any() or not inside[t].all() or inside[l].any()):
            raise ValueError("frozen policy indices")
        counts[j]=[k,y[t].sum(),b[t].sum(),r[l].sum(),far[l].sum(),a[t].sum(),a[l].sum()]
        for donor in (0,1):
            dt=t[t//8192==donor]
            dl=l[l//8192==donor]
            donors[j,donor]=[len(dt),len(dl),y[dt].sum(),b[dt].sum(),r[dl].sum(),far[dl].sum(),a[dt].sum(),a[dl].sum()]
    return counts,donors,opportunities,support


def aggregate(x,op):
    src=x.sum(1)
    support=src[:,0]>0
    active=src[support]
    total=src.sum(0)
    valid=len(active)>0
    c=x.shape[0]*x.shape[1]
    macro=active[:,1:5]/active[:,0,None] if valid else np.empty((0,4))
    micro=total[1:5]/total[0] if valid else np.full(4,np.nan)
    src_op=np.minimum(409,op).sum(1)
    raw_op=op.sum(1)
    capable=src_op>0
    uncapped=raw_op>0
    rec=src[capable,1]/src_op[capable] if capable.any() else np.array([])
    rec_u=src[uncapped,1]/raw_op[uncapped] if uncapped.any() else np.array([])
    mean=lambda a:float(np.mean(a)) if len(a) else None
    return dict(mean_k=float(total[0]/c),source_macro={k:mean(macro[:,j]) for j,k in enumerate(METRICS)},
      row_micro={k:float(micro[j]) if valid else None for j,k in enumerate(METRICS)},
      active_sources=int(support.sum()),active_cases=int((x[:,:,0]>0).sum()),
      opportunity_recall=mean(rec),uncapped_recall=mean(rec_u),
      distance_gain_mm=mean((active[:,5]-active[:,6])/active[:,0]),
      total_k=int(total[0]),opportunity_sources=int(capable.sum()),
      errors_per_case=dict(zip(METRICS[1:],map(float,total[2:5]/c),strict=True)), fixed409_error_fraction=dict(zip(METRICS[1:],map(float,total[2:5]/(409*c)),strict=True)))


def feasible(m,n_sources,n_cases):
    bad=[]
    for key,minimum in zip(METRICS,LIMITS,strict=True):
        for label in ("source_macro","row_micro"):
            value=m[label][key]
            if value is None or (value<minimum if key=="SafePrec" else value>minimum):
                bad.append(label+"_"+key)
    checks=dict(mean_k=m["mean_k"]>=82,active_sources=m["active_sources"]>=math.ceil(.7*n_sources),
          active_cases=m["active_cases"]>=math.ceil(.6*n_cases),
          opportunity_recall=m["opportunity_recall"] is not None and m["opportunity_recall"]>=.20,
          distance_gain_mm=m["distance_gain_mm"] is not None and m["distance_gain_mm"]>0)
    return bad+[k for k,v in checks.items() if not v]


def core_key(m):
    rates=m["source_macro"]
    return (m["mean_k"],rates["SafePrec"],-rates["SupportFDR"],-rates["InsertFAR"],-rates["InsertFar20"])


def choose(rows):
    per_arm={}
    for arm in ARMS:
        valid=[r for r in rows if r["arm"]==arm and not r["failures"]]
        if valid:
            per_arm[arm]=max(valid,key=lambda r:(*core_key(r),r["tau_r"],-r["tau_b"],-r["tau_i"]))
    selected=max(per_arm.values(),key=lambda r:(*core_key(r),-ARMS.index(r["arm"]))) if per_arm else None
    return selected,per_arm


def table(grid,counts,opp):
    out=[]
    for j,(arm,tr,tb,ti) in enumerate(grid):
        metrics=aggregate(counts[:,:,j,:],opp)
        out.append(dict(config=j,arm=ARMS[arm],tau_r=tr,tau_b=tb,tau_i=ti,**metrics,
                        failures=feasible(metrics,counts.shape[0],counts.shape[0]*5)))
    return out


def bootstrap(x,op,indices):
    counts=x.sum(1)[indices]
    k=counts[:,:,0]
    active=k>0
    total=counts.sum(1)
    denom=active.sum(1)
    prop=np.divide(counts[:,:,1:5],k[:,:,None],out=np.zeros_like(counts[:,:,1:5]),where=active[:,:,None])
    macro=np.divide(prop.sum(1),denom[:,None],out=np.full((len(indices),4),np.nan),where=denom[:,None]>0)
    micro=np.divide(total[:,1:5],total[:,0,None],out=np.full((len(indices),4),np.nan),where=total[:,0,None]>0)
    op=np.minimum(409,op).sum(1)[indices]
    active_op=op>0
    recall=np.divide(counts[:,:,1],op,out=np.zeros_like(k),where=active_op)
    rec=np.divide(recall.sum(1),active_op.sum(1),out=np.full(len(indices),np.nan),where=active_op.sum(1)>0)
    diff=np.divide(counts[:,:,5]-counts[:,:,6],k,out=np.zeros_like(k),where=active)
    gain=np.divide(diff.sum(1),denom,out=np.full(len(indices),np.nan),where=denom>0)
    def ci(v):
        f=v[np.isfinite(v)]
        return dict(interval=np.quantile(f,[.025,.975]).tolist() if len(f) else None,
                    finite_draws=len(f))
    return dict(source_macro={m:ci(macro[:,j]) for j,m in enumerate(METRICS)},
        row_micro={m:ci(micro[:,j]) for j,m in enumerate(METRICS)},mean_k=ci(k.sum(1)/(x.shape[0]*5)),
        opportunity_recall=ci(rec),distance_gain_mm=ci(gain),no_action_draws=int((denom==0).sum()))

