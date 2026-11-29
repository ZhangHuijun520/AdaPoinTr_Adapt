"""Single authorized four-file no-overwrite install; never imports payload modules."""
from pathlib import Path,PurePosixPath
import argparse,ast,base64,hashlib,json,subprocess,time,zlib
D=Path(__file__).resolve().parent;T=D/'transport_vtsubp_v1';R=D/'installation_short_calls_v1';A=D/'installation_attempt_v1'
H='418eeb006b144d9fa25b1fd6d860f056982428c49c0304be3fe4d118491b7de7'
MH='4377a6f2e80086e0565843111f583e17aa0cfbca70ee4f56cedd24e9c4a28855'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def local_checks():
 mp=T/'SBC_NS_deployment128_vtsubp_install_mapping_v1.json';assert sha(mp.read_bytes())==MH;m=load(mp)
 qp=D/'SBC_NS_deployment128_execution_request_vtsubp_v1.json';raw=qp.read_bytes();assert sha(raw)==m['request_sha256']==H;q=json.loads(raw)
 u=load(D/'upload_readonly_verification_v1/upload_readonly_receipt_v1.json');assert u['status']=='DEPLOYMENT128_UPLOADED_FOUR_MEMBERS_READONLY_PASS' and u['install_mapping_sha256']==MH and u['request_sha256']==H
 assert m['identity']==q['identity'] and m['resources']==q['resources'] and m['new_install_root']==q['install_root']
 assert m['directories_to_create']==[q['install_root']] and m['output_must_be_absent']==q['output'] and m['runtime_controls_must_be_absent']==q['control_paths'][1:]
 assert m['reused_assets']==q['reused_assets'] and len(m['reused_assets'])==m['reused_asset_count']==71 and not m['execution_authorized']
 expected=[dict(member=PurePosixPath(q['bindings'][k]['path']).name,target=q['bindings'][k]['path'],bytes=q['bindings'][k]['bytes'],sha256=q['bindings'][k]['sha256']) for k in ('core','worker','scope')]
 expected.append(dict(member=qp.name,target=q['control_paths'][0],bytes=len(raw),sha256=H));assert m['files']==expected
 fr=load(D/'final_request_transport_freeze_receipt_v1.json')
 for key in ('request','transport','installation_mapping'):
  rec=fr[key];b=Path(rec['path']).read_bytes();assert len(b)==rec['bytes'] and sha(b)==rec['sha256']
 return m
def render(m):
 prior=D.parent/'native_nrhbs525_preparation_v1/identity_rebinding_vtsubp_v1';om=load(prior/'transport_vtsubp_v2/SBC_NRHBS_D_native525_vtsubp_install_mapping_v2.json')
 def replace(s,a,b):
  assert a in s,a;return s.replace(a,b)
 def convert(n):
  s=(prior/'installation_short_calls_v1'/n).read_text()
  for a,b in [(om['upload']['path'],m['upload']['path']),('=='+str(om['upload']['bytes']),'=='+str(m['upload']['bytes'])),(om['upload']['sha256'],m['upload']['sha256']),(om['request_sha256'],H),('SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json','SBC_NS_deployment128_execution_request_vtsubp_v1.json')]:s=replace(s,a,b)
  for suffix in ('.sha256','.size'):
   s=replace(s,sha((prior/'transport_vtsubp_v2'/(PurePosixPath(om['upload']['path']).name+suffix)).read_bytes()),sha((T/(PurePosixPath(m['upload']['path']).name+suffix)).read_bytes()))
  if "('worker','scope','matrix')" in s:s=replace(s,"('worker','scope','matrix')","('core','worker','scope')")
  return s
 a=convert('A_reused168_readonly.py');a=replace(a,'==168','==71');a=replace(a,'all168_assets_verified','all71_assets_verified')
 prefix=a[:a.index("assert len(q['reused_assets'])")]
 b=prefix+'''from datetime import datetime
assert time.time()+q['resources']['wall_seconds']<=datetime.fromisoformat(q['hard_deadline_UTC']).timestamp()
print(json.dumps(dict(original_deadline_full_budget_pass=True)))
'''
 b=b.replace('from datetime import datetime','import time\nfrom datetime import datetime')
 c=convert('C_targets_resources_readonly.py');c=replace(c,'+228421','+'+str(sum(r['bytes'] for r in m['files'])))
 d=convert('D_exclusive_install_once.py')
 phases=[]
 for name,code in [('A_reused71_readonly',a),('B_deadline_readonly',b),('C_targets_resources_readonly',c),('D_exclusive_install_once',d)]:
  ast.parse(code);blob=base64.b64encode(zlib.compress(code.encode(),9)).decode();cmd=m['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+blob+'\')))"';assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
  phases.append(dict(phase=name,source=code,source_sha256=sha(code.encode()),command=cmd,command_bytes=len(cmd.encode())))
 return phases
def main():
 p=argparse.ArgumentParser();p.add_argument('--execute-once',action='store_true');args=p.parse_args();m=local_checks();phases=render(m)
 if not args.execute_once:
  R.mkdir(exist_ok=False)
  for r in phases:
   with (R/(r['phase']+'.py')).open('x',encoding='utf-8') as f:f.write(r['source'])
  save(R/'rendered_calls_v1.json',phases);save(R/'static_review_v1.json',dict(status='STATIC_PASS_NO_REMOTE_CALLS',mapping_sha256=MH,request_sha256=H,files=4,directories=1,reused_assets=71,command_bytes=[r['command_bytes'] for r in phases],no_model_import_or_execution=True))
  print(json.dumps(dict(status='STATIC_PASS',command_bytes=[r['command_bytes'] for r in phases])));return
 assert load(R/'rendered_calls_v1.json')==phases and load(R/'static_review_v1.json')['mapping_sha256']==MH
 A.mkdir(exist_ok=False);save(A/'user_installation_authorization_v1.json',dict(user_message='单独授权按冻结映射不覆盖安装4个文件、创建1个目录；128次测量执行仍另行授权。',mapping_sha256=MH,request_sha256=H,installation_only=True,model_execution_authorized=False))
 start=time.monotonic();last=None;r=None
 try:
  for j,r in enumerate(phases):
   local_checks();assert time.monotonic()-start<=60
   if j==3:assert last is not None and time.monotonic()-last<=10
   save(A/(r['phase']+'_dispatch.json'),dict(command_bytes=r['command_bytes'],source_sha256=r['source_sha256']))
   proc=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',r['command']],capture_output=True,timeout=35)
   v=dict(returncode=proc.returncode,stdout=proc.stdout.decode('utf-8','replace'),stderr=proc.stderr.decode('utf-8','replace'));save(A/(r['phase']+'_return.json'),v);assert proc.returncode==0,(r['phase'],proc.returncode)
   got=json.loads(v['stdout'])
   if j==0:assert got==dict(stage='all71_assets_verified')
   elif j==1:assert got==dict(original_deadline_full_budget_pass=True)
   elif j==2:assert len(got)==4 and got[0]<=256 and got[1]>=20480 and got[2]>=4294967296 and got[3]<=8589934592;last=time.monotonic()
   else:assert got==[4,1,H]
  receipt=dict(status='DEPLOYMENT128_NO_OVERWRITE_FOUR_FILE_INSTALLATION_COMPLETE',request_sha256=H,mapping_sha256=MH,files=4,directories=1,reused_assets_freshly_verified=71,identity_resource_target_deadline_guards_pass=True,immediate_readback_hashes_pass=True,model_imports=0,forward_calls=0,execution_authorized=False,formal_post_installation_audit=False)
  save(A/'installation_receipt_v1.json',receipt);print(json.dumps(receipt))
 except BaseException as exc:
  save(A/'failure_receipt_v1.json',dict(status='INSTALLATION_FAILED_STOP_NO_RETRY',phase=None if r is None else r['phase'],error=repr(exc),automatic_retry=False,model_calls=0));raise
if __name__=='__main__':main()
