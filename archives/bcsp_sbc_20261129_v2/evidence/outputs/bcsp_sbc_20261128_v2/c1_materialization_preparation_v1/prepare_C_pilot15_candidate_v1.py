"""Local candidate after C315 label replay; not an execution authorization or server claim."""
from pathlib import Path,PurePosixPath
import copy,hashlib,json

D=Path(__file__).resolve().parent;BASE=D.parent;P=BASE.parents[1]
def load(p):return json.loads(Path(p).read_bytes())
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (D/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
completion=load(D/'label_replay_v1/completion_v1.json');assert completion['status']=='C315_INDEPENDENT_LABEL_REPLAY_COMPLETE_PASS' and completion['cases']==315
labels=load(D/'label_replay_v1/C315_label_manifest_v1.json');allrows=labels['cases'];fold=load(P/'outputs/cranial_bcsp_geov1_20261024/consolidated_binding_v1/fold_binding.json')['folds']['C']
assert [r['case_id'] for r in allrows]==fold['train_case_ids']
cpu=load(D/'pilot15_CPU_validation_v1/CPU_receipt_v1.json');assert cpu['passed']==3 and all(r['status']=='PASS' for r in cpu['checks'])
constructorcpu=load(D/'constructor_cpu_regression_v1/CPU_receipt_v1.json');assert len(constructorcpu['checks'])==7 and all(r['status']=='PASS' for r in constructorcpu['checks'])
nativeq=load(BASE/'native_nrhbs525_preparation_v1/identity_rebinding_vtsubp_v1/SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json')
qC=load(P/'outputs/bcsp_oasg_20261124_v1/p6_a_c_v1/OASG_A_C_training_execution_request_v1.json')
mother=load(BASE/'c1_p0a_local_readonly_v1/C1_mother_metadata_v1.json');decision=BASE/'deployment_ns128_preparation_v1/deployment_gate_decision_v1.json';assert load(decision)['status']=='D1_PASS_CONDITIONAL_REPLICATION'
types=('bilateral','frontoorbital','parietotemporal','random_1','random_2');selected=[];used=set()
for t in types:
 group=[]
 for r in allrows:
  if r['case_id'].endswith('__'+t) and r['source_id'] not in used:group.append(r);used.add(r['source_id'])
  if len(group)==3:break
 assert len(group)==3;selected+=group
assert len(selected)==15 and len(used)==15
root=PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1');out='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v1'
parent=copy.deepcopy(nativeq['parent']);parent['implementation']['oasg_entry']=qC['implementation']['oasg_entry'];parent['module_names']['oasg_entry']='sbc_C1_oasg_entry_foldc_v1';parent['data_root']='/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1'
resources=dict(nativeq['resources'],wall_seconds=1800);parent.update(output=out,resources=resources)
for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):parent['environment'][k]=out+'/'+k
bindings=dict(native=nativeq['bindings']['native'],fc=nativeq['bindings']['capture'],launcher=nativeq['bindings']['launcher'],stats=load(BASE/'p0b_pilot15_preparation_v1/constructor_request_v2/SBC_P0b_pilot15_execution_request_mt93wz_v2.json')['bindings']['stats'])
sources=dict(worker=rec(D/'sbc_C_pilot15_entry_v1.py'),prefix=rec(D/'sbc_C_constructor_adapter_v1.py'))
for k,r in sources.items():bindings[k]=dict(r,path=str(root/Path(r['path']).name))
cases=[];label_sources=[]
for r in selected:
 proof=load(r['proof']['path']);point=Path(r['point']['path'])
 import numpy as np
 with np.load(point,allow_pickle=False) as z:x=z['partial']
 assert rec(point)==r['point']
 label_sources.append(r['labels']);cases.append(dict(case_id=r['case_id'],source_id=r['source_id'],point=dict(r['point'],path=str(PurePosixPath(parent['data_root'])/'points'/point.name)),labels=dict(r['labels'],path=str(root/'labels'/Path(r['labels']['path']).name)),target_sha256=r['target_sha256'],partial_sha256=hashlib.sha256(x.tobytes()).hexdigest(),labels_array_sha256=r['labels_array_sha256'],center=r['normalization']['center'],scale=r['normalization']['scale']))
scope=dict(status='C1_PILOT15_LIST_FROZEN_BEFORE_C_PREDICTION',fold='C',case_ids=[r['case_id'] for r in cases],cases=cases,selection='Original five defect types in fixed order; first three canonical caseIDs with not-yet-used source per type; no developer output used',canonical_train_cases=fold['train_case_ids'],training_labels_manifest=rec(D/'label_replay_v1/C315_label_manifest_v1.json'),mother=mother['checkpoint'],mother_full_state_map_sha256=mother['state_map_sha256'],call_budget=dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0),remaining300_not_authorized=True)
save('C1_pilot15_scope_v1.json',scope);sources['scope']=rec(D/'C1_pilot15_scope_v1.json');bindings['scope']=dict(sources['scope'],path=str(root/'C1_pilot15_scope_v1.json'))
# Model/static/runtime closure from validated Native525, excluding D-only point/weights.
refs={}
def add(r):
 assert r['path'] not in refs or refs[r['path']]==r;refs[r['path']]=r
excluded={r['path'] for r in load(BASE/'native_nrhbs525_preparation_v1/identity_rebinding_vtsubp_v1/SBC_NRHBS_D_native525_scope_v3.json')['checkpoints'].values()}|{nativeq['parent']['implementation']['oasg_entry']['path']}
for r in nativeq['reused_assets']:
 if '/points/' not in r['path'] and r['path'] not in excluded:add(r)
add(parent['implementation']['oasg_entry']);add(bindings['stats']);add(mother['historical_remote_checkpoint'])
for r in cases:add(r['point'])
q=dict(schema='bcsp-sbc-C1-pilot15-v1',status='LOCAL_CANDIDATE_PENDING_READINESS_AND_FINAL_P3_NOT_EXECUTABLE',execution_authorized=False,fold='C',mother_seed=2026112101,head_seed=2026112402,refinement_seed=2026112807,identity=copy.deepcopy(nativeq['identity']),resources=resources,parent=parent,output=out,install_root=str(root),control_paths=[str(root/n) for n in ('SBC_C1_pilot15_execution_request_vtsubp_v1.json','C1_pilot15_authorization_v1.json','C1_pilot15_runtime_v1.json')],checkpoint=mother['historical_remote_checkpoint'],mother_full_state_map_sha256=mother['state_map_sha256'],bindings=bindings,reused_assets=[refs[k] for k in sorted(refs)],cases=cases,counts=scope['call_budget'],support_gate=dict(per_region_active_rows_min=32,per_region_active_fraction_min=.1,per_region_distinct_parent_groups_min=16,pilot_pass_cases_min=12,TV_gate=False),evidence=dict(prior_D1_decision=rec(decision),C315_labels=rec(D/'label_replay_v1/completion_v1.json'),C_label_manifest=rec(D/'label_replay_v1/C315_label_manifest_v1.json'),pilot_scope=rec(D/'C1_pilot15_scope_v1.json'),constructor_CPU=rec(D/'constructor_cpu_regression_v1/CPU_receipt_v1.json'),pilot_CPU=rec(D/'pilot15_CPU_validation_v1/CPU_receipt_v1.json'),full315_CPU=rec(D/'cache315_CPU_validation_v1/CPU_receipt_v1.json')),boundary=dict(training=False,development=False,BNCal=False,retry=False,resume=False,extra_cases=False,changed_band=False,changed_lambda=False),remaining300_authorized=False,training_authorized=False,qualification='C-specific original constructor and CPU contracts pass; real C Mamba/CUDA,FC replay equality and support not yet measured; previous D CUDA evidence is not new C admission.',deadline_UTC='2026-11-30T15:59:00+00:00')
save('C1_pilot15_local_candidate_v1.json',q);save('C1_pilot15_payload_sources_v1.json',dict(sources=sources,labels=label_sources,new_files_with_request=19,new_directories=2))
save('C1_cache_request_preparation_receipt_v1.json',dict(status='C1_PILOT15_LOCAL_CANDIDATE_READY_FOR_SEPARATE_READONLY_SERVER_BINDING',candidate=rec(D/'C1_pilot15_local_candidate_v1.json'),cases=15,counts=q['counts'],reused_asset_count=len(refs),new_files_with_request=19,new_directories=2,server_readiness_checked=False,final_request_frozen=False,execution_authorized=False,remaining300_authorized=False,training_authorized=False,new_model_calls=0))
print(json.dumps(dict(status='C1_PILOT15_LOCAL_CANDIDATE_PREPARED_NOT_EXECUTABLE',cases=15,counts=q['counts'],reused_assets=len(refs),new_files_with_request=19)))
