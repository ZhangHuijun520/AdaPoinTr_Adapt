"""Authorized installation only; payload modules are never imported."""
from pathlib import Path,PurePosixPath
import argparse,ast,base64,hashlib,json,subprocess,time,zlib
D=Path(__file__).resolve().parent;T=D/'transport_vtsubp_v1';R=D/'installation_short_calls_v1';A=D/'installation_attempt_v1'
H='92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93'
MH='418a1af0e198140ee8e039947170032912c1f6b9037c651910f41f77364bedca'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def checks():
 mp=T/'SBC_C1_remaining300_vtsubp_install_mapping_v1.json';assert sha(mp.read_bytes())==MH;m=load(mp)
 for x in load(T/'local_artifact_sha256_index_v1.json')['files']:
  b=Path(x['path']).read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256']
 qp=D/'SBC_C1_remaining300_execution_request_vtsubp_v1.json';raw=qp.read_bytes();assert sha(raw)==H==m['request_sha256'];q=json.loads(raw)
 assert m['identity']==q['identity'] and m['resources']==q['resources'] and m['reused_assets']==q['reused_assets'] and len(m['reused_assets'])==409
 assert m['directories_to_create']==[q['install_root'],q['install_root']+'/labels'] and m['output_must_be_absent']==q['output'] and m['runtime_controls_must_be_absent']==q['control_paths'][1:]
 fs=[q['bindings']['worker']]+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0],bytes=len(raw),sha256=H)]
 expected=[dict(member=PurePosixPath(x['path']).relative_to(q['install_root']).as_posix(),target=x['path'],bytes=x['bytes'],sha256=x['sha256']) for x in fs]
 assert expected==m['files'] and len(fs)==302 and not m['execution_authorized']
 return m
def render(m):
 prior=D.parents[1]/'native_nrhbs525_preparation_v1/identity_rebinding_vtsubp_v1';old=load(prior/'transport_vtsubp_v2/SBC_NRHBS_D_native525_vtsubp_install_mapping_v2.json')
 def convert(name):
  s=(prior/'installation_short_calls_v1'/name).read_text(encoding='utf-8')
  pairs=[(old['upload']['path'],m['upload']['path']),('=='+str(old['upload']['bytes']),'=='+str(m['upload']['bytes'])),(old['upload']['sha256'],m['upload']['sha256']),(old['request_sha256'],H),('SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json','SBC_C1_remaining300_execution_request_vtsubp_v1.json')]
  for suffix in ('.sha256','.size'):pairs.append((sha((prior/'transport_vtsubp_v2'/(PurePosixPath(old['upload']['path']).name+suffix)).read_bytes()),sha((T/(PurePosixPath(m['upload']['path']).name+suffix)).read_bytes())))
  for a,b in pairs:assert a in s,a;s=s.replace(a,b)
  s=s.replace("('worker','scope','matrix')","('worker',)")
  s=s.replace("]+[dict(path=q['control_paths'][0]", "]+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0]")
  return s
 a=convert('A_reused168_readonly.py').replace('==168','==409').replace('all168_assets_verified','all409_assets_verified')
 b=a[:a.index("assert len(q['reused_assets'])")]+"import time\nfrom datetime import datetime\nassert time.time()+q['resources']['wall_seconds']<=datetime.fromisoformat(q['deadline_UTC']).timestamp()\nprint(json.dumps(dict(deadline_full_budget_pass=True)))\n"
 c=convert('C_targets_resources_readonly.py').replace('+228421','+'+str(sum(x['bytes'] for x in m['files'])))
 c=c.replace("[root,clean(q['output'])]","[root,clean(str(root)+'/labels'),clean(q['output'])]")
 d=convert('D_exclusive_install_once.py').replace('len(data)<4','len(data)<302').replace('len(data)==4','len(data)==302').replace('len(files)==4','len(files)==302')
 d=d.replace("[root,clean(q['output'])]","[root,clean(str(root)+'/labels'),clean(q['output'])]")
 d=d.replace('os.mkdir(root,0o755)',"os.mkdir(root,0o755)\nos.mkdir(root/'labels',0o755)")
 d=d.replace('==set()','=={\'labels\'}').replace('json.dumps([4,1,','json.dumps([302,2,')
 # Preserve the original hardening while compacting whitespace for the 2048-byte transport limit.
 phases=[]
 for name,s in [('A_reused409_readonly',a),('B_deadline_readonly',b),('C_targets_resources_readonly',c),('D_exclusive_install_once',d)]:
  ast.parse(s);blob=base64.b64encode(zlib.compress(s.encode(),9)).decode();cmd=m['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+blob+'\')))"'
  assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
  phases.append(dict(phase=name,source=s,source_sha256=sha(s.encode()),command=cmd,command_bytes=len(cmd.encode())))
 return phases
def main():
 p=argparse.ArgumentParser();p.add_argument('--execute-once',action='store_true');args=p.parse_args();m=checks();phases=render(m)
 if not args.execute_once:
  R.mkdir(exist_ok=False)
  for x in phases:
   with (R/(x['phase']+'.py')).open('x',encoding='utf-8') as f:f.write(x['source'])
  save(R/'rendered_calls_v1.json',phases);save(R/'static_review_v1.json',dict(status='STATIC_PASS_NO_REMOTE_CALLS',mapping_sha256=MH,request_sha256=H,files=302,directories=2,command_bytes=[x['command_bytes'] for x in phases]));print('STATIC_PASS', [x['command_bytes'] for x in phases]);return
 assert load(R/'rendered_calls_v1.json')==phases
 A.mkdir(exist_ok=False);save(A/'user_installation_authorization_v1.json',dict(user_message='按冻结映射不覆盖安装302个文件、创建2个目录；采集执行仍另行授权',mapping_sha256=MH,request_sha256=H,installation_only=True,execution_authorized=False))
 start=time.monotonic();last=None;x=None
 try:
  for j,x in enumerate(phases):
   checks();assert time.monotonic()-start<=60
   if j==3:assert last is not None and time.monotonic()-last<=10
   save(A/(x['phase']+'_dispatch.json'),dict(source_sha256=x['source_sha256'],command_bytes=x['command_bytes']))
   proc=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',x['command']],capture_output=True,timeout=35)
   v=dict(returncode=proc.returncode,stdout=proc.stdout.decode('utf-8','replace'),stderr=proc.stderr.decode('utf-8','replace'));save(A/(x['phase']+'_return.json'),v);assert proc.returncode==0,(x['phase'],v)
   got=json.loads(v['stdout'])
   if j==0:assert got==dict(stage='all409_assets_verified')
   elif j==1:assert got==dict(deadline_full_budget_pass=True)
   elif j==2:assert len(got)==4 and got[0]<=256 and got[1]>=20480 and got[2]>=4294967296 and got[3]<=8589934592;last=time.monotonic()
   else:assert got==[302,2,H]
  v=dict(status='C1_REMAINING300_NO_OVERWRITE_INSTALLATION_COMPLETE',mapping_sha256=MH,request_sha256=H,files=302,directories=2,reused_assets_freshly_verified=409,immediate_readback_hashes_pass=True,model_imports=0,forward_calls=0,execution_authorized=False,formal_post_installation_audit=False)
  save(A/'installation_receipt_v1.json',v);print(json.dumps(v))
 except BaseException as e:
  save(A/'failure_receipt_v1.json',dict(status='INSTALLATION_FAILED_STOP_NO_RETRY',phase=None if x is None else x['phase'],error=repr(e),automatic_retry=False));raise
if __name__=='__main__':main()
