"""Pure array diagnostics; no file access, geometry kernels, or model imports."""
import numpy as np
TAUS=(.5,1.,2.,3.)
BUCKETS=np.array([.5,1,2,3,5,10,20],dtype=np.float64)
def need(ok,msg):
    if not ok: raise ValueError(msg)
def vectors(d,w):
    d=np.asarray(d,dtype=np.float64);w=np.asarray(w,dtype=np.float64)
    need(d.ndim==w.ndim==1 and d.size==w.size and d.size>0,'nonempty vector shape')
    need(np.isfinite(d).all() and (d>=0).all(),'finite nonnegative distances')
    need(np.isfinite(w).all() and (w>0).all() and np.isfinite(w.sum()),'positive finite area')
    return d,w
def four_state(n,v,w,tau):
    n,w=vectors(n,w);v,_=vectors(v,w);need(tau in TAUS,'fixed threshold')
    total=w.sum();bn=n<=tau;bv=v<=tau
    states=np.bincount(2*bn.astype(np.uint8)+bv.astype(np.uint8),weights=w,minlength=4)*100/total
    miss,gain,loss,ret=map(float,states);cn=float(w[bn].sum()*100/total);cv=float(w[bv].sum()*100/total)
    robustloss=float(w[(n<=tau-.05)&(v>tau+.05)].sum()*100/total)
    robustgain=float(w[(n>tau+.05)&(v<=tau-.05)].sum()*100/total)
    result=dict(miss=miss,gain=gain,loss=loss,ret=ret,cover_N=cn,cover_v=cv,net=cv-cn,
        robust_loss=robustloss,robust_gain=robustgain,
        boundary_area_pp=float(w[((n>=tau-.05)&(n<=tau+.05))|((v>=tau-.05)&(v<=tau+.05))].sum()*100/total),
        conditional_loss=None if cn<1 else 100*loss/cn,
        conditional_gain=None if 100-cn<1 else 100*gain/(100-cn),area_mm2=float(total))
    need(max(abs(sum(states)-100),abs(cn-ret-loss),abs(cv-ret-gain),abs(cv-cn-gain+loss))<=1e-8,'state conservation')
    return result
def tail_weights(n,w,ids):
    n,w=vectors(n,w);ids=np.asarray(ids)
    need(ids.shape==n.shape and np.issubdtype(ids.dtype,np.integer) and len(np.unique(ids))==len(ids),'unique integer face IDs')
    ix=np.lexsort((ids,-n));target=.05*w.sum();before=np.r_[0.,np.cumsum(w[ix])[:-1]]
    out=np.zeros_like(w);out[ix]=np.clip(target-before,0,w[ix])
    need(abs(out.sum()-target)<=max(1e-10,target*1e-10),'tail area conservation')
    return out
def region(n,r,s,w,ids):
    n,w=vectors(n,w);r,_=vectors(r,w);s,_=vectors(s,w);tw=tail_weights(n,w,ids)
    result={'area_mm2':float(w.sum()),'rows':len(w),'comparisons':{},'eight_states':{}}
    for tau in TAUS:
        code=4*(n<=tau).astype(np.uint8)+2*(r<=tau).astype(np.uint8)+(s<=tau).astype(np.uint8)
        result['eight_states'][str(tau)]=(np.bincount(code,weights=w,minlength=8)*100/w.sum()).tolist()
    for name,v in [('R',r),('S',s)]:
        delta=v-n;b0=np.searchsorted(BUCKETS,n,side='left');b1=np.searchsorted(BUCKETS,v,side='left')
        matrix=np.bincount(b0*8+b1,weights=w,minlength=64).reshape(8,8)*100/w.sum()
        result['comparisons'][name]={'thresholds':{str(t):four_state(n,v,w,t) for t in TAUS},
            'migration_8x8_pp':matrix.tolist(),'worse_mm':float(np.average(np.maximum(delta,0),weights=w)),
            'better_mm':float(np.average(np.maximum(-delta,0),weights=w)),
            'signed_delta_mm':float(np.average(delta,weights=w)),
            'tail_delta_mm':float(np.average(delta,weights=tw)),
            'tail_worse_mm':float(np.average(np.maximum(delta,0),weights=tw)),
            'native_covered_worse_mm':{str(t):None if not (n<=t).any() else float(np.average(np.maximum(delta[n<=t],0),weights=w[n<=t])) for t in TAUS}}
    return result
def analyze_atoms(a):
    keys={'face_id','area_mm2','is_j','d_N','d_R','d_S'}
    need(set(a)==keys,'exact atom fields')
    n,w=vectors(a['d_N'],a['area_mm2']);j=np.asarray(a['is_j']);ids=np.asarray(a['face_id'])
    need(j.dtype==np.bool_ and j.shape==n.shape and j.any() and (~j).any(),'nonempty E/J partition')
    tail_weights(n,w,ids)
    for k in ('d_R','d_S'):vectors(a[k],w)
    return {name:region(n[mask],np.asarray(a['d_R'])[mask],np.asarray(a['d_S'])[mask],w[mask],ids[mask]) for name,mask in [('E',~j),('J',j)]}
def source_statistics(values,source_ids,indices):
    values=np.asarray(values,dtype=np.float64);sources=sorted(set(source_ids));ix=np.asarray(indices)
    need(values.shape==(105,) and len(source_ids)==105 and len(sources)==21 and np.isfinite(values).all(),'105 cases/21 sources')
    need(all(source_ids.count(s)==5 for s in sources),'five cases per source')
    need(ix.shape==(2000,21) and np.issubdtype(ix.dtype,np.integer) and ix.min()>=0 and ix.max()<21,'fixed bootstrap shape/range')
    m=np.array([values[[i for i,s in enumerate(source_ids) if s==key]].mean() for key in sources])
    loo=np.array([np.delete(m,i).mean() for i in range(21)])
    return dict(source_order=sources,source_values=m.tolist(),mean=float(m.mean()),CI95=np.quantile(m[ix].mean(axis=1),[.025,.975],method='linear').tolist(),LOO_min=float(loo.min()),LOO_max=float(loo.max()),positive_sources=int((m>0).sum()))

