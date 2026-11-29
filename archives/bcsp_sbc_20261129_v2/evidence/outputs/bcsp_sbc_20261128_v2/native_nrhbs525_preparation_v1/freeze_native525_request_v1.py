"""Final Native525 P3/request freeze; no installation or model execution."""
from pathlib import Path
import ast,hashlib,importlib.util,json
HERE=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
 q=load(HERE/'Native525_local_candidate_v1.json');cpu=load(HERE/'CPU_validation_v3/receipt_v1.json');ready=load(HERE/'final_server_readonly_mt93wz_v1/readiness_receipt_v1.json')
 assert cpu['status']=='NATIVE525_CPU_CONTRACT_PASS_TOY_ONLY_NOT_GPU_OR_PERFORMANCE_PASS' and len(cpu['checks'])==6 and all(r['status']=='PASS' for r in cpu['checks']) and not cpu['CUDA_initialized'] and cpu['real_model_forwards']==cpu['real_checkpoint_loads']==cpu['parameter_updates']==0
 for r in cpu['sources']:assert rec(Path(r['path']))==r
 assert ready['status']=='NATIVE525_168_FROZEN_FILES_AND_FINAL_TARGETS_READONLY_PASS' and ready['identity']==q['identity'] and ready['reused_files_hashed']==168
 refs=load(HERE/'final_server_readonly_mt93wz_v1/verified168_manifest_v1.json');assert refs=={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in q['reused_assets']}
 assert hashlib.sha256(json.dumps(refs,sort_keys=True,separators=(',',':')).encode()).hexdigest()==ready['manifest_sha256']
 sources=load(HERE/'Native525_future_payload_sources_v1.json')['sources']
 for k,r in sources.items():assert rec(Path(r['path']))==r and all(q['bindings'][k][v]==r[v] for v in ('bytes','sha256'))
 spec=importlib.util.spec_from_file_location('Native525_P3',HERE/'sbc_native525_v1.py');worker=importlib.util.module_from_spec(spec);spec.loader.exec_module(worker)
 scope=load(HERE/'SBC_NRHBS_D_native525_scope_v2.json');matrix=load(HERE/'D1_four_arm_training_matrix_freeze_receipt_v1.json')
 frozen=Path('outputs/cranial_bcsp_scq_foldC_training_preparation_20261113_v1/candidate_payload')
 worker.validate_scope(scope,load(frozen/'fold_binding.json'),[json.loads(l) for l in (frozen/'manifest_8192.jsonl').read_text().splitlines()]);worker.validate_matrix(scope,matrix)
 assert q['counts']==worker.COUNTS and q['arms']==list(worker.ARMS) and len(scope['schedule'])==525
 assert scope['schedule']==[dict(index=i*105+j+1,arm=a,case_id=c) for i,a in enumerate(worker.ARMS) for j,c in enumerate(scope['case_ids'])]
 for arm,row in matrix['arms'].items():assert rec(Path(row['audit']['path']))==row['audit']
 launcher=HERE.parent/'p1_calibration_preparation_v1/sbc_p1_launcher_v1.py';assert all(rec(launcher)[k]==q['bindings']['launcher'][k] for k in ('bytes','sha256'))
 src=(HERE/'sbc_native525_v1.py').read_text();tree=ast.parse(src);assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('backward','step','replay_fc') for n in ast.walk(tree))
 assert src.index("thread.join(20);need(not thread.is_alive()")<src.index('archive=pack(out,saved)')
 assert scope['checkpoints']['N']==load(HERE.parent/'d1_s_d_preparation_v1/SBC_S_D_FC780_execution_request_mt93wz_v1.json')['checkpoint']
 q['evidence']['final_current_readiness']=rec(HERE/'final_server_readonly_mt93wz_v1/readiness_receipt_v1.json')
 save('Native525_P3_review_v1.json',dict(status='NATIVE525_ENTRY_CPU_AND_FROZEN_MATRIX_REVIEW_PASS',CPU=q['evidence']['CPU'],worker=q['bindings']['worker'],scope=q['bindings']['scope'],matrix=q['bindings']['matrix'],current_readiness=q['evidence']['final_current_readiness'],
  checks=dict(actual_N_original_donor_and_four_FC780_arms_bound=True,all_five_actual_checkpoint_files_hashed=True,all_four_training_audits_and_matrix_verified=True,
   same_native_model_constructor_seeds_and39907012_parameters=True,full_tensor_map_hashes_and_non_FC_merge_bound=True,strict_FC780_metadata_for_RHBS=True,
   exact105case_21source_development_split=True,actual105_partial_input_paths_and_frames_hash_verified=True,partial_only_array_access_spy_pass=True,
   no_GT_EJ_training_cache_in_forward_data_boundary=True,five_by105_order_and526th_call_rejection=True,actual_FC_input_object_byte_hash_and_shape_hooks_CPU_verified=True,
   actual22module36SSM_call_observer_contract_CPU_verified=True,no_MultiheadAttention_calls_observed_in_toy_contract=True,Native_parent_major256x32_slots_verified=True,
   parameter_buffer_mode_and_RNG_snapshots_per_arm=True,no_backward_optimizer_loss_or_FC_replay_calls=True,no_warmup_or_extra_model_calls=True,
   monitor_stopped_before_archiving=True,exact530_archive_member_contract_CPU_verified=True,unchanged_generic_single_attempt_launcher_verified=True,
   all168_prediction_dependencies_weights_inputs_fresh_hash_verified=True,same_device_resources_and_new_targets_readonly_verified=True),
  disclosures=q['disclosures']+['CPU actual construct/load function was exercised with tiny tensor dictionaries and a constructor stub;the full real model/checkpoint was not run by this CPU suite.',
   'FC/SSM observer CPU test uses a toy22-module graph with36 hook invocations;it is not a fresh actual CUDA/Mamba result. Actual Native inference validates those counts in each authorized forward.',
   'Native data files are existing complete NPZ containers;only partial is decoded into the model. Container SHA256 may cover other arrays;that does not authorize reading GT payloads.',
   'The resource snapshot is not a reservation. Recheck168 frozen assets,new targets,remaining whole-matrix time/storage and device before separately authorized installation/execution.',
   'N historical and cross-arm coarse numerical/score identity checks remain mandatory after prediction freeze;no threshold changes are authorized.'],
  model_calls=0,CUDA_calls=0,parameter_updates=0,server_writes=0,execution_authorized=False))
 q['evidence']['P3']=rec(HERE/'Native525_P3_review_v1.json');q['status']='AWAITING_EXPLICIT_USER_AUTHORIZATION';q['execution_authorized']=False
 name='SBC_NRHBS_D_native525_execution_request_mt93wz_v1.json';save(name,q);record=rec(HERE/name)
 save('Native525_final_payload_sources_v1.json',dict(request=record,sources=sources,new_install_files=4,reused_files=168,transport_created=False))
 save('Native525_final_request_freeze_receipt_v1.json',dict(status='SBC_NATIVE525_PENDING_REQUEST_FROZEN_NO_PREDICTION',request=record,arms=q['arms'],cases_per_arm=105,counts=q['counts'],CPU_checks=6,
  P3=q['evidence']['P3'],current_readiness=q['evidence']['final_current_readiness'],input_root=scope['input_root'],new_install_files_with_request=4,reused_assets=168,
  archive_members_expected=530,training_authorized=False,prediction_authorized=False,prediction_started=False,server_installations=0,GPU_preflight_repeated=False,
  remaining='Freeze four-file minimal transport and no-overwrite mapping. Upload verification,installation and unique525-call execution remain staged;no execution controls have been created.'))
 paths=[HERE/n for n in (name,'Native525_final_payload_sources_v1.json','Native525_final_request_freeze_receipt_v1.json','Native525_P3_review_v1.json','SBC_NRHBS_D_native525_entry_compatibility_v1.json')]
 paths += [Path(v['path']) for v in sources.values()]+[launcher,HERE/'CPU_validation_v3/receipt_v1.json',HERE/'CPU_validation_v1/receipt_v1.json',HERE/'CPU_validation_v2/receipt_v1.json']
 paths += sorted((HERE/'server_readonly_mt93wz_v1').glob('*.json'))+sorted((HERE/'final_server_readonly_mt93wz_v1').glob('*.json'))
 save('Native525_request_evidence_sha256_index_v1.json',dict(files=[rec(p) for p in paths],self_included=False))
 for r in load(HERE/'Native525_request_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 print(json.dumps(dict(status='NATIVE525_FINAL_PENDING_REQUEST_FROZEN',request_sha256=record['sha256'],bytes=record['bytes'],CPU_checks=6,reused_assets=168,new_install_files=4,prediction_started=False)))
if __name__=='__main__':main()
