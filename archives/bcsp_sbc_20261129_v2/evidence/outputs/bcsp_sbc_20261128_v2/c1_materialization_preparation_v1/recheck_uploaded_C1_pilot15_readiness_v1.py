"""Bounded C1 readiness:75 exact hashes, current device and fresh targets; no writes/models."""
from pathlib import Path,PurePosixPath
import base64,hashlib,json,subprocess,zlib
D=Path(__file__).resolve().parent;OUT=D/'upload_readiness_v1'
q=json.loads((D/'SBC_C1_pilot15_execution_request_vtsubp_v1.json').read_bytes());i=q['identity']
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def probe(code,name):
 code=f"import os,socket,json,hashlib,sys,stat\nfrom pathlib import Path\nassert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])=={(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])!r}\n"+code
 compile(code,'<C1-readonly-readiness>','exec');blob=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd=i['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+blob+'\')))"';assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
 r=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
 v=dict(returncode=r.returncode,stdout=r.stdout.decode('utf-8','replace'),stderr=r.stderr.decode('utf-8','replace'),command_bytes=len(cmd.encode()));save(name+'_transport.json',v);assert r.returncode==0,(name,r.returncode)
 got=json.loads(v['stdout']);save(name+'.json',got);return got
def main():
 OUT.mkdir(exist_ok=False)
 gpu=probe("import subprocess\nr=subprocess.run(['nvidia-smi','--query-gpu=uuid,name,driver_version,memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8);assert r.returncode==0\nprint(json.dumps(r.stdout.strip()))",'identity_GPU')
 assert [s.strip() for s in gpu.split(',')]==[i['gpu_uuid'],i['gpu_name'],i['driver_version'],str(i['total_MiB'])]
 assert len(q['reused_assets'])==75
 read='''def check(r):
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents));s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 z=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
 return dict(r,verified=True)
'''
 verified=[]
 for start in range(0,75,6):
  rows=q['reused_assets'][start:start+6];got=probe(read+'rows='+repr(rows)+'\nprint(json.dumps([check(r) for r in rows]))\n','assets_'+str(start//6+1).zfill(2));assert got==[dict(r,verified=True) for r in rows];verified+=got
 print('All75 current C mother/source/input hashes PASS',flush=True)
 # Check the actual C training partition using already frozen fold bytes.
 r=q['parent']['fold'];part=probe(f"p=Path({r['path']!r});assert p.stat().st_size=={r['bytes']} and hashlib.sha256(p.read_bytes()).hexdigest()=={r['sha256']!r}\nf=json.loads(p.read_bytes())['folds']['C'];ids={ [r['case_id'] for r in q['cases']]!r}\nassert set(ids)<=set(f['train_case_ids']) and not set(ids)&set(f['dev_case_ids'])\nprint(json.dumps(dict(cases=len(ids),train_sources=len(f['train_sources']),development_excluded=True)))",'C_partition')
 assert part==dict(cases=15,train_sources=63,development_excluded=True)
 support=q['parent']['p2_support'];targets=[q['install_root'],q['output']]+q['control_paths']+[str(PurePosixPath(q['install_root'])/'labels')]+[r['labels']['path'] for r in q['cases']]+[r['path'] for k,r in q['bindings'].items() if k in ('worker','prefix','scope')]
 got=probe(f'''import types
p=Path({support['path']!r});b=p.read_bytes();assert len(b)=={support['bytes']} and hashlib.sha256(b).hexdigest()=={support['sha256']!r}
s=types.ModuleType('C1_readonly_resources');exec(compile(b,str(p),'exec'),s.__dict__)
targets={targets!r}
for name in targets:
 p=s.clean(name);assert not os.path.lexists(p),str(p)
for name in { [str(PurePosixPath(q['install_root']).parent),str(PurePosixPath(q['output']).parent)]!r}:
 p=s.clean(name);assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
print(json.dumps(dict(all_new_targets_absent=True,canonical_writable_parents=True,resources=s.resources(dict(identity={i!r},resources={q['resources']!r}),Path({q['output']!r}),initial=True))))
''','targets_resources')
 save('verified75_asset_manifest_v1.json',verified)
 receipt=dict(status='C1_PILOT15_CURRENT_SERVER_READONLY_READINESS_PASS',identity=i,frozen_assets_hashed=75,checkpoint_sha256=q['checkpoint']['sha256'],C_training_inputs_hashed=15,development_inputs_excluded=True,all_new_targets_absent=True,canonical_writable_parents=True,resources=got['resources'],server_writes=0,model_imports=0,model_forward_calls=0,CUDA_preflight=False,installation_authorized=False,collection_authorized=False,training_authorized=False,snapshot_limitation='Allconditions must be revalidated before separately authorized installation/execution. Does not establish C-specificCUDA/cache/support correctness.')
 save('readiness_receipt_v1.json',receipt);print(json.dumps(dict(status=receipt['status'],assets=75,C_inputs=15,server_writes=0)))
if __name__=='__main__':
 try:main()
 except BaseException as e:
  if OUT.is_dir():save('failure_receipt_v1.json',dict(status='READONLY_READINESS_FAILED_STOP',error=repr(e),server_writes=0,model_calls=0))
  raise
