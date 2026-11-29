"""Final prediction-only168-file closure and fresh targets/resources; read-only."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'pre_install_readonly_vtsubp_v1'
def load(p):return json.loads(p.read_bytes())
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def probe(code,name):
 code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)\n"+code
 compile(code,'<native525-final-readonly>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"';assert len(cmd.encode())<=2048,len(cmd.encode())
 p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
 save(name+'_transport.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace'),command_bytes=len(cmd.encode())))
 assert p.returncode==0,'readonly failure,no retry';v=json.loads(p.stdout);save(name+'.json',v);return v
def main():
 OUT.mkdir();q=load(HERE/'C1_Native525_local_candidate_v2.json');scope=load(HERE/'SBC_NRHBS_C_native525_scope_v2.json');oldpath=HERE.parent/'c1_s_c_preparation_v1/SBC_S_C_FC780_execution_request_vtsubp_v1.json';old=load(oldpath)
 prefix='''import json,hashlib,stat
from pathlib import Path
def exact(r):
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents));st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'];h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 return p
old=json.loads(exact(__OLD__).read_bytes());p=old['parent']
'''.replace('__OLD__',repr(dict(path=old['control_paths'][0],bytes=oldpath.stat().st_size,sha256=hashlib.sha256(oldpath.read_bytes()).hexdigest())))
 code=prefix+'''rows=p['dependencies']+p['provider']+list(p['implementation'].values())+[p[k] for k in ('parent_scope','static_config','fold','point_manifest','p2_support')]
rows += [r for r in old['reused_assets'] if r['path'].startswith(p['model_root']+'/')]+[old['bindings'][k] for k in ('native','constructor','capture','launcher')]
rows += [old['checkpoint'],old['paired_R_checkpoint'],old['paired_H_checkpoint'],old['paired_B_checkpoint'],__S__]
ids=json.loads(exact(p['fold']).read_bytes())['folds']['C']['dev_case_ids'];manifest={r['case_id']:r for r in map(json.loads,exact(p['point_manifest']).read_text().splitlines())}
for cid in ids:
 r=manifest[cid];f=Path(__INPUT_ROOT__)/r['point_path'];rows.append(dict(path=str(f),bytes=f.stat().st_size,sha256=r['sha256']))
refs={}
for r in rows:
 v={k:r[k] for k in ('bytes','sha256')};assert r['path'] not in refs or refs[r['path']]==v;refs[r['path']]=v
for name,r in refs.items():exact(dict(path=name,**r))
print(json.dumps(dict(count=len(refs),manifest_sha256=hashlib.sha256(json.dumps(refs,sort_keys=True,separators=(',',':')).encode()).hexdigest())))
'''.replace('__S__',repr(scope['checkpoints']['S'])).replace('__INPUT_ROOT__',repr(scope['input_root']))
 got=probe(code,'fresh168_dependency_weight_input_hashes');refs={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in q['reused_assets']}
 want=dict(count=len(refs),manifest_sha256=hashlib.sha256(json.dumps(refs,sort_keys=True,separators=(',',':')).encode()).hexdigest());assert got==want
 code=prefix+'''import types,datetime,sys
r=p['p2_support'];f=exact(r);helper=types.ModuleType('readonly_resources');exec(compile(f.read_bytes(),str(f),'exec'),helper.__dict__)
root=Path(__ROOT__);out=Path(__OUT__)
for x in (root,out):assert not os.path.lexists(helper.clean(x)) and x.parent.resolve(strict=True)==x.parent and os.access(x.parent,os.W_OK|os.X_OK)
for n in __NAMES__:assert not os.path.lexists(root/n)
resource=helper.resources(dict(identity=old['identity'],resources=old['resources']),out,initial=True)
need=old['identity'];assert str(Path(sys.executable).resolve())==need['python_realpath'] and sys.version.split()[0]==need['python_version']
g=old['shared_matrix']['group_budget'];now=datetime.datetime.now(datetime.timezone.utc)
assert resource['disk_free_bytes']>=g['resource_budget']['conservative_total_remaining_storage_bytes'] and now.timestamp()+g['time_budget']['total_remaining_phase_seconds']<=datetime.datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
print(json.dumps(dict(utc=now.isoformat(),resources=resource,all_new_targets_absent=True)))
'''.replace('__ROOT__',repr(q['install_root'])).replace('__OUT__',repr(q['output'])).replace('__NAMES__',repr([Path(q['bindings'][k]['path']).name for k in ('worker','scope','matrix')]+[Path(p).name for p in q['control_paths']]))
 resource=probe(code,'final_resources_and_targets')
 save('verified168_manifest_v1.json',refs);save('readiness_receipt_v1.json',dict(status='NATIVE525_168_FROZEN_FILES_AND_FINAL_TARGETS_READONLY_PASS',identity=q['identity'],reused_files_hashed=168,manifest_sha256=got['manifest_sha256'],resources=resource,server_writes=0,model_calls=0))
 print(json.dumps(dict(status='NATIVE525_FINAL_READONLY_PASS',reused_files=168,disk_GiB=resource['resources']['disk_free_bytes']/1024**3,remote_writes=0)))
if __name__=='__main__':main()
