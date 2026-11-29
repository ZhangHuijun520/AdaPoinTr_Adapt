"""Final prediction-only168-file closure and fresh targets/resources; read-only."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent.parent;OUT=HERE/'identity_rebinding_vtsubp_v1/assets_readonly_v1'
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
 OUT.mkdir();q=load(HERE/'Native525_local_candidate_v1.json');scope=load(HERE/'SBC_NRHBS_D_native525_scope_v2.json');oldpath=HERE.parent/'d1_s_d_preparation_v1/SBC_S_D_FC780_execution_request_mt93wz_v1.json';old=load(oldpath)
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
ids=json.loads(exact(p['fold']).read_bytes())['folds']['D']['dev_case_ids'];manifest={r['case_id']:r for r in map(json.loads,exact(p['point_manifest']).read_text().splitlines())}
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
 save('verified168_manifest_v1.json',refs)
 save('asset_verification_receipt_v1.json',dict(status='VTSUBP168_FROZEN_ASSETS_HASH_PASS_PENDING_CROSS_DEVICE_PROTOCOL_DECISION',hostname='shu-common-25721452-notebook-vtsubp-0',reused_files_hashed=168,manifest_sha256=got['manifest_sha256'],server_writes=0,model_calls=0,installation_authorized=False,prediction_authorized=False))
 print(json.dumps(dict(status='VTSUBP168_FROZEN_ASSETS_HASH_PASS',files=168,server_writes=0)))
if __name__=='__main__':main()
