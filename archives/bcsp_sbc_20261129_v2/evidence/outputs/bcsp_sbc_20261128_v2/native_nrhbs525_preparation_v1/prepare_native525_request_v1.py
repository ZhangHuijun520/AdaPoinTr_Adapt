"""Local Native525 pending candidate with prediction-only dependency closure."""
from pathlib import Path,PurePosixPath
import copy,hashlib,json
HERE=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
 old=load(HERE.parent/'d1_s_d_preparation_v1/SBC_S_D_FC780_execution_request_mt93wz_v1.json');scope=load(HERE/'SBC_NRHBS_D_native525_scope_v2.json');cpu=load(HERE/'CPU_validation_v3/receipt_v1.json')
 assert cpu['status']=='NATIVE525_CPU_CONTRACT_PASS_TOY_ONLY_NOT_GPU_OR_PERFORMANCE_PASS' and len(cpu['checks'])==6 and all(r['status']=='PASS' for r in cpu['checks'])
 for r in cpu['sources']:assert rec(Path(r['path']))==r
 parent=copy.deepcopy(old['parent']);root=PurePosixPath(scope['planned_install_root']);output=scope['planned_output'];resources=dict(old['resources'],wall_seconds=3600)
 parent.update(identity=old['identity'],data_root=scope['input_root'],output=output,resources=resources)
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):parent['environment'][k]=output+'/'+k
 sources={k:rec(HERE/n) for k,n in dict(worker='sbc_native525_v1.py',scope='SBC_NRHBS_D_native525_scope_v2.json',matrix='D1_four_arm_training_matrix_freeze_receipt_v1.json').items()}
 bindings={k:old['bindings'][k] for k in ('native','constructor','capture','launcher')}
 for k,r in sources.items():bindings[k]=dict(r,path=str(root/Path(r['path']).name))
 refs={}
 def add(r):
  val={k:r[k] for k in ('bytes','sha256')};assert r['path'] not in refs or refs[r['path']]==val;refs[r['path']]=val
 records=parent['dependencies']+parent['provider']+list(parent['implementation'].values())+[parent[k] for k in ('parent_scope','static_config','fold','point_manifest','p2_support')]
 records += [r for r in old['reused_assets'] if r['path'].startswith(parent['model_root']+'/')]
 records += [bindings[k] for k in ('native','constructor','capture','launcher')]+list(scope['checkpoints'].values())+[r['input'] for r in scope['inputs']]
 for r in records:add(r)
 q=dict(schema='bcsp-sbc-native525-v1',status='LOCAL_CANDIDATE_PENDING_FINAL_P3_AND_SOURCE_HASH_READINESS',execution_authorized=False,arms=scope['arms'],fold='D',counts=scope['counts'],
  parent=parent,identity=old['identity'],resources=resources,bindings=bindings,reused_assets=[dict(path=p,**r) for p,r in sorted(refs.items())],install_root=str(root),output=output,
  control_paths=[str(root/n) for n in ('SBC_NRHBS_D_native525_execution_request_mt93wz_v1.json','Native525_authorization_v1.json','Native525_runtime_v1.json')],group_budget=scope['whole_matrix_budget'],
  evidence=dict(CPU=rec(HERE/'CPU_validation_v3/receipt_v1.json'),training_matrix=rec(HERE/'D1_four_arm_training_matrix_freeze_receipt_v1.json'),identity_and_inputs=rec(HERE/'server_readonly_mt93wz_v1/readiness_receipt_v1.json'),historical_N_reference=scope['historical_N_reference']),
  boundary=dict(retry=False,resume=False,training=False,scoring=False,warmup=False,GT_labels_A1_A2_access=False,extra_FC_replay=False),
  disclosures=['Native525 uses actual original complete model;CPU toy tests are not an actual CUDA or prediction result.','No repeated GPU preflight;existing unchanged model/native sources and device are reused.','Developer inputs are on an already hash-verified directory named foldc;foldD identities are defined by frozen105case IDs/source split,not the directory name.','Scopev1 checkpoint field mismatch and CPUv2 Windows fixture path issue are preserved;scopev2 and CPUv3 correct only preparation/schema/fixture details.','N historical replay and five-arm coarse identity must be checked after prediction freeze;no result/tolerance-driven tuning.'])
 assert q['counts']['forward']==525 and all(q['counts'][k]==0 for k in q['counts'] if k!='forward')
 assert not any('/SBC_P0' in r['path'] or '/labels/' in r['path'] for r in q['reused_assets'])
 save('Native525_local_candidate_v1.json',q);save('Native525_future_payload_sources_v1.json',dict(sources=sources,new_files_with_request=4,reused_files=len(refs)))
 print(json.dumps(dict(status='NATIVE525_LOCAL_CANDIDATE_PREPARED',reused_files=len(refs),new_files_with_request=4,prediction_started=False)))
if __name__=='__main__':main()
