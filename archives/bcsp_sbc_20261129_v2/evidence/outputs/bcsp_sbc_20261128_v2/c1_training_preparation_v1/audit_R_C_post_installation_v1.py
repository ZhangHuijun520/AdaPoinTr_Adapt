"""Independent read-only installation freeze audit; no payload import or execution."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
D=Path(__file__).resolve().parent;T=D/'transport_vtsubp_v1';O=D/'post_installation_freeze_audit_v1'
H='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369'
MH='75548f1754dc263af039a0f19cfd55aaab0691f015183886415fa16895c6f346'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def save(n,v):
 with (O/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def probe(s,n):
 s="import os,socket,sys\nassert (socket.gethostname(),os.getuid(),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0',1000,'3.10.20')\n"+s
 compile(s,'<C1-installation-audit>','exec');b=base64.b64encode(zlib.compress(s.encode(),9)).decode()
 cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+b+'\')))"';assert len(cmd.encode())<=2048,(n,len(cmd.encode()))
 (O/(n+'_probe.py')).write_text(s,encoding='utf-8')
 p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
 save(n+'_transport.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace'),command_bytes=len(cmd.encode())))
 assert p.returncode==0,'Read-only audit failed; no automatic retry'
 v=json.loads(p.stdout);save(n+'.json',v);return v
def main():
 mp=T/'SBC_R_C_FC780_vtsubp_install_mapping_v1.json';assert sha(mp.read_bytes())==MH;m=load(mp)
 qp=D/'SBC_R_C_FC780_execution_request_vtsubp_v1.json';assert sha(qp.read_bytes())==H==m['request_sha256'];q=load(qp)
 for r in load(T/'local_artifact_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 prior=load(D/'installation_attempt_v1/installation_receipt_v1.json');assert prior['status']=='R_C_FC780_NO_OVERWRITE_INSTALLATION_COMPLETE' and prior['mapping_sha256']==MH and prior['forward_calls']==0
 assert len(m['files'])==11 and len(m['directories_to_create'])==1 and len(m['reused_assets'])==1009
 assert q['counts']==dict(full_forward=0,FC_forward=780,loss=780,backward=780,optimizer_step=780,autograd_grad=0,exposures=6240,dropped_positions=60)
 O.mkdir(exist_ok=False)
 prefix='''import json,hashlib,stat
from pathlib import Path
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
def exact(r):
 p=clean(r['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 return dict(r,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode),mtime_ns=s.st_mtime_ns)
root=clean(__ROOT__)
assert str(Path(sys.executable).resolve())=='/opt/conda/envs/adapointr-mamba/bin/python3.10'
p=clean(root/'SBC_R_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert len(b)==403286 and hashlib.sha256(b).hexdigest()==__HASH__;q=json.loads(b)
'''.replace('__ROOT__',repr(m['new_install_root'])).replace('__HASH__',repr(H))
 inventory=prefix+'''files=[q['bindings'][k] for k in ('worker','core','adapter','loss','contract','order','initial','assets','lambdas','group_budget')]+[dict(path=q['control_paths'][0],bytes=len(b),sha256=hashlib.sha256(b).hexdigest())]
assert len(files)==len({r['path'] for r in files})==11
observed=[exact(r) for r in files];assert all(r['uid']==1000 and r['nlink']==1 and r['mode']==420 for r in observed)
dirs=[root];dr=[]
for p in dirs:
 s=clean(p).lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==1000 and stat.S_IMODE(s.st_mode)==493
 dr.append(dict(path=str(p),uid=s.st_uid,mode=stat.S_IMODE(s.st_mode),mtime_ns=s.st_mtime_ns))
assert {str(p) for p in root.rglob('*')}=={r['path'] for r in files}
absent=q['control_paths'][1:]+[q['output']]
for x in absent:assert not os.path.lexists(clean(x))
assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized']
print(json.dumps(dict(files=observed,directories=dr,absent=absent)))
'''
 before=probe(inventory,'inventory_before')
 assert [{k:r[k] for k in ('path','bytes','sha256')} for r in before['files']]==[dict(path=r['target'],bytes=r['bytes'],sha256=r['sha256']) for r in m['files']]
 assert [x['path'] for x in before['directories']]==m['directories_to_create']
 assets=prefix+'''rows=q['reused_assets'];assert len(rows)==len({r['path'] for r in rows})==1009
for r in rows:exact(r)
print(json.dumps(dict(count=1009,manifest_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest())))
'''
 a=probe(assets,'reused1009_fresh_hashes');assert a==dict(count=1009,manifest_sha256=sha(json.dumps(m['reused_assets'],sort_keys=True,separators=(',',':')).encode()))
 uploads=[dict(m['upload'])]
 for suffix in ('.sha256','.size'):
  p=T/(Path(m['upload']['path']).name+suffix);r=rec(p);uploads.append(dict(r,path='/home/jovyan/'+p.name))
 u=probe(prefix+'rows='+repr(uploads)+"\nprint(json.dumps([exact(r) for r in rows]))\n",'upload_and_sidecars')
 assert [{k:r[k] for k in ('path','bytes','sha256')} for r in u]==uploads
 after=probe(inventory,'inventory_after');assert before==after
 save('verified_reused_asset_manifest_v1.json',m['reused_assets'])
 receipt=dict(status='FORMAL_READONLY_POST_INSTALLATION_FREEZE_AUDIT_PASS',stage='SBC_R_C_FC780',request_sha256=H,mapping_sha256=MH,identity=q['identity'],installed_files_hash_verified=11,directories_verified=1,reused_assets_fresh_hash_verified=1009,upload_archive_and_two_sidecars_verified=True,total_unique_fresh_file_hashes=1023,exact_inventory_and_owner_mode_single_link_verified=True,before_after_inventory_identical=True,authorization_runtime_output_absent=True,future_execution_counts=q['counts'],execution_authorized=False,remaining300_authorized=False,training_authorized=False,remote_writes=0,model_imports=0,forward_calls=0,CUDA_calls=0,device_provenance=m['device_provenance'],limitation='Read-only snapshot; separately authorized training must revalidate identity, resources and frozen assets.')
 save('post_installation_freeze_receipt_v1.json',receipt)
 save('evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(O.iterdir()) if p.is_file()],self_included=False))
 for r in load(O/'evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 print(json.dumps(receipt))
if __name__=='__main__':main()
