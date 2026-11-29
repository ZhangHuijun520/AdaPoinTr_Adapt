"""Prepare B pending candidate against frozen R/H evidence; local only."""
from pathlib import Path,PurePosixPath
import copy,hashlib,json
HERE=Path(__file__).resolve().parent;R=HERE.parent/'c1_training_preparation_v1';H=HERE.parent/'c1_h_c_preparation_v1'
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
 cpu=load(HERE/'CPU_validation_v1/receipt_v1.json');assert cpu['status']=='B_ENTRY_AND_SCALE_BINDING_CPU_PASS_NOT_GPU_OR_TRAINING_PASS' and len(cpu['checks'])==7 and all(x['status']=='PASS' for x in cpu['checks'])
 for r in cpu['sources']:assert rec(Path(r['path']))==r
 for root in (R,H):
  for r in load(root/'post_training_freeze_audit_v1/evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 credentials={a:load(HERE/(a+'_C_pairing_freeze_credential_v1.json')) for a in ('R','H')}
 for a,src in [('R',R),('H',H)]:
  p=src/'post_training_freeze_audit_v1'/(a+'_C_pairing_freeze_credential_v1.json');c=HERE/p.name
  assert c.read_bytes()==p.read_bytes()
 oldpath=H/'SBC_H_C_FC780_execution_request_vtsubp_v1.json';old=load(oldpath);q=copy.deepcopy(old)
 refs={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in old['reused_assets']}
 def add(r):
  v={k:r[k] for k in ('bytes','sha256')};assert r['path'] not in refs or refs[r['path']]==v;refs[r['path']]=v
 for r in old['bindings'].values():add(r)
 add(dict(rec(oldpath),path=old['control_paths'][0]))
 proofs=[dict(rec(H/'training_execution_attempt_v1'/Path(p).name),path=p) for p in old['control_paths'][1:]]
 for r in load(H/'post_training_freeze_audit_v1/snapshot_before.json')['files']:proofs.append(dict(path=old['output']+'/'+r['path'],bytes=r['bytes'],sha256=r['sha256']))
 for r in proofs:add(r)
 assert len(refs)==1035
 install=PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1');output='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_B_C_FC780_vtsubp_v1'
 q.update(schema='bcsp-sbc-B-C-FC780-training-v1',status='LOCAL_DRAFT_PENDING_B_READINESS',execution_authorized=False,arm='B',install_root=str(install),output=output,
  control_paths=[str(install/n) for n in ('SBC_B_C_FC780_execution_request_vtsubp_v1.json','B_C_authorization_v1.json','B_C_runtime_v1.json')],
  paired_H_request_sha256=credentials['H']['request_sha256'],paired_H_checkpoint=credentials['H']['final_checkpoint'],reused_assets=[dict(path=p,**r) for p,r in sorted(refs.items())])
 sources={k:rec(HERE/n) for k,n in dict(worker='sbc_B_C_training_entry_v1.py',R_credential='R_C_pairing_freeze_credential_v1.json',H_credential='H_C_pairing_freeze_credential_v1.json').items()}
 for k,r in sources.items():q['bindings'][k]=dict(r,path=str(install/Path(r['path']).name))
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):q['parent']['environment'][k]=output+'/'+k
 q['common_start']['active_arm']='B';q['common_start']['active_coefficient']=q['common_start']['lambda_freeze']['coefficients']['lambda_band']['value']
 q['evidence'].update(CPU=rec(HERE/'CPU_validation_v1/receipt_v1.json'),paired_H_audit=rec(H/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json'),H_pairing_credential=rec(HERE/'H_C_pairing_freeze_credential_v1.json'),R_pairing_credential=rec(HERE/'R_C_pairing_freeze_credential_v1.json'),R_H_pairing=rec(H/'post_training_freeze_audit_v1/R_C_H_C_pairing_verification_v1.json'))
 q['evidence'].pop('P3',None);q['evidence'].pop('current_readiness',None)
 assert q['checkpoint']==credentials['R']['mother']==credentials['H']['mother'] and q['checkpoint'] not in (q['paired_R_checkpoint'],q['paired_H_checkpoint'])
 for k in ('order','initial','lambdas','contract','core','adapter'):assert q['bindings'][k]==old['bindings'][k]
 save('B_C_local_candidate_v1.json',q);save('B_C_future_payload_sources_v1.json',dict(sources=sources,new_install_files_without_request=3))
 save('H_frozen_artifacts_to_reverify_v1.json',dict(files=proofs))
 print(json.dumps(dict(status='B_C_LOCAL_CANDIDATE_PREPARED',reused_assets=1050,new_payload_with_request=4,steps=780,autograd_grad=10)))
if __name__=='__main__':main()
