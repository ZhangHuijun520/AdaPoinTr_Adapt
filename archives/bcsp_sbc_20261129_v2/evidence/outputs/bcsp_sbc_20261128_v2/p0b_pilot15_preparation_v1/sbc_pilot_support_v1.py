"""Training-sampled G->P support, never official area-weighted scores."""
import torch

def need(ok, message):
    if not ok: raise ValueError(message)

def nearest(torch, prediction, target):
    need(prediction.ndim == target.ndim == 2 and prediction.shape[1] == target.shape[1] == 3,
         'point layout')
    need(prediction.dtype == target.dtype == torch.float32 and prediction.device == target.device,
         'FP32 points on one device')
    need(bool(torch.isfinite(prediction).all() and torch.isfinite(target).all()),'finite points')
    # Same original cdist**2 -> min -> sqrt convention. First dense row wins a tie.
    squared = torch.cdist(prediction.unsqueeze(0), target.unsqueeze(0), p=2).square()[0]
    value, index = squared.min(dim=0)
    return value.sqrt(), index

def summarize(distance, index, labels, scale, children=32):
    need(distance.ndim == index.ndim == labels.ndim == 1 and distance.shape == index.shape == labels.shape,
         'ordered target row layout')
    need(labels.dtype == torch.uint8 and bool(((labels==0)|(labels==1)).all()),'E=0/J=1')
    need(index.dtype == torch.int64 and bool((index>=0).all()) and children==32,'parent slots')
    need(bool(torch.isfinite(distance).all() and (distance>=0).all()) and
         isinstance(scale,(float,int)) and 0<float(scale)<float('inf'),'distance/physical scale')
    r=distance.double()*scale
    u=((r-1)/2).clamp(0,1); phi=3*u.square()-2*u.pow(3)
    derivative=3*u*(1-u)
    active=(r>1)&(r<3)
    result={}
    weights_s=torch.empty_like(derivative)
    for value,name in ((0,'E'),(1,'J')):
        mask=labels==value; n=int(mask.sum());need(n>=32,'region below32')
        a=active&mask;m=int(a.sum())
        parents,counts=torch.unique(index[a]//children,return_counts=True)
        count=int(parents.numel())
        result[name]={'n':n,'active_rows':m,'active_fraction':m/n,'distinct_parents':count,
          'top8_parent_fraction':None if m==0 else float(counts.sort(descending=True).values[:8].sum())/m,
          'bins_counts':[int((mask&b).sum()) for b in (r<=1,(r>1)&(r<2),(r>=2)&(r<3),r>=3)],
          'far20_rows':int((mask&(r>20)).sum()),'phi_mean':float(phi[mask].mean()),
          'phi_prime_mean':float(derivative[mask].mean()),
          'phi_prime_quantiles':torch.quantile(derivative[mask],torch.tensor([0.,.25,.5,.75,1.],dtype=r.dtype,device=r.device)).tolist(),
          'saturated_loss_fraction':None if float(phi[mask].sum())==0 else float(phi[mask&(r>=3)].sum()/phi[mask].sum()),
          'support_pass':m>=32 and m/n>=.1 and count>=16}
        weights_s[mask]=derivative[mask]/(2*n)
    wb=derivative/len(labels)
    tv=None if float(wb.sum())==0 or float(weights_s.sum())==0 else float(.5*(wb/wb.sum()-weights_s/weights_s.sum()).abs().sum())
    result.update(support_pass=all(result[k]['support_pass'] for k in ('E','J')),
                  TV=tv,TV_pass=None if tv is None else tv>=.1,
                  saturated_rows=int((r>=3).sum()),distance_direction='G_to_P',
                  meaning='sampled training target rows; not official E/J area coverage')
    return result
