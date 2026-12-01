"""Only scientific change: fixed native-positive threshold crossing hinge."""
import math
import torch
from ncp_reference_binding_v1 import NativeReference,require
LAMBDA_BAND=0.00398726344172444
def native_keep(distances,target,reference,case_ids,fold):
    require(isinstance(reference,NativeReference),'bound native reference required')
    reference.validate(target,distances,case_ids,fold)
    per_case=[];support=[];terms=[]
    for i in range(distances.shape[0]):
        four=[];counts=[]
        for r in (0,1):
            for k,t in enumerate((2.,3.)):
                mask=reference.masks[i,r,k];n=int(mask.sum());counts.append(n)
                # Empty masks retain the graph and fixed 1/4 normalization.
                value=torch.relu(distances[i,mask]-t/reference.scale[i]).mean() if n else distances[i].sum()*0.
                four.append(value)
        row=torch.stack(four);terms.append(row);support.append(counts);per_case.append(row.sum()/4.)
    keep=torch.stack(per_case).mean();require(bool(torch.isfinite(keep)),'finite NCP loss')
    return keep,dict(term_order=('E2','E3','J2','J3'),support=support,terms=torch.stack(terms).detach(),per_case=torch.stack(per_case).detach())
def objective(legacy,bridge,coarse,prediction,target,arm,case_ids,fold,reference=None,regions=None,scale=None,lambda_keep=0.):
    require(arm in ('R','S','K','T'),'R/S/K/T only')
    require(math.isfinite(lambda_keep) and lambda_keep>=0,'nonnegative finite keep coefficient')
    require(arm in ('K','T') or lambda_keep==0,'no keep coefficient in R/S')
    l0,qcd,pcd,d=bridge.l0(coarse,prediction,target)
    band=legacy.auxiliary(d,target,'S',scale,regions) if arm in ('S','T') else None
    keep,info=native_keep(d,target,reference,case_ids,fold) if arm in ('K','T') else (None,None)
    loss=l0
    if band is not None:loss=loss+LAMBDA_BAND*band
    if keep is not None:loss=loss+lambda_keep*keep
    require(bool(torch.isfinite(loss)),'finite complete objective')
    return dict(loss=loss,L0=l0,coarse_cd=qcd,dense_cd=pcd,G_to_P=d,band=band,keep=keep,keep_info=info)
