"""Bounded C1 local read-only delta audit. No model construction, labels generated or CUDA."""
from pathlib import Path
import ast,datetime,hashlib,json,os
import numpy as np
import torch

D=Path(__file__).resolve().parent;BASE=D.parent;P=BASE.parents[1]
load=lambda p:json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def rec(p):
 p=Path(p);a=p.stat();h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 z=p.stat();assert (a.st_size,a.st_mtime_ns)==(z.st_size,z.st_mtime_ns)
 return dict(path=str(p.resolve()),bytes=a.st_size,sha256=h.hexdigest())
def exact(r):assert rec(r['path'])==r;return Path(r['path'])
def save(n,v):
 with (D/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def astfn(path,name):
 tree=ast.parse(Path(path).read_bytes());return ast.dump(next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)

assert os.environ.get('CUDA_VISIBLE_DEVICES')=='-1' and not torch.cuda.is_initialized()
eligible=BASE/'deployment_ns128_preparation_v1/deployment_gate_decision_v1.json';e=load(eligible)
assert e['status']=='D1_PASS_CONDITIONAL_REPLICATION' and e['all_deployment_numeric_thresholds_pass'] and not e['replication_execution_authorized']
plan=exact(e['original_plan']);prior=D.parent/'d1_training_preparation_v1';common=load(prior/'D1_shared_contract_v1.json');lambdapath=exact(common['lambdas']);lambdas=load(lambdapath)
assert lambdas['coefficients']['lambda_H']['value']==0.028274069723659118 and lambdas['coefficients']['lambda_band']['value']==0.00398726344172444
weights=Path('E:/ResearchBackups/AdaPoinTr/BCSP_OASG/2026-11-25_archive_v1/checkpoints')
stored=load(weights/'checkpoint_verification_v1.json');registered=next(r for r in stored['files'] if r['file']=='OASG_A_C_seed2026112101_epoch99_step3900.pth')
wp=weights/registered['file'];wr=rec(wp);assert (wr['bytes'],wr['sha256'])==(registered['bytes'],registered['sha256']) and wr['sha256']=='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022'
cap=P/'outputs/bcsp_oasg_20261124_v1/p6_a_c_v1/A_C_formal_post_training_pair_freeze_receipt_v1.json';ca=load(cap)
assert ca['status']=='FORMAL_POST_TRAINING_READ_ONLY_FREEZE_AND_PAIRED_AUDIT_PASS' and ca['completion']['checkpoint_sha256']==wr['sha256'] and ca['run']==dict(variant='A',fold='C',seed=2026112101)
ck=torch.load(wp,map_location='cpu',weights_only=True);assert ck['scq_prime_run_identity']==ca['run'] and ck['epoch']==99 and ck['updates']==3900
state=ck['base_model'];assert all(isinstance(v,torch.Tensor) and v.device.type=='cpu' and bool(torch.isfinite(v).all()) for v in state.values())
statehash={k:sha(v.detach().contiguous().numpy().tobytes()) for k,v in state.items()};fc={k:v for k,v in state.items() if k.startswith('decode_head.')}
oldstatic=load(BASE/'p0a_readonly_v1/FC_and_actual_L0_static_contract_v1.json')
assert set(fc)==set(oldstatic['FC']['trainable_state_keys']) and sum(v.numel() for v in fc.values())==442976
for k,v in fc.items():assert list(v.shape)==oldstatic['FC']['trainable_state_keys'][k]['shape'] and str(v.dtype)=='torch.float32'
mother=dict(status='LOCAL_C_MOTHER_SAFE_CPU_INSPECTION_PASS',checkpoint=wr,historical_remote_checkpoint={k:registered[k] for k in ('path','bytes','sha256')},historical_training_audit=rec(cap),identity=ck['scq_prime_run_identity'],epoch=99,updates=3900,whole_model_parameters_from_formal_audit=ca['model_construction']['total_parameters'],state_tensors=len(state),state_map_sha256=sha(json.dumps(statehash,sort_keys=True,separators=(',',':')).encode()),state_tensor_sha256=statehash,FC_keys={k:dict(shape=list(v.shape),dtype=str(v.dtype),sha256=statehash[k]) for k,v in fc.items()},FC_parameters=442976,safe_load_weights_only=True,inspection_device='CPU',model_constructed=False,CUDA_initialized=False)
save('C1_mother_metadata_v1.json',mother);del ck,state,fc
print('C donor hash/identity/FC boundary PASS',flush=True)
qCpath=P/'outputs/bcsp_oasg_20261124_v1/p6_a_c_v1/OASG_A_C_training_execution_request_v1.json';qC=load(qCpath)
foldpath=P/'outputs/cranial_bcsp_geov1_20261024/consolidated_binding_v1/fold_binding.json';foldbinding=load(foldpath);assert rec(foldpath)['sha256']==qC['fold']['sha256']
mp=P/'outputs/cranial_bcsp_geov1_20261024/real_data_qc_v1/manifest_8192.jsonl';assert rec(mp)['sha256']==qC['point_manifest']['sha256'];manifest={r['case_id']:r for r in map(json.loads,mp.read_bytes().splitlines())}
c=foldbinding['folds']['C'];df=foldbinding['folds']['D'];ids=c['train_case_ids'];dev=c['dev_case_ids'];assert len(ids)==len(set(ids))==315 and len(dev)==105 and len(c['train_sources'])==63 and len(c['dev_sources'])==21 and not set(ids)&set(dev) and not set(c['train_sources'])&set(c['dev_sources'])
dlabels=load(BASE/'p0a_readonly_v1/D315_label_point_identity_readonly_v1.json');known={r['case_id']:r for r in dlabels['files']};points=[];available=[];missing=[];raws={}
for cid in ids:
 r=manifest[cid];point=mp.parent/r['point_path'];pr=rec(point);assert pr['sha256']==r['sha256'] and r['normalization_source']=='defective_bbox'
 with np.load(point,allow_pickle=False) as z:g=z['implant'];x=z['partial']
 assert x.shape==g.shape==(8192,3) and x.dtype==g.dtype==np.float32 and np.isfinite(x).all() and np.isfinite(g).all() and sha(g.tobytes())==r['target_array_sha256']
 points.append(dict(case_id=cid,source_id=r['source_id'],point=pr,target_sha256=r['target_array_sha256'],partial_sha256=sha(x.tobytes()),normalization=r['normalization']))
 for k,v in r['raw'].items():raws[v['path']]=dict(v,exists=Path(v['path']).is_file(),hash_rechecked_here=False)
 if cid not in known:missing.append(cid);continue
 k=known[cid];lp=exact(k['labels']);proof=load(exact(k['record']));assert rec(point)==k['point'] and proof['ordered_target_byte_match'] and proof['target_ordered_fp32_sha256']==r['target_array_sha256'] and proof['normalization']==r['normalization']
 with np.load(lp,allow_pickle=False) as z:
  assert set(z.files)=={'labels_G','face_index','face_key','is_fov'};label=z['labels_G'];fi=z['face_index'];fk=z['face_key']
  assert label.dtype==np.uint8 and label.shape==(8192,) and set(np.unique(label))=={0,1} and sha(label.tobytes())==proof['labels_sha256']
  assert fi.shape==(8192,) and fk.shape==(8192,5) and sha(fi.tobytes())==proof['face_index_sha256'] and sha(fk.tobytes())==proof['face_key_sha256']
  assert int((label==0).sum())==k['n_E']>=32 and int((label==1).sum())==k['n_J']>=32
 available.append(dict(case_id=cid,source_id=r['source_id'],labels=k['labels'],record=k['record'],point=pr,n_E=k['n_E'],n_J=k['n_J']))
assert len(points)==315 and len(available)==210 and len(missing)==105 and all(r['exists'] for r in raws.values())
save('C1_training_point_label_inventory_v1.json',dict(status='C315_POINTS_PASS_210_EXISTING_LABEL_BINDINGS_105_NOT_IN_VERIFIED_LABEL_MANIFEST',fold=rec(foldpath),manifest=rec(mp),train_case_ids=ids,development_case_ids=dev,train_sources=c['train_sources'],development_sources=c['dev_sources'],point_records=points,existing_verified_label_candidates=available,not_yet_verified_label_case_ids=missing,ordered_target_rows=315*8192,raw_dependency_records=list(raws.values()),raw_hashes_replayed=False,new_labels_created=0,independent_C315_label_replay_completed=False))
print('C315 point rows PASS; existing authoritative label coverage210/315',flush=True)
# Known SBC caches are tied to the D mother and cannot stand in for C caches.
dassets=load(exact(common['assets']));dinitial=load(exact(common['initial']));assert dinitial['mother']['sha256']=='90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048'
assert len(dassets['cases'])==315 and dinitial['mother']['sha256']!=wr['sha256']
overlap=set(ids)&{r['case_id'] for r in dassets['cases']};assert len(overlap)==210
save('C1_cache_provenance_gap_v1.json',dict(status='C_MOTHER_SPECIFIC_CACHE_COLLECTION_REQUIRED',known_D_cache_manifest=common['assets'],known_D_cache_donor=dinitial['mother'],required_C_cache_donor=wr,known_cache_cases=315,overlap_case_ids=len(overlap),valid_C_caches_in_verified_SBC_manifests=0,required_C_training_caches=315,D_caches_reused=False,other_branches_implicitly_accepted=False,reason='H/Q/P0 depend on complete frozen model weights; identical case IDs and tensor shapes do not establish C-mother provenance. No new C-native cache collection performed.'))
config=exact(oldstatic['loss']['static_config']);assert rec(config)['sha256']==qC['static_config']['sha256'];cfg=load(config)['model'];assert (cfg['fine_coverage_weight'],cfg['fine_local_weight'],cfg['denoise_weight'],cfg['decoder_type'])==(1,0,0,'fc')
source_map={r['key']:r for r in oldstatic['source_bindings']};Centry=P/'outputs/bcsp_oasg_20261124_v1/p6_b_c_v1/bcsp_oasg_entry_foldc_v1.py';matched=[]
for key,r in qC['implementation'].items():
 local=Centry if key=='oasg_entry' else Path(source_map[key]['path'])
 rr=rec(local);assert (rr['bytes'],rr['sha256'])==(r['bytes'],r['sha256']);matched.append(dict(key=key,local=rr,remote=r))
assert astfn(Centry,'_oasg_forward')==astfn(Path(source_map['oasg_entry']['path']),'_oasg_forward')
adapter=BASE/'p0b_pilot15_preparation_v1/sbc_constructor_adapter_v1.py';tree=ast.parse(adapter.read_bytes());seed=next(n.value.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SEED' for t in n.targets));assert seed==2026112102
order=load(exact(common['order']));assert order['seed']==2026112807 and len(order['permutations_20x315'])==20 and len(order['steps'])==780 and all(sorted(v)==list(range(315)) for v in order['permutations_20x315'])
required=dict(status='C1_COMMON_CONTRACT_REQUIREMENTS_IDENTIFIED_NOT_MATERIALIZED_FOR_EXECUTION',fold='C',mother_seed=2026112101,head_seed=2026112402,refinement_seed=2026112807,mother=wr,arms=['R','H','B','S'],N_updates=0,FC_trainable_parameters=442976,FC_parameter_tensors=4,whole_model_parameters=39907012,all_eval=True,FP32=True,AMP=False,TF32=False,augmentation=False,per_arm=dict(updates=780,epochs=20,batch=8,exposures=6240,drops=60),total_four_arms=dict(updates=3120,exposures=24960,drops=240),optimizer=common['optimizer'],loss=oldstatic['loss']['L0'],lambdas_inherit_exact_record=common['lambdas'],lambda_H=lambdas['coefficients']['lambda_H'],lambda_band=lambdas['coefficients']['lambda_band'],new_lambda_calibration_allowed=False,order=dict(seed=2026112807,prior_frozen_index_permutations=common['order'],indices_reuse_permitted_only_after_C_ID_binding=True,C_case_order_materialized=False,do_not_reuse_D_case_ID_steps=True),initial=dict(rule='Strict C mother state inherited, no FC reinitialization. One C-specific initial/RNG evidence shared across all four arms after actual C construction/collection.',D_initial_fingerprint_reusable=False,C_initial_fingerprint_frozen=False),thresholds=dict(primary_J_Cover_at_2_pp={'S_minus_N':2.,'S_minus_R':2.,'S_minus_H':1.,'S_minus_B':1.},improved_sources_min=14,source_count=21,CI95_lower_strictly_positive=True,LOO_min_strictly_positive=True,all_other_G0_G8_from_original_plan=True,source_bootstrap_seed=2026112811,bootstrap_repeats=2000),unchanged_sources=matched,constructor_delta=dict(current_adapter=rec(adapter),current_hardcoded_mother_seed=seed,required_mother_seed=2026112101,original_seeded_parent_supports_both_registered_seeds=True,isolated_C_adapter_and_capture_entry_still_required=True,model_architecture_change_required=False),loss_bridge_source=rec(BASE/'p1_calibration_amendment_v1/bcsp_sbc_loss_pcap_v2.py'),CPU_and_GPU_execution_authorized=False,training_request_created=False)
save('C1_four_arm_common_contract_requirements_v1.json',required)
receipt=dict(status='C1_LOCAL_READONLY_DELTA_COMPLETE_PRETRAINING_NOT_READY',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),eligibility=rec(eligible),original_plan=e['original_plan'],mother_metadata=rec(D/'C1_mother_metadata_v1.json'),mother_sha256=wr['sha256'],fold='C',train_cases=315,train_sources=63,dev_cases=105,dev_sources=21,C_D_training_overlap=210,C_D_dev_overlap=0,all315_input_target_rows_verified=True,known_label_bindings_verified=210,remaining_cases_without_verified_C_label_bindings=105,independent_C315_raw_label_replay_completed=False,raw_dependencies_exist=len(raws),raw_dependency_hashes_rechecked=False,C_mother_specific_frozen_caches_verified=0,required_C_mother_specific_caches=315,source_bindings_verified=len(matched),actual_L0='CD_L1(Q,G)+CD_L1(P,G)',formula_lambda_and_gate_changes=False,common_contract_requirements=rec(D/'C1_four_arm_common_contract_requirements_v1.json'),initial_RNG_order_C_ID_bindings_materialized=False,server_operations=0,model_constructed=False,model_forward_calls=0,CUDA_initialized=False,labels_created=0,training_started=False,open_items=['Independently replay C315 labels including105 cases absent from authoritative D-label manifest; no approximate labeling or case removal','Minimal C-registered-seed constructor/capture adapter and artificial CPU validation; existing D-only adapter cannot be used unchanged','Collect and freeze315 H/Q/P0 caches using exact C mother, verify actual FC consumer, original loss and support/TV on C data; no D-mother cache reuse','Establish one C-specific shared initial/RNG and bind common20x315 index permutations to C IDs; retain existing lambda values without retuning','Before GPU execution separately verify current device, full dependency/data identities, targets and whole-matrix resource/time availability'],limitation='Local preparation only.63-source training overlap and disjoint21-source development partitions do not make these previously exposed development folds an unseen test; no efficacy inferred.')
assert not torch.cuda.is_initialized();save('C1_P0a_local_readonly_delta_receipt_v1.json',receipt)
save('C1_P0a_evidence_sha256_index_v1.json',{p.name:rec(p) for p in sorted(D.iterdir()) if p.is_file()})
print(json.dumps(dict(status=receipt['status'],C_mother_sha256=wr['sha256'],points_verified=315,existing_label_bindings=210,remaining_labels=105,C_caches_verified=0,model_calls=0,server_operations=0)))
