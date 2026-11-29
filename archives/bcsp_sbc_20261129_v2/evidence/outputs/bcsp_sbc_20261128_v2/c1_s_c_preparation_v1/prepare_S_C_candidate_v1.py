"""Local-only S candidate against frozen R/H/B; no execution authorization."""
from pathlib import Path,PurePosixPath
import copy,hashlib,json
HERE=Path(__file__).resolve().parent;BASE=HERE.parent
ROOTS=dict(R=BASE/'c1_training_preparation_v1',H=BASE/'c1_h_c_preparation_v1',B=BASE/'c1_b_c_preparation_v1')
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
 cpu=load(HERE/'CPU_validation_v1/receipt_v1.json');assert cpu['status']=='S_ENTRY_AND_REGION_SCALE_BINDING_CPU_PASS_NOT_GPU_OR_TRAINING_PASS' and len(cpu['checks'])==7 and all(x['status']=='PASS' for x in cpu['checks'])
 for r in cpu['sources']:assert rec(Path(r['path']))==r
 for root in ROOTS.values():
  for r in load(root/'post_training_freeze_audit_v1/evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 credentials={a:load(HERE/(a+'_C_pairing_freeze_credential_v1.json')) for a in ROOTS}
 for a,root in ROOTS.items():assert (HERE/(a+'_C_pairing_freeze_credential_v1.json')).read_bytes()==(root/'post_training_freeze_audit_v1'/(a+'_C_pairing_freeze_credential_v1.json')).read_bytes()
 oldpath=ROOTS['B']/'SBC_B_C_FC780_execution_request_vtsubp_v1.json';old=load(oldpath);q=copy.deepcopy(old)
 refs={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in old['reused_assets']}
 def add(r):
  v={k:r[k] for k in ('bytes','sha256')};assert r['path'] not in refs or refs[r['path']]==v;refs[r['path']]=v
 for r in old['bindings'].values():add(r)
 add(dict(rec(oldpath),path=old['control_paths'][0]))
 proofs=[dict(rec(ROOTS['B']/'training_execution_attempt_v1'/Path(p).name),path=p) for p in old['control_paths'][1:]]
 for r in load(ROOTS['B']/'post_training_freeze_audit_v1/snapshot_before.json')['files']:proofs.append(dict(path=old['output']+'/'+r['path'],bytes=r['bytes'],sha256=r['sha256']))
 for r in proofs:add(r)
 assert len(refs)==1045
 install=PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1');output='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_S_C_FC780_vtsubp_v1'
 q.update(schema='bcsp-sbc-S-C-FC780-training-v1',status='LOCAL_DRAFT_PENDING_S_READINESS',execution_authorized=False,arm='S',install_root=str(install),output=output,
  control_paths=[str(install/n) for n in ('SBC_S_C_FC780_execution_request_vtsubp_v1.json','S_C_authorization_v1.json','S_C_runtime_v1.json')],
  paired_B_request_sha256=credentials['B']['request_sha256'],paired_B_checkpoint=credentials['B']['final_checkpoint'],reused_assets=[dict(path=p,**r) for p,r in sorted(refs.items())])
 sources={k:rec(HERE/n) for k,n in dict(worker='sbc_S_C_training_entry_v1.py',R_credential='R_C_pairing_freeze_credential_v1.json',H_credential='H_C_pairing_freeze_credential_v1.json',B_credential='B_C_pairing_freeze_credential_v1.json').items()}
 for k,r in sources.items():q['bindings'][k]=dict(r,path=str(install/Path(r['path']).name))
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):q['parent']['environment'][k]=output+'/'+k
 q['common_start']['active_arm']='S';q['common_start']['active_coefficient']=q['common_start']['lambda_freeze']['coefficients']['lambda_band']['value']
 q['evidence'].update(CPU=rec(HERE/'CPU_validation_v1/receipt_v1.json'),paired_B_audit=rec(ROOTS['B']/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json'),R_H_B_pairing=rec(ROOTS['B']/'post_training_freeze_audit_v1/R_C_H_C_B_C_pairing_verification_v1.json'))
 for a in ROOTS:q['evidence'][a+'_pairing_credential']=rec(HERE/(a+'_C_pairing_freeze_credential_v1.json'))
 q['evidence'].pop('P3',None);q['evidence'].pop('current_readiness',None)
 assert all(q['checkpoint']==c['mother'] and q['checkpoint']!=c['final_checkpoint'] for c in credentials.values())
 for k in ('order','initial','lambdas','contract','core','adapter','loss'):assert q['bindings'][k]==old['bindings'][k]
 assert q['common_start']['active_coefficient']==old['common_start']['active_coefficient']==0.00398726344172444
 save('S_C_local_candidate_v1.json',q);save('S_C_future_payload_sources_v1.json',dict(sources=sources,new_install_files_without_request=4))
 save('B_frozen_artifacts_to_reverify_v1.json',dict(files=proofs))
 print(json.dumps(dict(status='S_C_LOCAL_CANDIDATE_PREPARED',reused_assets=1045,new_payload_with_request=5,steps=780,autograd_grad=10)))
if __name__=='__main__':main()
