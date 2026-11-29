"""Final C Native525 P3/request freeze; no server operations."""
from pathlib import Path
import ast,hashlib,importlib.util,json
HERE=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
 q=load(HERE/'C1_Native525_local_candidate_v2.json');cpu=load(HERE/'CPU_validation_v2/receipt_v1.json');ready=load(HERE/'server_readonly_vtsubp_v2/readiness_receipt_v1.json')
 assert cpu['status']=='NATIVE525_CPU_CONTRACT_PASS_TOY_ONLY_NOT_GPU_OR_PERFORMANCE_PASS' and len(cpu['checks'])==6 and all(r['status']=='PASS' for r in cpu['checks'])
 assert cpu['real_model_forwards']==cpu['real_checkpoint_loads']==cpu['parameter_updates']==0 and not cpu['CUDA_initialized']
 for r in cpu['sources']:assert rec(Path(r['path']))==r
 assert ready['status']=='NATIVE525_168_FROZEN_FILES_AND_FINAL_TARGETS_READONLY_PASS' and ready['identity']==q['identity'] and ready['reused_files_hashed']==168
 refs=load(HERE/'server_readonly_vtsubp_v2/verified168_manifest_v1.json');assert refs=={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in q['reused_assets']}
 assert hashlib.sha256(json.dumps(refs,sort_keys=True,separators=(',',':')).encode()).hexdigest()==ready['manifest_sha256']
 sources=load(HERE/'C1_Native525_payload_sources_v2.json')['sources']
 for k,r in sources.items():assert rec(Path(r['path']))==r and all(q['bindings'][k][v]==r[v] for v in ('bytes','sha256'))
 spec=importlib.util.spec_from_file_location('C525_P3',HERE/'sbc_C_native525_v1.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
 scope=load(HERE/'SBC_NRHBS_C_native525_scope_v2.json');matrix=load(HERE/'C1_four_arm_training_matrix_freeze_receipt_v1.json');frozen=Path('outputs/cranial_bcsp_scq_foldC_training_preparation_20261113_v1/candidate_payload')
 w.validate_scope(scope,load(frozen/'fold_binding.json'),[json.loads(l) for l in (frozen/'manifest_8192.jsonl').read_text().splitlines()]);w.validate_matrix(scope,matrix)
 assert q['counts']==w.COUNTS and q['arms']==list(w.ARMS) and scope['schedule']==[dict(index=i*105+j+1,arm=a,case_id=c) for i,a in enumerate(w.ARMS) for j,c in enumerate(scope['case_ids'])]
 for arm,row in matrix['arms'].items():assert rec(Path(row['audit']['path']))==row['audit']
 for r in [matrix['pairing'],scope['historical_N_reference']]:assert rec(Path(r['path']))==r
 ctor=HERE.parent/'c1_materialization_preparation_v1/sbc_C_constructor_adapter_v1.py';launcher=HERE.parent/'p1_calibration_preparation_v1/sbc_p1_launcher_v1.py'
 for k,p in [('constructor',ctor),('launcher',launcher)]:assert all(rec(p)[x]==q['bindings'][k][x] for x in ('bytes','sha256'))
 tree=ast.parse(ctor.read_bytes());assert any(isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SEED' for t in n.targets) and ast.literal_eval(n.value)==2026112101 for n in tree.body)
 src=(HERE/'sbc_C_native525_v1.py').read_text(encoding='utf-8');tree=ast.parse(src)
 assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('backward','step','replay_fc') for n in ast.walk(tree))
 assert src.index('thread.join(20);need(not thread.is_alive()')<src.index('archive=pack(out,saved)')
 assert "['folds']['C']" in src and "ck.get('fold')=='C'" in src and '2026112102' not in src and '_D__' not in src
 assert q['schema']=='bcsp-sbc-C-native525-v1' and q['fold']=='C' and q['parent']['data_root']==scope['input_root']
 old=load(HERE/'SBC_NRHBS_C_native525_scope_v1.json')
 for a,b in zip(old['inputs'],scope['inputs']):
  assert {k:v for k,v in a.items() if k!='input'}=={k:v for k,v in b.items() if k!='input'} and all(a['input'][k]==b['input'][k] for k in ('bytes','sha256'))
 init=load(HERE.parent/'c1_training_preparation_v1/C1_shared_initial_state_v1.json')
 assert scope['full_state_map_sha256']['N']==hashlib.sha256(json.dumps(init['model_fingerprint_before_FC_unfreeze']['state'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
 q['evidence'].update(CPU=rec(HERE/'CPU_validation_v2/receipt_v1.json'),current_readiness=rec(HERE/'server_readonly_vtsubp_v2/readiness_receipt_v1.json'),input_root_correction=rec(HERE/'input_root_only_correction_review_v2.json'))
 checks=['four_C_training_audits_and_stepwise_pairing','actual_C_seed2101_constructor_binding','five_checkpoint_identities_and_tensor_maps','C105_case21_source_separation','all168_assets_fresh_hashes','input_root_only_fix','exact525_zero_update_contract','partial_only_read_boundary','strict_load_function_CPU_stubs','FC_input_identity_parent_slots_CPU_fixture','runtime22modules36SSM_call_guard','archive530_members_CPU_fixture','monitor_join_before_archive','no_warmup_loss_extra_FC_or_optimization','unchanged_matrix_budget','fresh_targets_current_idle_GPU']
 save('C1_Native525_P3_review_v1.json',dict(status='C1_NATIVE525_ENTRY_CPU_FROZEN_MATRIX_AND_READINESS_REVIEW_PASS',checks={k:True for k in checks},CPU=q['evidence']['CPU'],readiness=q['evidence']['current_readiness'],sources=sources,disclosures=q['disclosures'],CPU_is_not_CUDA_or_performance_pass=True,server_writes=0,model_calls=0,prediction_authorized=False))
 q['evidence']['P3']=rec(HERE/'C1_Native525_P3_review_v1.json');q['status']='AWAITING_EXPLICIT_USER_AUTHORIZATION';q['execution_authorized']=False
 name='SBC_NRHBS_C_native525_execution_request_vtsubp_v1.json';save(name,q);r=rec(HERE/name)
 with (HERE/(name+'.sha256')).open('x',encoding='ascii') as f:f.write(r['sha256']+'  '+name+'\n')
 save('C1_Native525_final_payload_sources_v1.json',dict(request=r,sources=sources,new_install_files=4,reused_files=168,transport_created=False))
 save('C1_Native525_final_request_freeze_receipt_v1.json',dict(status='C1_NATIVE525_PENDING_REQUEST_FROZEN_NO_INSTALL_NO_EXECUTION',request=r,counts=q['counts'],arms=q['arms'],cases_per_arm=105,sources_per_fold=21,fold='C',input_root=scope['input_root'],CPU_checks=6,P3=q['evidence']['P3'],readiness=q['evidence']['current_readiness'],new_install_files_with_request=4,reused_files=168,expected_archive_members=530,server_writes=0,actual_model_forwards=0,execution_authorized=False,GPU_preflight_repeated=False,next_step='Freeze four-file transport and no-overwrite mapping;upload verification,installation and exact-hash single execution remain staged.'))
 paths=[p for p in HERE.rglob('*') if p.is_file() and p.suffix in ('.json','.py','.sha256')]
 paths += [Path(x['audit']['path']) for x in matrix['arms'].values()]+[Path(matrix['pairing']['path']),Path(scope['historical_N_reference']['path']),ctor,launcher]
 save('C1_Native525_request_evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(set(paths))],self_included=False))
 for x in load(HERE/'C1_Native525_request_evidence_sha256_index_v1.json')['files']:assert rec(Path(x['path']))==x
 print(json.dumps(dict(status='C1_NATIVE525_PENDING_REQUEST_FROZEN',request_sha256=r['sha256'],bytes=r['bytes'],CPU_checks=6,reused_files=168,new_files=4,installations=0,forwards=0)))
if __name__=='__main__':main()
