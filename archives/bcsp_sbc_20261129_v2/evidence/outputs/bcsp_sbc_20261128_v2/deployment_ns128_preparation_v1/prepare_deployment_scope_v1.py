"""Local ten-case lock and dependency closure; no server/model operations."""
from pathlib import Path,PurePosixPath
import hashlib,importlib.util,json,copy
import numpy as np
D=Path(__file__).resolve().parent;BASE=D.parent;P=BASE.parents[1]
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (D/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
def load(p):return json.loads(Path(p).read_bytes())
n=BASE/'native_nrhbs525_preparation_v1/identity_rebinding_vtsubp_v1';old=load(n/'SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json');s=load(n/'SBC_NRHBS_D_native525_scope_v3.json')
decision=BASE/'cpu_scoring_nrhbs525_preparation_v1/D1_preregistered_decision_v1/SBC_D1_preregistered_gate_decision_v1.json';dec=load(decision)
assert dec['status']=='DEPLOYMENT_HOLD' and dec['all_G2_to_G6_comparisons_pass'] and not dec['failed_geometric_criteria']
pilotpath=BASE/'p0b_pilot15_preparation_v1/pilot15_scope_v1.json';pilot=load(pilotpath)
types=['bilateral','frontoorbital','parietotemporal','random_1','random_2']
ids=sorted(c for defect in types for c in sorted(c for c in pilot['case_ids'] if c.split('__')[-1]==defect)[:2]);assert len(ids)==len(set(ids))==10
mp=P/'outputs/cranial_bcsp_geov1_20261024/real_data_qc_v1/manifest_8192.jsonl';assert rec(mp)['sha256']==old['parent']['point_manifest']['sha256'];manifest={r['case_id']:r for r in map(json.loads,mp.read_bytes().splitlines())}
rows=[];local=[]
for cid in ids:
 original=next(c for c in pilot['cases'] if c['case_id']==cid);point=Path(original['point']['path']);assert rec(point)==original['point'];r=manifest[cid]
 with np.load(point,allow_pickle=False) as z:partial=z['partial'].copy()
 assert partial.dtype==np.float32 and partial.shape==(8192,3) and np.isfinite(partial).all()
 rows.append(dict(case_id=cid,source_id=r['source_id'],input=dict(path=str(PurePosixPath(old['parent']['data_root'])/r['point_path']),bytes=point.stat().st_size,sha256=r['sha256']),partial_array_sha256=hashlib.sha256(partial.tobytes()).hexdigest(),normalization=r['normalization'],n_input=8192))
 local.append(original['point'])
assert len({r['source_id'] for r in rows})==10 and not set(ids)&set(s['case_ids'])
spec=importlib.util.spec_from_file_location('timing_core',D/'sbc_deployment_core_v1.py');core=importlib.util.module_from_spec(spec);spec.loader.exec_module(core)
scope={k:copy.deepcopy(s[k]) for k in ('donor_seed','head_seed','refinement_seed','full_state_map_sha256','training_request_sha256','training_counts')}
scope.update(status='TEN_TRAINING_CASES_AND128_CALLS_LOCKED_NO_EXECUTION',arms=['N','S'],fold='D',case_ids=ids,inputs=rows,checkpoints={a:s['checkpoints'][a] for a in ('N','S')},counts=core.COUNTS,schedule=core.schedule(ids),selection=dict(rule='First two canonical IDs of each defect type within the previously frozen15-case training pilot; then global canonical ordering. No development outcome or timing used.',previous_pilot=rec(pilotpath),ten_distinct_training_sources=True),timing_definition=dict(cold='Models already loaded; CPU contiguous FP32 input-to-GPU transfer plus complete native model call, synchronized wall clock',hot='Input transferred toGPU before synchronized timer; complete native model call',cold_is_not_process_startup=True,input_pinned=False,features_cached=False,model_residency='Two frozen CPU models; one at a time onGPU. Fixed12 paired blocks. Model transfers/loads and output validation excluded and recorded separately.',block_order='Path cold then hot; three repeats; N/S block order alternates with path/repeat parity',hooks_inside_timed_region=False,samples_per_path_arm=30,percentile='numpy.percentile default linear on all30 unfiltered samples',memory='Per-call reset peak; allocated/reserved recorded before validation. Sampled SMI separately labelled.',sampled_SMI_interval_seconds=2),thresholds=dict(P50_ratio_max=1.10,P95_ratio_max=1.15,peak_allocated_extra_MiB_max=16),original_training_to_inference_same_GPU_criterion_met=False,cross_device_deviation_retained=True)
root='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_deployment128_20261129_v1';output='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_NS_deployment128_vtsubp_v1'
parent=copy.deepcopy(old['parent']);resources=dict(old['resources'],wall_seconds=900);parent.update(output=output,resources=resources)
for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):parent['environment'][k]=output+'/'+k
bindings={k:old['bindings'][k] for k in ('native','constructor','capture','launcher')};bindings['native525']=old['bindings']['worker']
sources=dict(core=rec(D/'sbc_deployment_core_v1.py'),worker=rec(D/'sbc_deployment_worker_v1.py'))
save('SBC_NS_deployment128_scope_v1.json',scope);sources['scope']=rec(D/'SBC_NS_deployment128_scope_v1.json')
for k,r in sources.items():bindings[k]=dict(r,path=str(PurePosixPath(root)/Path(r['path']).name))
refs={}
def add(r):
 assert r['path'] not in refs or refs[r['path']]==r;refs[r['path']]=r
for r in old['reused_assets']:
 if '/points/' not in r['path'] and r['path'] not in {v['path'] for v in s['checkpoints'].values()}:add(r)
for r in list(scope['checkpoints'].values())+[v['input'] for v in rows]+[bindings['native525']]:add(r)
candidate=dict(schema='bcsp-sbc-deployment128-v1',status='LOCAL_CANDIDATE_PENDING_CPU_P3_READINESS_NOT_EXECUTABLE',execution_authorized=False,arms=['N','S'],counts=core.COUNTS,parent=parent,identity=copy.deepcopy(old['identity']),resources=resources,bindings=bindings,reused_assets=[refs[k] for k in sorted(refs)],install_root=root,output=output,control_paths=[root+'/'+n for n in ('SBC_NS_deployment128_execution_request_vtsubp_v1.json','deployment128_authorization_v1.json','deployment128_runtime_v1.json')],evidence=dict(decision=rec(decision),original_plan=dec['protocol'],prediction_freeze=dec['G0']['evidence']['prediction_freeze'],P1=dec['G0']['evidence']['P1'],training_matrix=dec['G0']['evidence']['training_matrix'],device_deviation=rec(n/'accepted_cross_device_protocol_amendment_v1.json')),hard_deadline_UTC='2026-11-30T15:59:00+00:00',boundary=dict(retry=False,resume=False,loss=False,backward=False,optimizer=False,scoring=False,GT_labels_A1_A2_access=False,extra_FC_replay=False,new_CUDA_preflight=False),original_training_to_inference_same_GPU_criterion_met=False,expected_outputs=['started.json','events.jsonl','measurements.jsonl','resources.jsonl','model_state_fingerprints.json','timing_summary.json','completion.json'],disclosures=['128 calls includes8 warmups plus120 measurements, no additional model forward','Original128-call count, numerical model and timing/peak gates unchanged','Accepted cross-device deviation and original P1 calibration amendment remain disclosed','Historical native model already frozen; no repeatedGPU admission performed or claimed','Ten exactIDs are a deterministic refinement of the prior15 fixed training cases; no developer-score or latency-based selection','Model/context/load times are outside native timing and reported separately; cold path is not cold process startup','SMI samples are outside timed regions, not a guaranteed instantaneous hardware peak'])
save('deployment128_local_candidate_v1.json',candidate);save('deployment128_payload_sources_v1.json',sources)
save('local_scope_preparation_receipt_v1.json',dict(status='TEN_TRAINING_CASES_SCOPE_AND_DEPENDENCY_CLOSURE_LOCKED',case_ids=ids,counts=core.COUNTS,local_input_records=local,reused_assets=len(refs),new_files_with_final_request=4,model_calls=0,server_operations=0))
print(json.dumps(dict(status='DEPLOYMENT_SCOPE_PREPARED_NOT_EXECUTABLE',case_ids=ids,reused_assets=len(refs),counts=core.COUNTS)))
