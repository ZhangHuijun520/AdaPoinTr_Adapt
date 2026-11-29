"""Freeze H_C paired pending request and evidence; no remote operation or training."""
from pathlib import Path,PurePosixPath
import copy,hashlib,importlib.util,json
D=Path(__file__).resolve().parent;B=D.parent;R=B/'c1_training_preparation_v1'
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def put(n,v):
 with (D/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 cp=D/'CPU_validation_v1/receipt_v1.json';cpu=load(cp);assert cpu['status']=='H_ENTRY_AND_LABEL_BINDING_CPU_PASS_NOT_GPU_OR_TRAINING_PASS' and len(cpu['checks'])==6 and all(r['status']=='PASS' for r in cpu['checks']) and cpu['CUDA_calls']==0
 for r in cpu['sources']:assert rec(Path(r['path']))==r
 for r in load(R/'post_training_freeze_audit_v1/evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 credential_path=D/'R_C_pairing_freeze_credential_v1.json';assert credential_path.read_bytes()==(R/'post_training_freeze_audit_v1'/credential_path.name).read_bytes();credential=load(credential_path)
 oldpath=R/'SBC_R_C_FC780_execution_request_vtsubp_v1.json';old=load(oldpath);q=copy.deepcopy(old)
 refs={r['path']:r for r in old['reused_assets']}
 def add(r):
  r={k:r[k] for k in ('path','bytes','sha256')}
  if r['path'] in refs:assert refs[r['path']]==r
  refs[r['path']]=r
 for r in old['bindings'].values():add(r)
 add(dict(rec(oldpath),path=old['control_paths'][0]))
 proof=[]
 for p in old['control_paths'][1:]:proof.append(dict(rec(R/'training_execution_attempt_v1'/Path(p).name),path=p))
 for r in load(R/'post_training_freeze_audit_v1/snapshot_after.json')['files']:proof.append(dict(path=old['output']+'/'+r['path'],bytes=r['bytes'],sha256=r['sha256']))
 for r in proof:add(r)
 assert len(refs)==1026
 root=PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_C_FC780_20261129_v1');out='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_H_C_FC780_vtsubp_v1'
 q.update(schema='bcsp-sbc-H-C-FC780-training-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,arm='H',install_root=str(root),output=out,control_paths=[str(root/n) for n in ('SBC_H_C_FC780_execution_request_vtsubp_v1.json','H_C_authorization_v1.json','H_C_runtime_v1.json')],paired_R_request_sha256=credential['request_sha256'],paired_R_checkpoint=credential['final_checkpoint'],reused_assets=sorted(refs.values(),key=lambda r:r['path']))
 q['counts']['autograd_grad']=10
 sources=dict(worker=rec(D/'sbc_H_C_training_entry_v1.py'),R_credential=rec(credential_path))
 for k,r in sources.items():q['bindings'][k]=dict(r,path=str(root/Path(r['path']).name))
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):q['parent']['environment'][k]=out+'/'+k
 q['common_start'].update(active_arm='H',active_coefficient=q['common_start']['lambda_freeze']['coefficients']['lambda_H']['value'])
 q['common_start']['R_coefficient']=0.
 q['readiness']=dict(status='PENDING_FRESH_SERVER_READONLY_REVALIDATION',same_frozen_GPU_required=True,reused_assets_to_rehash=1026,new_targets_and_resources_required=True,GPU_group_window_confirmation_inherited_context='User confirmed four-arm same-GPU window before R_C; not a server reservation or automatic H execution authorization.')
 q['qualification']='H_C CPU contracts pass; fresh server readiness, upload/install/audit and separate exact-hash training authorization remain required. No actual H_C training performed.'
 q['evidence'].update(CPU=rec(cp),paired_R_audit=rec(R/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json'),R_pairing_credential=rec(credential_path));q['evidence'].pop('P3',None)
 spec=importlib.util.spec_from_file_location('H_C_pending_validator',D/'sbc_H_C_training_entry_v1.py');entry=importlib.util.module_from_spec(spec);spec.loader.exec_module(entry)
 contract=load(R/'C1_shared_contract_v1.json');order=load(R/'C1_shared_order_v1.json');assets=load(R/'C1_training_asset_manifest_v1.json');initial=load(R/'C1_shared_initial_state_v1.json')
 entry.validate(q,contract,order,assets);entry.validate_pair(q,credential,initial)
 assert q['checkpoint']==credential['mother'] and q['checkpoint']!=credential['final_checkpoint'] and q['identity']==credential['identity']
 for k in ('initial','order','lambdas','core','adapter','loss','assets','contract'):assert q['bindings'][k]==old['bindings'][k]
 assert q['common_start']['active_coefficient']==0.028274069723659118
 review=dict(status='H_C_LOCAL_P3_PASS_PENDING_FRESH_SERVER_READINESS',review_type='Bounded local source/CPU/evidence review; not external peer review',CPU=rec(cp),worker=sources['worker'],R_credential=rec(credential_path),shared_initial=q['bindings']['initial'],shared_order=q['bindings']['order'],shared_lambdas=q['bindings']['lambdas'],checks=['Actual315 C training cache/H/Q/GT/EJ-label loading verified locally; no model forward on real cases.','Exact8-case region/GT/label binding tested including duplicate IDs,changed label bytes and wrong case ID rejection.','C fold/seed and780 batch-content keys checked; shared order and RNG required.','Restart common C donor, never trained R checkpoint; frozen R checkpoint is pairing evidence only.','Original H coefficient0.028274069723659118 and L0 plus H objective unchanged; no lambda recalibration.','780 FC forwards/losses/backwards/steps,10 monitoring autograd calls,6240 exposures,60drops; zero full-model forwards.','Actual frozen FC/AdamW on artificial data verifies H monitoring and partial-failure evidence, not real CUDA performance.','C mother metadata strict; final fold=C; monitor stopped before completion.'],counts=q['counts'],limitations=['CPU tests are artificial for optimizer/forward; true H_C CUDA updates not performed.','Fresh device/assets/resources/targets and full-matrix budget still require revalidation.','Historical donor and original D CUDA admission use another GPU/driver; existing cross-device disclosure retained.'],server_writes=0,training_authorized=False)
 reviewname='P3_H_C_preparation_review_v1.json';put(reviewname,review);q['evidence']['P3']=rec(D/reviewname)
 qp=D/'SBC_H_C_FC780_execution_request_vtsubp_v1.json';put(qp.name,q);qr=rec(qp);assert qr['bytes']<=2097152
 with Path(str(qp)+'.sha256').open('x',encoding='ascii') as f:f.write(qr['sha256']+'  '+qp.name+'\n')
 put('H_C_future_payload_sources_v1.json',dict(status='PLAN_ONLY_NOT_TRANSPORT_OR_INSTALLATION_MAPPING',sources=sources,files=[dict(local=r,target=q['bindings'][k]['path']) for k,r in sources.items()]+[dict(local=qr,target=q['control_paths'][0])],new_files=3,new_directories=[str(root)],reused_assets=len(refs),installation_authorized=False,training_authorized=False))
 put('R_frozen_artifacts_to_reverify_v1.json',dict(files=proof))
 receipt=dict(status='H_C_PAIRED_PENDING_TRAINING_REQUEST_FROZEN',request=qr,P3=rec(D/reviewname),paired_R_audit=q['evidence']['paired_R_audit'],shared_mother=q['checkpoint'],common_start_RNG_sha256=initial['starting_RNG_sha256'],coefficient_H=q['common_start']['active_coefficient'],counts=q['counts'],new_files_with_request=3,new_directories=1,reused_assets=1026,fresh_server_readiness_required=True,transport_created=False,installation_authorized=False,training_authorized=False,server_writes=0,new_model_calls=0)
 put('H_C_request_freeze_receipt_v1.json',receipt)
 put('H_C_request_evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(D.rglob('*')) if p.is_file()],self_included=False))
 for r in load(D/'H_C_request_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
