"""Local H_D pending candidate; preserve R_D checkpoint and shared initialization."""
from pathlib import Path,PurePosixPath
import copy,hashlib,json
HERE=Path(__file__).resolve().parent;R=HERE.parent/'d1_training_preparation_v1'
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
 cpu=load(HERE/'CPU_validation_v1/receipt_v1.json');assert cpu['status']=='H_ENTRY_AND_LABEL_BINDING_CPU_PASS_NOT_GPU_OR_TRAINING_PASS' and len(cpu['checks'])==6
 for r in cpu['sources']:assert rec(Path(r['path']))==r
 for r in load(R/'post_training_freeze_audit_v1/evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 credential=load(HERE/'R_D_pairing_freeze_credential_v1.json');assert rec(HERE/'R_D_pairing_freeze_credential_v1.json')==dict(rec(R/'post_training_freeze_audit_v1/R_D_pairing_freeze_credential_v1.json'),path=str((HERE/'R_D_pairing_freeze_credential_v1.json').resolve()))
 old=load(R/'SBC_R_D_FC780_execution_request_mt93wz_v1.json');q=copy.deepcopy(old)
 refs={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in old['reused_assets']}
 def add(r):
  v={k:r[k] for k in ('bytes','sha256')};assert r['path'] not in refs or refs[r['path']]==v;refs[r['path']]=v
 for r in old['bindings'].values():add(r)
 add(dict(rec(R/'SBC_R_D_FC780_execution_request_mt93wz_v1.json'),path=old['control_paths'][0]))
 rproof=[]
 for remote in old['control_paths'][1:]:rproof.append(dict(rec(R/'training_execution_attempt_v1'/Path(remote).name),path=remote))
 snapshot=load(R/'post_training_freeze_audit_v1/snapshot_before.json')
 for r in snapshot['files']:rproof.append(dict(path=old['output']+'/'+r['path'],bytes=r['bytes'],sha256=r['sha256']))
 for r in rproof:add(r)
 install=PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_D_FC780_20261128_v1')
 output='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_H_D_FC780_mt93wz_v1'
 q.update(schema='bcsp-sbc-H-D-FC780-training-v1',status='LOCAL_DRAFT_PENDING_H_READINESS',execution_authorized=False,arm='H',install_root=str(install),output=output,
  control_paths=[str(install/n) for n in ('SBC_H_D_FC780_execution_request_mt93wz_v1.json','H_D_authorization_v1.json','H_D_runtime_v1.json')],
  paired_R_request_sha256=credential['request_sha256'],paired_R_checkpoint=credential['final_checkpoint'],reused_assets=[dict(path=p,**r) for p,r in sorted(refs.items())])
 q['counts']['autograd_grad']=10
 sources={k:rec(HERE/n) for k,n in dict(worker='sbc_H_D_training_entry_v1.py',R_credential='R_D_pairing_freeze_credential_v1.json').items()}
 for k,r in sources.items():q['bindings'][k]=dict(r,path=str(install/Path(r['path']).name))
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):q['parent']['environment'][k]=output+'/'+k
 q['common_start']['active_arm']='H';q['common_start']['active_coefficient']=q['common_start']['lambda_freeze']['coefficients']['lambda_H']['value']
 q['evidence'].update(CPU=rec(HERE/'CPU_validation_v1/receipt_v1.json'),paired_R_audit=rec(R/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json'),R_pairing_credential=rec(HERE/'R_D_pairing_freeze_credential_v1.json'))
 q['evidence'].pop('P3',None);q['evidence'].pop('current_readiness',None)
 assert q['checkpoint']==credential['mother'] and q['checkpoint']!=q['paired_R_checkpoint']
 assert q['bindings']['order']==old['bindings']['order'] and q['bindings']['initial']==old['bindings']['initial'] and q['bindings']['lambdas']==old['bindings']['lambdas']
 assert len(refs)==1041
 save('H_D_local_candidate_v1.json',q);save('H_D_future_payload_sources_v1.json',dict(sources=sources,new_install_files_without_request=2))
 save('R_frozen_artifacts_to_reverify_v1.json',dict(files=rproof))
 print(json.dumps(dict(status='H_CANDIDATE_PREPARED',reused_assets=1041,new_payload_with_request=3,steps=780,autograd_grad=10)))
if __name__=='__main__':main()
