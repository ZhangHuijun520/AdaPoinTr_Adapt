"""Frozen native-positive reference binding. No file/model/distance operations."""
from dataclasses import dataclass
import hashlib
import torch
KERNEL_SHA256='6456934164750c2d326236effe4827dc37c77a7d6d915d3c28fa65a90a9b1c50'
def require(ok,message):
    if not ok:raise ValueError(message)
def sha(t):return hashlib.sha256(t.detach().cpu().contiguous().numpy().tobytes()).hexdigest()
@dataclass(frozen=True)
class NativeReference:
    fold:str
    case_ids:tuple
    target_hashes:tuple
    labels:torch.Tensor
    native:torch.Tensor
    scale:torch.Tensor
    masks:torch.Tensor
    integrity:tuple
    provenance:tuple
    def validate(self,target,distances,case_ids,fold):
        require(fold==self.fold and tuple(case_ids)==self.case_ids,'native fold/case identity')
        require(target.dtype==torch.float32 and not target.requires_grad,'frozen FP32 target')
        require(distances.shape==self.native.shape==target.shape[:2] and distances.dtype==self.native.dtype==target.dtype,'distance row/dtype identity')
        require(distances.device==target.device==self.native.device==self.labels.device==self.scale.device==self.masks.device,'reference device identity')
        require(tuple(sha(target[i]) for i in range(len(target)))==self.target_hashes,'target row hash changed')
        require(tuple(sha(x) for x in (self.labels,self.native,self.scale,self.masks))==self.integrity,'native reference mutated')
        require(not any(x.requires_grad for x in (self.labels,self.native,self.scale,self.masks)),'detached reference')
        require(bool(torch.isfinite(distances).all()) and bool((distances>=0).all()),'finite nonnegative current distance')
def bind_native(target,labels,native,scale,case_ids,fold,records,training_case_ids,expected_mother_sha256):
    require(fold in ('C','D') and len(case_ids)==len(set(case_ids))==len(records)==target.shape[0],'unique fold/batch identities')
    require(target.ndim==3 and target.shape[-1]==3 and target.dtype==torch.float32 and not target.requires_grad,'FP32 frozen target shape')
    require(labels.dtype==torch.uint8 and labels.shape==native.shape==target.shape[:2] and native.dtype==torch.float32,'reference shapes/dtypes')
    require(scale.shape==(len(case_ids),) and scale.dtype==torch.float32,'scale shape/dtype')
    require(target.device==labels.device==native.device==scale.device,'same device')
    require(bool(torch.isfinite(target).all()) and bool(torch.isfinite(native).all()) and bool((native>=0).all()),'finite reference')
    require(bool(torch.isfinite(scale).all()) and bool((scale>0).all()),'positive finite scale')
    require(bool(((labels==0)|(labels==1)).all()),'E=0 J=1 labels')
    for i,(cid,rec) in enumerate(zip(case_ids,records)):
        require(cid in training_case_ids and rec['case_id']==cid and rec['fold']==fold and rec['role']=='train','training-only reference role')
        require(rec['reference_producer']=='frozen_chamfer_bridge.native' and rec['kernel_sha256']==KERNEL_SHA256,'formal training-kernel reference required')
        require(rec['target_sha256']==sha(target[i]) and rec['labels_sha256']==sha(labels[i]) and rec['native_sha256']==sha(native[i]) and rec['scale_sha256']==sha(scale[i:i+1]),'reference byte bindings')
        require(all(len(rec[k])==64 and all(c in '0123456789abcdef' for c in rec[k]) for k in ('mother_sha256','cache_sha256')) and rec['mother_sha256']==expected_mother_sha256,'mother/cache provenance')
        require(int((labels[i]==0).sum())>=32 and int((labels[i]==1).sum())>=32,'original E/J support >=32')
    lab=labels.detach().clone();d=native.detach().clone();s=scale.detach().clone()
    # Shape [batch, region(E/J), threshold(2/3), target rows].
    masks=torch.stack([torch.stack([(lab==r)&(s[:,None]*d<=t) for t in (2.,3.)],dim=1) for r in (0,1)],dim=1).detach()
    return NativeReference(fold,tuple(case_ids),tuple(sha(target[i]) for i in range(len(target))),lab,d,s,masks,tuple(sha(x) for x in (lab,d,s,masks)),tuple((r['mother_sha256'],r['cache_sha256'],r['kernel_sha256']) for r in records))
