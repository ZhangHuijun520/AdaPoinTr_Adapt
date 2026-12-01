"""Frozen N head references only:70 FC/70 pairs; crop padding before distances."""
def require(v,s):
    if not v:raise ValueError(s)
LIMITS=dict(FC_forward=70,pairwise_calls=70,valid_unique_cases=550,physical_FC_case_slots=560,discarded_padding_slots=10)
class Budget:
    def __init__(self):self.counts={k:0 for k in LIMITS};self.seen=set()
    def claim(self,k,n=1):
        require(self.counts[k]+n<=LIMITS[k],'reference550 budget '+k);self.counts[k]+=n
def validate_batches(fold,canonical,reused,batches):
    require(fold in ('C','D') and len(canonical)==len(set(canonical))==315 and len(reused)==len(set(reused))==40,'fold315/reuse40')
    require(set(reused)<=set(canonical) and all(c.startswith('train__') for c in canonical),'training-only roster')
    remaining=[c for c in canonical if c not in set(reused)];require(len(batches)==35,'exact35 batches per fold')
    for i,b in enumerate(batches):
        ids=remaining[i*8:(i+1)*8];n=len(ids)
        require(b==dict(batch_index=i,valid_ids=ids,physical_FC_slots=ids+[ids[0]]*(8-n),valid_slots=list(range(n)),discard_FC_padding_slots=list(range(n,8)),distance_pair_only_valid_cases=True),'fixed canonical remainder/padding/crop')
def materialize(fc,bridge,batch,fold,scope,budget,synthetic=False):
    import torch
    from ncp_reference_binding_v1 import bind_native,sha,KERNEL_SHA256
    ids=scope['valid_ids'];n=len(ids)
    require(1<=n<=8 and len(set(ids))==n and set(ids)<=batch['training_ids'],'valid unique training rows')
    require(scope['physical_FC_slots']==ids+[ids[0]]*(8-n) and scope['valid_slots']==list(range(n)) and scope['discard_FC_padding_slots']==list(range(n,8)),'exact deterministic padding')
    require(all((fold,c) not in budget.seen for c in ids),'do not regenerate existing reference')
    H,Q,G,labels,scale,P0=(batch[k] for k in ('H','Q','G','labels','scale','P0'))
    require(len(G)==len(labels)==len(scale)==len(P0)==n and len(H)==len(Q)==8,'physical and valid dimensions')
    require(all(not t.requires_grad for t in (H,Q,G,labels,scale,P0)) and all(not p.requires_grad for p in fc.parameters()) and all(not m.training for m in fc.modules()),'frozen teacher/eval')
    require(all(t.dtype==torch.float32 for t in (H,Q,G,scale,P0)) and labels.dtype==torch.uint8,'original FP32/uint8 input types')
    require(not torch.is_autocast_enabled() and not torch.is_autocast_cpu_enabled(),'no autocast')
    require(len(tuple(fc.parameters()))==4 and sum(p.numel() for p in fc.parameters())==442976,'actual native FC')
    if not synthetic:require(H.shape==(8,256,384) and Q.shape==(8,256,3) and G.shape==(n,8192,3) and H.device.type=='cuda','real reference batch shape')
    require(torch.equal(H[n:],H[:1].expand_as(H[n:])) and torch.equal(Q[n:],Q[:1].expand_as(Q[n:])),'padding exactly repeats first valid input')
    budget.claim('FC_forward');budget.claim('physical_FC_case_slots',8)
    with torch.no_grad():
        physical=(fc(H)+Q.unsqueeze(-2)).reshape(8,-1,3);prediction=physical[:n].contiguous()
        require(prediction.shape==G.shape and torch.isfinite(prediction).all(),'finite valid prediction')
        max_error=float((prediction-P0).abs().max());require(max_error<=1e-6,'native P0 replay differs')
        budget.claim('pairwise_calls');_,native=bridge.pair(prediction,G)
    records=[dict(case_id=c,fold=fold,role='train',reference_producer='frozen_chamfer_bridge.native',kernel_sha256=KERNEL_SHA256,mother_sha256=batch['mother_sha256'],cache_sha256=batch['provenance'][i]['cache_sha256'],target_sha256=sha(G[i]),labels_sha256=sha(labels[i]),native_sha256=sha(native[i]),scale_sha256=sha(scale[i:i+1])) for i,c in enumerate(ids)]
    reference=bind_native(G,labels,native,scale,ids,fold,records,batch['training_ids'],batch['mother_sha256'])
    budget.claim('valid_unique_cases',n);budget.claim('discarded_padding_slots',8-n);budget.seen.update((fold,c) for c in ids)
    require(not any(p.grad is not None for p in fc.parameters()),'teacher gradient buffers absent')
    return reference,dict(fold=fold,batch_index=scope['batch_index'],valid_ids=ids,padding_discarded=8-n,native_replay_max_abs=max_error,counts=dict(budget.counts),native_hash=sha(reference.native),mask_hash=sha(reference.masks))
