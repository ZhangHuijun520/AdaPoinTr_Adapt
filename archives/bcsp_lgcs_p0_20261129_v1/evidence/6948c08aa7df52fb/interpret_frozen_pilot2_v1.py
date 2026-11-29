"""Descriptive join of two already-frozen pilot artifacts. No new geometry or model."""
from pathlib import Path
import hashlib
import json
import numpy as np
import torch

D=Path(__file__).resolve().parent
E=D/'post_diagnostic_freeze_audit_v1'
audit=json.loads((E/'formal_post_diagnostic_freeze_receipt_v1.json').read_bytes())
assert audit['status']=='FORMAL_READONLY_POST_DIAGNOSTIC_FREEZE_AUDIT_PASS_WITH_DOCUMENTED_EVIDENCE_LIMITS'
out=E/'evidence/output';cases=[]
for row in audit['cases']:
    cid=row['case_id']
    with np.load(out/(cid+'_reference.npz'),allow_pickle=False) as z:
        codes=z['label_codes'];names=z['reason_names'];seconds=float(z['reference_seconds']);faces=int(z['graph_faces'])
    labels=names[codes]
    edge=labels!='SELF_OR_DUPLICATE';H=labels=='H_BONE'
    unknown=np.isin(labels,['UNKNOWN_TOPOLOGY','DIFF_COMPONENT','MISSING_FACE','UNKNOWN_NORMAL','UNKNOWN_CHORD','GRAPH_THRESHOLD_BOUNDARY','UNKNOWN_REGION'])
    count=int(edge.sum());hcount=int(H.sum());uncount=int((unknown&edge).sum())
    counts={str(name):int((labels==name).sum()) for name in names}
    with np.load(out/(cid+'_point_weights.npz'),allow_pickle=False) as z:
        C,L,U=z['C'],z['L'],z['U'];rho=z['rho'];valid=z['valid'];reason=z['reason']
    trace=torch.load(out/(cid+'_observed1_trace.pt'),map_location='cpu',weights_only=True)
    pool=trace['pool'];mask=pool['winner_tie_mask'][0].numpy();tie=pool['tie_count'][0].numpy()
    bits=(mask[:,:,None]&(1<<np.arange(16)))>0
    contribution=(bits*H[None,:,:]).sum(-1)/tie
    upper=(bits*(H|unknown)[None,:,:]).sum(-1)/tie
    delta=100*np.mean(np.sum((C-L)*H,axis=1))
    lower=delta+100*np.mean(np.sum(np.minimum(0,C-L)*unknown,axis=1))
    higher=delta+100*np.mean(np.sum(np.maximum(0,C-L)*unknown,axis=1))
    cases.append(dict(case_id=cid,centers=8192,native_slots=int(labels.size),unique_nonself_edges=count,reason_counts=counts,H_bone_edges=hcount,H_edge_pct=100*hcount/count,H_missing_sensitivity_upper_pct=100*(hcount+uncount)/count,unknown_edges=uncount,known_edge_pct=100*(count-uncount)/count,out_of_proxy_range_edges=counts.get('OUT_OF_PROXY_RANGE',0),out_of_proxy_range_pct=100*counts.get('OUT_OF_PROXY_RANGE',0)/count,centers_with_H=int(np.any(H,axis=1).sum()),PCA_active_centers=int((rho>0).sum()),PCA_active_pct=100*float(np.mean(rho>0)),ESS_defined_centers=int(valid.sum()),ESS_defined_pct=100*float(valid.mean()),kernel_reason_counts={str(v):int((reason==v).sum()) for v in np.unique(reason)},H_mass_U_pct=100*float(np.mean(np.sum(U*H,axis=1))),H_mass_C_pct=100*float(np.mean(np.sum(C*H,axis=1))),H_mass_L_pct=100*float(np.mean(np.sum(L*H,axis=1))),DeltaH_C_minus_L_pp=float(delta),DeltaH_unknown_lower_pp=float(lower),DeltaH_unknown_upper_pp=float(higher),actual_max_H_tie_split_channel_fraction_pct=100*float(contribution.mean()),actual_max_H_or_unknown_channel_upper_pct=100*float(upper.mean()),max_tie_channels_pct=100*float(np.mean(tie>1)),graph_faces=faces,reference_seconds=seconds,reference_remaining_to600_seconds=600-seconds))
receipt=dict(status='FROZEN_TWO_CASE_DESCRIPTIVE_REVIEW_ONLY',audit_sha256=hashlib.sha256((E/'formal_post_diagnostic_freeze_receipt_v1.json').read_bytes()).hexdigest(),cases=cases,new_model_calls=0,new_geometry_or_weight_computation=False,all_values_from_existing_arrays=True,science_gate_decision=False,A15_complete=False,B15_read=False,limits=['Two training cases only, not15-case group or independent-source generalization','H_bone conservative discrete graph proxy, not anatomical layer truth or feature information loss','Unknown retained; range-out is known negative for this proxy, not proof of absence of thin-layer mixing','Max tie selection is not total influence because GroupNorm couples centers and slots','No16-direction null or near-J path evidence in pilot, so G4S/G6 cannot be decided','No completion-accuracy comparison or trained modification in this diagnostic'])
(E/'two_case_descriptive_review_v1.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
print(json.dumps(receipt))
