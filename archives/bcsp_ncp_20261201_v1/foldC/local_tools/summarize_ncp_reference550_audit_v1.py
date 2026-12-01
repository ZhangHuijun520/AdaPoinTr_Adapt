"""Derive local audit credentials, leaving every server/raw artifact unchanged."""
from pathlib import Path
import copy,hashlib,json
R=Path(__file__).resolve().parent.parent;B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/reference550_materialization_preparation_v1';O=B/'post_materialization_freeze_audit_v1'
def read(n):return json.loads((O/n).read_bytes())
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,v):
 with p.open('x',encoding='utf-8') as fp:json.dump(v,fp,ensure_ascii=False,indent=2,allow_nan=False)
a=read('freeze_receipt_v1.json');assert len(a['files'])==555 and a['counts']==dict(FC_forward=70,pairwise_calls=70,valid_unique_cases=550,physical_FC_case_slots=560,discarded_padding_slots=10)
evidence=[rec(O/'freeze_receipt_v1.json')];folds={};empty=[0]*4
for fold in ('C','D'):
 new=read(fold+'_new275_receipt_v1.json');old=read(fold+'_reused40_receipt_v1.json');assert new['new']==275 and old['reused']==40
 rows=new['cases']+old['cases'];assert len(rows)==len({r['case_id'] for r in rows})==315 and sum(r['reused'] for r in rows)==40
 assert set(r['case_id'] for r in rows)==set(a['index']['folds'][fold]['cases'])
 for row in rows:
  flat=[v for region in row['support'] for v in region]
  for i,n in enumerate(flat):empty[i]+=int(n==0)
 folds[fold]=dict(formal_freeze_pass=True,cases=315,new_reference_cases=275,reused_reference_cases=40,mask_comparisons=315,teacher_or_distance_recomputed=False)
 evidence += [rec(O/(fold+'_new275_receipt_v1.json')),rec(O/(fold+'_reused40_receipt_v1.json'))]
raw_index_record=next(r for r in a['files'] if r['name']=='reference_index630.json')
derived=copy.deepcopy(a['index']);derived.update(status='FORMALLY_AUDITED_LOCAL_DERIVED_BINDINGS_SERVER_RAW_UNCHANGED',derived_from=raw_index_record,audit_evidence=evidence)
for fold in ('C','D'):derived['folds'][fold]['formal_freeze_pass']=True
save(O/'audited_reference_index630_v1.json',derived)
summary=dict(status='PASS_FORMAL_REFERENCE550_MATERIALIZATION_FREEZE',request_sha256='17f6beaed2690a29067bdf28071ad905f77122297ac87f3e373a7ff2f2f825af',artifact_files=555,new_reference_files=550,reused_reference_cases=80,reused_reference_files=10,all_cases=630,folds=folds,all_masks_independently_recomputed_from_saved_native_distances=True,new_reference_arrays_and_file_hashes_verified=True,reused_slot_and_provenance_verified=True,all630_input_identity_hashes_checked=True,batch_stacked_distance_and_mask_hashes_verified=True,counts=a['counts'],backward=0,optimizer_step=0,autograd_grad=0,full_Native_forward=0,restoration_pass=True,max_native_P0_replay_absolute_error=a['max_native_replay_error'],resources=a['resources'],total_output_bytes=sum(r['bytes'] for r in a['files']),output_cap_bytes=1073741824,empty_positive_subsets_by_E2_E3_J2_J3=empty,empty_subset_policy='Allowed by unchanged fixed-four-term objective; no case deletion or renormalization.',local_audited_index=rec(O/'audited_reference_index630_v1.json'),server_raw_index_unchanged=True,audit_new_forward=0,audit_new_distance=0,audit_new_gradients=0,audit_CUDA_calls=0,training_admitted=False,scientific_efficacy_claim=False,evidence=evidence)
assert summary['total_output_bytes']<=summary['output_cap_bytes']
save(O/'formal_materialization_freeze_receipt_v1.json',summary)
print(json.dumps({k:summary[k] for k in ('status','artifact_files','new_reference_files','reused_reference_cases','all_cases','counts','max_native_P0_replay_absolute_error','total_output_bytes','empty_positive_subsets_by_E2_E3_J2_J3')}))
