"""Authorized four-file no-overwrite install only; bounded prewrite checks."""
from pathlib import Path,PurePosixPath
import argparse,ast,base64,hashlib,json,subprocess,time,zlib
HERE=Path(__file__).resolve().parent;T=HERE/'transport_vtsubp_v2'
RENDER=HERE/'installation_short_calls_v1';ATTEMPT=HERE/'installation_attempt_v1'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def local_checks():
 for r in load(T/'local_artifact_sha256_index_v1.json')['files']:
  b=Path(r['path']).read_bytes();assert len(b)==r['bytes'] and sha(b)==r['sha256']
 mp=T/'SBC_NRHBS_D_native525_vtsubp_install_mapping_v2.json';m=load(mp)
 receipt=load(HERE/'upload_vtsubp_transport_v2_readonly_v1/upload_readonly_receipt_v1.json')
 assert receipt['install_mapping_sha256']==sha(mp.read_bytes()) and receipt['request_sha256']==m['request_sha256']
 assert receipt['members_verified']==4 and receipt['checksum_files_byte_match']==2 and not receipt['installation_performed']
 q=load(HERE/'SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json')
 assert sha((HERE/'SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json').read_bytes())==m['request_sha256']=='9b213907aa9e2dc1b6924e5c3c4687a666bed50758d1cfd6f9a18765db51d6b0'
 assert m['identity']==q['identity'] and m['resources']==q['resources'] and m['whole_matrix_budget']==q['group_budget']
 assert m['accepted_cross_device_protocol']==q['cross_device_protocol_deviation'] and m['accepted_cross_device_protocol']['accepted']
 assert not m['original_training_to_inference_same_GPU_criterion_met'] and not m['new_device_CUDA_preflight_performed']
 assert q['identity']['hostname']=='shu-common-25721452-notebook-vtsubp-0' and q['identity']['gpu_uuid']=='GPU-1b715c07-735d-20b4-0ec3-5e7d849f49c3'
 assert m['new_install_root']==q['install_root'] and m['directories_to_create']==[q['install_root']]
 assert m['runtime_controls_must_be_absent']==q['control_paths'][1:] and m['output_must_be_absent']==q['output']
 assert len(m['reused_assets'])==m['reused_asset_count']==168 and m['reused_assets']=={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in q['reused_assets']}
 expected=[dict(member=PurePosixPath(q['bindings'][k]['path']).name,target=q['bindings'][k]['path'],bytes=q['bindings'][k]['bytes'],sha256=q['bindings'][k]['sha256']) for k in ('worker','scope','matrix')]
 raw=(HERE/'SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json').read_bytes()
 expected.append(dict(member=q['control_paths'][0].split('/')[-1],target=q['control_paths'][0],bytes=len(raw),sha256=sha(raw)))
 assert m['files']==expected and len(expected)==4 and not m['execution']['authorized']
 return m,sha(mp.read_bytes())
def render(m):
 prior=HERE.parent.parent/'d1_training_preparation_v1';oldT=prior/'transport_mt93wz_v1';old=load(oldT/'SBC_R_D_FC780_mt93wz_install_mapping_v1.json')
 def replace(s,a,b):
  assert a in s,a
  return s.replace(a,b)
 def convert(name):
  s=(prior/'installation_short_calls_v1'/name).read_text(encoding='utf-8')
  for a,b in [(old['upload']['path'],m['upload']['path']),('=='+str(old['upload']['bytes']),'=='+str(m['upload']['bytes'])),(old['upload']['sha256'],m['upload']['sha256']),(old['request_sha256'],m['request_sha256']),('SBC_R_D_FC780_execution_request_mt93wz_v1.json','SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json')]:s=replace(s,a,b)
  for suffix in ('.sha256','.size'):
   s=replace(s,sha((oldT/(Path(old['upload']['path']).name+suffix)).read_bytes()),sha((T/(Path(m['upload']['path']).name+suffix)).read_bytes()))
  keys="('worker','core','adapter','contract','order','initial','assets','lambdas','group_budget')"
  if keys in s:s=replace(s,keys,"('worker','scope','matrix')")
  return s
 a=convert('A_reused1025_readonly.py');a=replace(a,"==1025","==168");a=replace(a,'all1025_assets_verified','all168_assets_verified')
 prefix=a[:a.index("assert len(q['reused_assets'])")]
 group=prefix+'''import datetime
g=q['group_budget'];v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert datetime.datetime.now(datetime.timezone.utc).timestamp()+g['time_budget']['total_remaining_phase_seconds']<=datetime.datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes']
assert not os.path.lexists(root)
print(json.dumps(dict(group_budget_feasible=True,disk_free_bytes=free)))
'''
 b=convert('B_targets_resources_readonly.py');b=replace(b,'+1555765','+'+str(sum(r['bytes'] for r in m['files'])))
 d=convert('D_exclusive_install_once.py')
 for x,y in [('len(data)<10','len(data)<4'),('len(data)==10','len(data)==4'),('len(files)==10','len(files)==4'),('json.dumps([10,1,','json.dumps([4,1,')]:d=replace(d,x,y)
 rows=[]
 for phase,s in [('A_reused168_readonly',a),('B_group_budget_readonly',group),('C_targets_resources_readonly',b),('D_exclusive_install_once',d)]:
  ast.parse(s);e=base64.b64encode(zlib.compress(s.encode(),9)).decode();cmd=m['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"'
  assert len(cmd.encode())<=2048,(phase,len(cmd.encode()))
  rows.append(dict(phase=phase,source=s,source_sha256=sha(s.encode()),command=cmd,command_bytes=len(cmd.encode())))
 return rows
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--execute-once',action='store_true');args=parser.parse_args();m,mh=local_checks();phases=render(m)
 if not args.execute_once:
  RENDER.mkdir()
  for r in phases:(RENDER/(r['phase']+'.py')).write_text(r['source'],encoding='utf-8')
  save(RENDER/'rendered_calls_v1.json',phases);save(RENDER/'static_review_v1.json',dict(status='STATIC_PASS_NO_SERVER_CALLS',mapping_sha256=mh,command_bytes=[r['command_bytes'] for r in phases],files=4,directories=1,reused_assets=168,no_model_import_or_training=True,no_prediction=True))
  print(json.dumps(dict(status='STATIC_PASS',command_bytes=[r['command_bytes'] for r in phases])));return
 assert load(RENDER/'rendered_calls_v1.json')==phases and load(RENDER/'static_review_v1.json')['mapping_sha256']==mh
 ATTEMPT.mkdir();begun=time.monotonic();last=None
 try:
  for ix,r in enumerate(phases):
   local_checks();assert time.monotonic()-begun<=60
   if ix==3:assert last is not None and time.monotonic()-last<=10
   save(ATTEMPT/(r['phase']+'_dispatch.json'),dict(command_bytes=r['command_bytes'],source_sha256=r['source_sha256']))
   p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',r['command']],capture_output=True,timeout=35)
   text=p.stdout.decode('utf-8','replace');save(ATTEMPT/(r['phase']+'_return.json'),dict(returncode=p.returncode,stdout=text,stderr=p.stderr.decode('utf-8','replace')))
   assert p.returncode==0;response=json.loads(text)
   if ix==0:assert response==dict(stage='all168_assets_verified')
   elif ix==1:assert response['group_budget_feasible'] and response['disk_free_bytes']>=14*1024**3
   elif ix==2:
    assert len(response)==4 and response[0]<=256 and response[1]>=20480 and response[2]>=4294967296 and response[3]<=8589934592;last=time.monotonic()
   else:assert response==[4,1,m['request_sha256']]
  save(ATTEMPT/'installation_receipt_v1.json',dict(status='NATIVE525_VTSUBP_V2_NO_OVERWRITE_INSTALLATION_COMPLETE',request_sha256=m['request_sha256'],mapping_sha256=mh,files=4,directories=1,reused_assets_verified=168,whole_matrix_budget_revalidated=True,model_imports=0,CUDA_calls=0,training_started=False,prediction_started=False,execution_authorized=False,formal_post_installation_audit=False))
  print(json.dumps(dict(status='NATIVE525_VTSUBP_V2_NO_OVERWRITE_INSTALLATION_COMPLETE',files=4,directories=1,training_started=False,prediction_started=False)))
 except BaseException as exc:
  save(ATTEMPT/'failure_receipt_v1.json',dict(status='FAILED_STOP_NO_RETRY',phase=r['phase'],error=repr(exc),automatic_retry=False,training_started=False,prediction_started=False));raise
if __name__=='__main__':main()
