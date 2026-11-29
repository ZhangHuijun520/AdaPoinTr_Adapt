"""Fresh bounded read-only S readiness; no remote writes or model imports."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent;R=HERE.parent/'d1_b_d_preparation_v1';OUT=HERE/'server_readonly_mt93wz_v1'
def load(p):return json.loads(p.read_bytes())
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def probe(code,name):
 code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)\n"+code
 compile(code,'<S-readonly>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"'
 assert len(cmd.encode())<=2048,len(cmd.encode())
 p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
 save(name+'_transport.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace'),command_bytes=len(cmd.encode())))
 assert p.returncode==0,'read-only failure; no retry'
 v=json.loads(p.stdout);save(name+'.json',v);return v
def main():
 OUT.mkdir();q=load(HERE/'S_D_local_candidate_v1.json');oldpath=R/'SBC_B_D_FC780_execution_request_mt93wz_v1.json';old=load(oldpath)
 targets=[q['bindings'][k]['path'] for k in ('worker','R_credential','H_credential','B_credential')]+q['control_paths']
 spec=dict(i=q['identity'],r=q['resources'],root=q['install_root'],output=q['output'],targets=targets,g=q['shared_matrix']['group_budget'])
 spec['i']={k:spec['i'][k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB','python_realpath','python_version')}
 spec['r']={k:spec['r'][k] for k in ('idle_used_MiB','minimum_start_free_MiB')}
 spec['g']=dict(deadline=spec['g']['time_budget']['hard_deadline_UTC'],seconds=36000,storage=15032385536)
 identity='''import json,subprocess,sys,datetime
from pathlib import Path
s=__SPEC__;i=s['i'];r=s['r']
assert str(Path(sys.executable).resolve())==i['python_realpath'] and sys.version.split()[0]==i['python_version']
for x in [s['root'],s['output']]+s['targets']:
 p=Path(x);assert p.is_absolute() and not os.path.lexists(p) and not any(a.is_symlink() for a in (p,*p.parents))
for x in (s['root'],s['output']):
 p=Path(x).parent;assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
a=['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--format=csv,noheader,nounits']
v=[x.strip() for x in subprocess.check_output(a+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free'],text=True,timeout=8).split(',')]
assert v[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
assert int(v[4])<=r['idle_used_MiB'] and int(v[5])>=r['minimum_start_free_MiB']
assert not subprocess.check_output(a+['--query-compute-apps=pid'],text=True,timeout=8).strip()
d=os.statvfs(Path(s['root']).parent);free=d.f_bavail*d.f_frsize;now=datetime.datetime.now(datetime.timezone.utc)
assert free>=s['g']['storage'] and now.timestamp()+s['g']['seconds']<=datetime.datetime.fromisoformat(s['g']['deadline']).timestamp()
print(json.dumps(dict(utc=now.isoformat(),gpu=v,disk_free_bytes=free,targets_absent=s['targets'],hostname=socket.gethostname(),uid=os.getuid())))
'''.replace('__SPEC__',repr(spec))
 first=probe(identity,'identity_resources_before')
 check='''from pathlib import Path
import json,hashlib,stat
def verify(refs):
 for name,r in refs.items():
  p=Path(name);assert not any(x.is_symlink() for x in (p,*p.parents))
  st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],name
  h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  assert h.hexdigest()==r['sha256'],name
 print(json.dumps(dict(count=len(refs),manifest_sha256=hashlib.sha256(json.dumps(refs,sort_keys=True,separators=(',',':')).encode()).hexdigest())))
'''
 rr=dict(path=old['control_paths'][0],bytes=oldpath.stat().st_size,sha256=hashlib.sha256(oldpath.read_bytes()).hexdigest())
 code=check+"r="+repr(rr)+"\nverify({r['path']:{k:r[k] for k in ('bytes','sha256')}})\n"
 probe(code,'B_request_hash')
 code=check+"q=json.loads(Path("+repr(rr['path'])+").read_bytes())\nrefs={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in q['reused_assets']}\nfor r in list(q['bindings'].values())+["+repr(rr)+"]:\n v={k:r[k] for k in ('bytes','sha256')};assert r['path'] not in refs or refs[r['path']]==v;refs[r['path']]=v\nverify(refs)\n"
 base={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in old['reused_assets']}
 for r in list(old['bindings'].values())+[rr]:base[r['path']]={k:r[k] for k in ('bytes','sha256')}
 got=probe(code,'reused_base_hashes');assert got==dict(count=len(base),manifest_sha256=digest(base))
 proof=load(HERE/'B_frozen_artifacts_to_reverify_v1.json')['files'];extra={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in proof}
 got2=probe(check+'verify('+repr(extra)+')\n','B_controls_outputs_hashes');assert got2==dict(count=len(extra),manifest_sha256=digest(extra))
 for p,v in extra.items():assert p not in base or base[p]==v;base[p]=v
 assert base=={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in q['reused_assets']} and len(base)==1060
 last=probe(identity,'identity_resources_after')
 save('verified_asset_manifest_v1.json',base)
 save('readiness_receipt_v1.json',dict(status='READONLY_S_D_FC780_READINESS_PASS',identity=q['identity'],resources=q['resources'],before=first,after=last,reused_assets_hashed=len(base),manifest_sha256=digest(base),all_targets_absent=targets,remote_writes=0,model_imports=0,forward_calls=0))
 print(json.dumps(dict(status='S_D_READINESS_PASS',assets=len(base),disk_GiB=last['disk_free_bytes']/1024**3)))
if __name__=='__main__':main()
