"""Frozen HO-visible policies and matched controls. This module accepts only predictions."""
import numpy as np

CONTROLS=("B0","B1","B2","B3","B4","B5","G","GD","GH","Full","Hperm","Risk-only","No-support-screen")
ARMS=("G","GD","GH","Full","Hperm")


def proposals(score, locked, per_arm, ca_policy):
    if (locked["arm"],locked["config"],locked["tau_r"],locked["tau_b"],locked["tau_i"])!=("GD",51,.70,.20,.05):
        raise ValueError("frozen confirmatory GD policy")
    ids=np.arange(16384,dtype=np.int32)
    f=score["F"]
    if f.shape!=(8192,) or not (np.diff(f)>0).all() or f.min()<0 or f.max()>=len(ids):
        raise ValueError("frozen F membership")
    in_f=np.zeros(len(ids),bool);in_f[f]=True
    inside=ids[in_f];outside=ids[~in_f]
    A,R,B=[score[k] for k in ("a_hat","p_r","p_b")]
    fixed=[(ARMS.index(a),v["tau_r"],v["tau_b"],v["tau_i"]) for a,v in per_arm.items()]
    if not fixed or 1 not in [x[0] for x in fixed] or (1,.70,.20,.05) not in fixed:
        raise ValueError("bound per-arm CA policies")
    ca_T,ca_L,ca_K=ca_policy(A,R,B,f,fixed)
    chosen=[x[0] for x in fixed].index(1)
    k=int(ca_K[chosen])
    T,L=np.full((len(CONTROLS),409),-1,np.int32),np.full((len(CONTROLS),409),-1,np.int32)
    baseline=score["B0_B5"]
    y=score["y_rank"]
    for j in range(6):
        z=baseline[:,j]
        T[j,:k]=inside[np.lexsort((inside,-z[inside]))[:k]]
        L[j,:k]=outside[np.lexsort((outside,z[outside]))[:k]]
    fixed_del=[];fixed_ins=[]
    for j,arm in enumerate(ARMS):
        dr=inside[np.lexsort((inside,-y[j,inside]))]
        ir=outside[np.lexsort((outside,A[j,outside]))]
        fixed_del.append(dr[:409]);fixed_ins.append(ir[:409])
        T[6+j,:k]=dr[:k]
        L[6+j,:k]=ir[:k]
    T[11,:k]=inside[np.lexsort((inside,-A[1,inside],-R[1,inside]))[:k]]
    L[11,:k]=fixed_ins[1][:k]
    cand=inside[R[1,inside]>=locked["tau_r"]]
    dr=cand[np.lexsort((cand,-R[1,cand],-A[1,cand]))]
    if len(dr)<k:
        raise ValueError("matched no-support control infeasible")
    T[12,:k]=dr[:k]
    L[12,:k]=ca_L[chosen,:k]
    for tt,ll in zip(T,L,strict=True):
        if not ((tt[k:]==-1).all() and (ll[k:]==-1).all()
                and len(set(tt[:k]))==len(set(ll[:k]))==k
                and in_f[tt[:k]].all() and (~in_f[ll[:k]]).all()):
            raise ValueError("same-k control membership")
    return dict(GD_T=ca_T[chosen],GD_L=ca_L[chosen],GD_k=np.array(k,np.int16),
          controls_T=T,controls_L=L,CA_arm_T=ca_T,CA_arm_L=ca_L,CA_arm_k=ca_K,
          fixed409_T=np.stack(fixed_del),fixed409_L=np.stack(fixed_ins))
