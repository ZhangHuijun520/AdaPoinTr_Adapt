"""Freeze exact550-input reference request after local contracts and readonly readiness."""
from pathlib import Path
import ast,hashlib,importlib.util,json
R=Path(__file__).resolve().parent.parent;B=R/'outputs/bcsp_ncp_p0_20261130_v2';T=B/'training_preparation_v1';O=T/'reference550_materialization_preparation_v1';F=O/'pending_request_v1'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
def loadmodule(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
cpu_path=T/'reference550_CPU_receipt_v3.json';cpu=json.loads(cpu_path.read_bytes());assert cpu['status']=='PASS' and cpu['tests']==7
mp=O/'NCP_reference550_full630_binding_manifest_v1.json';m=json.loads(mp.read_bytes());inputs=json.loads((O/'local_input550_payload_index_v1.json').read_bytes());assert len(inputs['files'])==550
core=loadmodule('ncp_ref_scope_validation_core',T/'ncp_reference550_core_v1.py');entry=loadmodule('ncp_ref_scope_validation_entry',T/'ncp_reference550_entry_v1.py');entry.validate_manifest(m,core)
readiness_path=O/'server_readonly_v1/readiness_receipt_v1.json';ready=json.loads(readiness_path.read_bytes());assert ready['status']=='PASS_READONLY_REFERENCE550_PREPARATION' and len(ready['reused_assets'])==115
old=json.loads((B/'p1_cuda_preparation_v1/frozen_request_o1g2ql_v1/NCP_P1_CUDA_execution_request_o1g2ql_v1.json').read_bytes());storage=json.loads((T/'staged_archive_peak_storage_plan_v1.json').read_bytes());assert ready['free_disk_bytes']>=storage['required_staged_start_free_bytes']
root=inputs['server_install_root'];assert root in ready['absent_targets'];F.mkdir(exist_ok=False);payload=list(inputs['files'])
for r in payload:
 p=Path(r['local']);v=rec(p);assert (v['bytes'],v['sha256'])==(r['bytes'],r['sha256'])
def mapped(p):
 r=rec(p);r['path']=root+'/'+p.name;payload.append(dict(local=str(p),remote=r['path'],bytes=r['bytes'],sha256=r['sha256']));return r
sources={k:old['sources'][k] for k in ('runtime','binding','legacy','chamfer','mlp','head')};sources.update(core=mapped(T/'ncp_reference550_core_v1.py'),entry=mapped(T/'ncp_reference550_entry_v1.py'));manifest=mapped(mp)
outputs=['reference_index630.json','batch_events70.json','resources.json','restoration.json','watchdog_failure.json','failure.json','completion.json']+[f+'_'+cid+'_native_reference.npz' for f,fold in m['folds'].items() for cid in fold['canonical_ids'] if cid not in fold['reused_references']]
assert len(outputs)==len(set(outputs))==557
dependencies=old['dependencies']+inputs['reused80_inputs'];assert len(dependencies)==97
q=dict(schema='NCP_REFERENCE550_FROZEN_N_CPU_CHECKED_CUDA_MATERIALIZATION_V1',status='FROZEN_PENDING_SEPARATE_INSTALLATION_AND_EXECUTION',execution_authorized=False,
 request_path=root+'/NCP_reference550_execution_request_v1.json',authorization_path=root+'/NCP_reference550_authorization_once_v1.json',identity=old['identity'],site_packages=old['site_packages'],environment=old['environment'],environment_readonly_roots=old['environment_readonly_roots'],
 sources=sources,dependencies=dependencies,manifest=manifest,output='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/NCP_reference550_o1g2ql_20261130_v1',output_files=outputs,
 counts=core.LIMITS,scientific_calls=dict(full_Native_forward=0,loss_graphs=0,autograd_grad=0,backward=0,optimizer_step=0),
 resources=dict(wall_seconds=1800,CPU_threads=2,rss_bytes=8589934592,output_bytes=1073741824,minimum_disk_bytes=4294967296,torch_peak_bytes=21474836480,device_used_MiB=22000,idle_used_MiB=256,minimum_start_free_MiB=20480,smi_timeout_seconds=8,monitor_interval_seconds=2),
 staged_storage=dict(required_staged_start_free_bytes=storage['required_staged_start_free_bytes'],plan=rec(T/'staged_archive_peak_storage_plan_v1.json'),components_bytes=storage['components_bytes'],future_cleanup_authorized=False,fold_handoff='formal local backup verification and separate exact-list cleanup authorization before moving C output allowance to D'),
 deadline_epoch=old['deadline_epoch'],deadline_Beijing='2026-12-02 23:59',
 scope=dict(folds=['C','D'],training_cases_per_fold=315,reused_cases_per_fold=40,new_cases_per_fold=275,reference80_files=10,new_case_files=550,FC_batches_per_fold=35,full_Native_forward=0,teacher='exact original native N FC class and frozen per-fold FC bytes; no gradient/eval/FP32/no AMP/no TF32',distance='original frozen Chamfer bridge pair(P_N,G), valid cases only',padding='physical8; repeat first valid H/Q in final5 slots; crop to3 valid predictions before pair; exclude padding from reference/index/statistics',array_identity='H/Q/G/P0/labels/scale file+array SHA256; original center/scale metadata unchanged',native_P0_replay_gate=1e-6,formal_reference='frozen native G-to-P lengths; E/J and<=2/3mm masks; zero margins; no new lambda or threshold',reuse80='original audited10 batch files+unique slot bindings; rehash, do not regenerate',completion='full630 index remains COMPLETE_PENDING_FORMAL_FREEZE_AUDIT and formal_freeze_pass=False; no training auto-unlock'),
 execution_policy=dict(single_attempt=True,automatic_retry=False,resume=False,stop_on_any_error=True,no_automatic_installation=True,training=False,evaluation=False,BNCal=False,lambda_calibration=False,new_environment_installation=False),
 launch_contract=dict(separate_full_hash_authorization_required=True,exclusive_authorization_file=True,foreground_managed_session_required=True,isolated_interpreter='-I -S -B',fresh_output_is_single_claim=True,revalidate115_reused_assets_and550_new_inputs=True,identity_change_requires_stop=True),
 evidence=dict(CPU=rec(cpu_path),input_freeze=rec(O/'local_input550_freeze_receipt_v1.json'),server_readonly=rec(readiness_path),storage_plan=rec(T/'staged_archive_peak_storage_plan_v1.json'),weighted_graph_audit=rec(B/'p1_cuda_preparation_v1/weighted_graph_preparation_v1/post_CUDA_freeze_audit_v1/formal_weighted_CUDA_freeze_audit_receipt_v1.json')),
 limitations=['Pending request only: no real references generated during preparation.','This generates frozen FC-based training references, not full-Mamba predictions or scientific evaluation.','CPU artificial success is not CUDA materialization success.','No original failures, scientific targets,lambda,20h group budget or calendar deadline changed.','Data restoration/install and CUDA execution separately authorized.','Original32GiB simultaneous-retention planning record remains unchanged; staged18.75GiB plan governs future lifetime scheduling, with separate deletion approval required.'])
qp=F/'NCP_reference550_execution_request_v1.json';save(qp,q);mapped(qp)
assert len(payload)==554 and len({r['remote'] for r in payload})==554
reuse={r['path']:r for r in ready['reused_assets']}
for r in list(sources.values())+dependencies:
 if r['path'] in reuse:assert reuse[r['path']]['sha256']==r['sha256'] and reuse[r['path']]['bytes']==r['bytes']
for f in m['folds'].values():
 for r in [f['N_FC']]+[v['file'] for v in f['reused_references'].values()]:assert reuse[r['path']]['sha256']==r['sha256']
for p in (T/'ncp_reference550_core_v1.py',T/'ncp_reference550_entry_v1.py',T/'verify_reference550_CPU_v1.py'):ast.parse(p.read_bytes())
save(F/'future_payload_sources_v1.json',dict(status='LOCAL_FROZEN_SOURCES_NO_TRANSPORT_YET',files=payload,directories=[root,root+'/inputs550'],reused_assets=ready['reused_assets'],reused_asset_count=115,files_count=554,new_input_files=550))
save(F/'P3_reference550_final_request_freeze_receipt_v1.json',dict(status='CPU_CONTRACT_AND_FRESH_READINESS_PASS_REQUEST_FROZEN_NOT_EXECUTED',request=rec(qp),source_files=[rec(T/n) for n in ('ncp_reference550_core_v1.py','ncp_reference550_entry_v1.py','verify_reference550_CPU_v1.py')],CPU=rec(cpu_path),CPU_tests=7,fresh_readiness=rec(readiness_path),inputs=550,full_manifest_cases=630,reused_references=80,reused_assets=115,new_payload_files=554,new_directories=2,all_new_payload_hashes_rechecked=True,reference_generation_executed=False,training_steps=0,server_writes=0))
print(json.dumps(dict(status='FROZEN_PENDING_AUTHORIZATION',request=rec(qp),new_payload_files=554,new_directories=2,reused_assets=115,counts=q['counts']),ensure_ascii=False))
