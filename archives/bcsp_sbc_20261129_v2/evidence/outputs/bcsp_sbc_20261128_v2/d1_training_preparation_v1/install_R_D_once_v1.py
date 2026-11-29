"""One authorized exact ten-file installation, with bounded read-only prewrite phases."""
from pathlib import Path
import argparse,ast,base64,hashlib,json,subprocess,time,zlib
HERE=Path(__file__).resolve().parent;T=HERE/'transport_mt93wz_v1';RENDER=HERE/'installation_short_calls_v1';ATTEMPT=HERE/'installation_attempt_v1'
MAP_SHA='3e818819ade9621d9ec121d48f40c102a8d3a1d9ee2cfdd1fbe7060a9722d005'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def local_checks():
 for r in load(T/'local_artifact_sha256_index_v1.json')['files']:
  b=Path(r['path']).read_bytes();assert len(b)==r['bytes'] and sha(b)==r['sha256']
 p=T/'SBC_R_D_FC780_mt93wz_install_mapping_v1.json';assert sha(p.read_bytes())==MAP_SHA;m=load(p)
 v=load(HERE/'upload_readonly_verification_v1/upload_readonly_receipt_v1.json')
 assert v['install_mapping_sha256']==MAP_SHA and v['request_sha256']==m['request_sha256']
 assert len(m['files'])==10 and len(m['directories_to_create'])==1 and len(m['reused_assets'])==1025
 return m
def render(m):
 prev=HERE.parent/'p0c_remaining300_preparation_v1';old=load(prev/'transport_mt93wz_v1/SBC_P0c_remaining300_mt93wz_install_mapping_v1.json');sources=[]
 keys="('worker','core','adapter','contract','order','initial','assets','lambdas','group_budget')"
 for phase,name in [('A_reused1025_readonly','A_reused373_readonly.py'),('B_targets_resources_readonly','B_targets_resources_readonly.py'),('D_exclusive_install_once','C_exclusive_install_once.py')]:
  s=(prev/'installation_short_calls_v1'/name).read_text()
  changes=[(old['upload']['path'],m['upload']['path']),(str(old['upload']['bytes']),str(m['upload']['bytes'])),(old['upload']['sha256'],m['upload']['sha256']),
    (old['request_sha256'],m['request_sha256']),('SBC_P0c_remaining300_execution_request_mt93wz_v1.json','SBC_R_D_FC780_execution_request_mt93wz_v1.json'),
    ("[q['bindings'][k] for k in ('worker','capture')]+[c['labels'] for c in q['cases']]","[q['bindings'][k] for k in "+keys+"]"),
    (str(sum(r['bytes'] for r in old['files'])),str(sum(r['bytes'] for r in m['files'])))]
  for suffix in ('.sha256','.size'):changes.append((sha((prev/'transport_mt93wz_v1'/(Path(old['upload']['path']).name+suffix)).read_bytes()),sha((T/(Path(m['upload']['path']).name+suffix)).read_bytes())))
  for a,b in changes:s=s.replace(a,b)
  if phase.startswith('A_'):
   begin=s.index("parent=q['parent'];refs={}");end=s.index("print(json.dumps(dict(stage=")
   s=s[:begin]+"assert len(q['reused_assets'])==1025\nfor x in q['reused_assets']:exact(x)\n"+s[end:];s=s.replace('all373_assets_verified','all1025_assets_verified')
  else:
   s=s.replace("root,root/'labels',","root,")
   if phase.startswith('D_'):
    s=s.replace('len(data)<303','len(data)<10').replace('len(data)==303','len(data)==10').replace('len(files)==303','len(files)==10')
    s=s.replace("os.mkdir(root,0o755);os.mkdir(root/'labels',0o755)","os.mkdir(root,0o755)").replace("=={'labels'}","==set()").replace('json.dumps([303,2,','json.dumps([10,1,')
   else:
    # Remove only unused exact() definition, retaining all predicates in before().
    nodes=ast.parse(s).body;node=next(n for n in nodes if isinstance(n,ast.FunctionDef) and n.name=='exact')
    lines=s.splitlines(keepends=True);s=''.join(lines[:node.lineno-1]+lines[node.end_lineno:])
  sources.append((phase,s))
 prefix=sources[0][1].split("assert len(q['reused_assets'])")[0]
 group=prefix+'''import datetime
g=q['shared_matrix']['group_budget'];deadline=datetime.datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
assert datetime.datetime.now(datetime.timezone.utc).timestamp()+g['time_budget']['total_remaining_phase_seconds']<=deadline
v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes']
assert not os.path.lexists(root)
print(json.dumps(dict(group_budget_feasible=True,disk_free_bytes=free)))
'''
 sources.insert(2,('C_group_budget_readonly',group));rows=[]
 for phase,s in sources:
  ast.parse(s);e=base64.b64encode(zlib.compress(s.encode(),9)).decode();cmd=m['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"'
  assert len(cmd.encode())<=2048,(phase,len(cmd.encode()))
  rows.append(dict(phase=phase,source=s,source_sha256=sha(s.encode()),command=cmd,command_bytes=len(cmd.encode())))
 return rows
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--execute-once',action='store_true');args=parser.parse_args();m=local_checks();phases=render(m)
 if not args.execute_once:
  RENDER.mkdir()
  for r in phases:(RENDER/(r['phase']+'.py')).write_text(r['source'],encoding='utf-8')
  save(RENDER/'rendered_calls_v1.json',phases);save(RENDER/'static_review_v1.json',dict(status='STATIC_PASS_NO_SERVER_CALLS',mapping_sha256=MAP_SHA,command_bytes=[r['command_bytes'] for r in phases],files=10,directories=1,reused_assets=1025,no_model_import_or_training=True,group_budget_checked=True))
  print(json.dumps(dict(status='STATIC_PASS',command_bytes=[r['command_bytes'] for r in phases])));return
 assert load(RENDER/'rendered_calls_v1.json')==phases;ATTEMPT.mkdir();begun=time.monotonic();last=None
 try:
  for ix,r in enumerate(phases):
   local_checks();assert time.monotonic()-begun<=60
   if ix==3:assert last is not None and time.monotonic()-last<=10
   save(ATTEMPT/(r['phase']+'_dispatch.json'),dict(command_bytes=r['command_bytes'],source_sha256=r['source_sha256']))
   p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',r['command']],capture_output=True,timeout=35)
   text=p.stdout.decode('utf-8','replace');save(ATTEMPT/(r['phase']+'_return.json'),dict(returncode=p.returncode,stdout=text,stderr=p.stderr.decode('utf-8','replace')))
   assert p.returncode==0;response=json.loads(text)
   if ix==0:assert response==dict(stage='all1025_assets_verified')
   elif ix==1:
    assert len(response)==4 and response[0]<=256 and response[1]>=20480 and response[2]>=4294967296 and response[3]<=8589934592;last=time.monotonic()
   elif ix==2:assert response['group_budget_feasible'] and response['disk_free_bytes']>=14*1024**3
   else:assert response==[10,1,m['request_sha256']]
  save(ATTEMPT/'installation_receipt_v1.json',dict(status='R_D_FC780_NO_OVERWRITE_INSTALLATION_COMPLETE',request_sha256=m['request_sha256'],mapping_sha256=MAP_SHA,
   files=10,directories=1,reused_assets_verified=1025,whole_matrix_budget_revalidated=True,model_imports=0,CUDA_calls=0,training_started=False,execution_authorized=False,formal_post_installation_audit=False))
  print(json.dumps(dict(status='R_D_FC780_NO_OVERWRITE_INSTALLATION_COMPLETE',files=10,directories=1,training_started=False)))
 except BaseException as exc:
  save(ATTEMPT/'failure_receipt_v1.json',dict(status='FAILED_STOP_NO_RETRY',phase=r['phase'],error=repr(exc),automatic_retry=False,training_started=False));raise
if __name__=='__main__':main()
