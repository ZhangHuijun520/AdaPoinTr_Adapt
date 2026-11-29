"""Independent fresh Native525 vtsubp installation audit; read-only, no model imports."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent;T=HERE/'transport_vtsubp_v1';OUT=HERE/'post_installation_freeze_audit_v1'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def record(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def digest(v):return sha(json.dumps(v,sort_keys=True,separators=(',',':')).encode())
def probe(code,name):
 code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)\n"+code
 compile(code,'<Native525-vtsubp-installation-audit>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"'
 assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
 (OUT/(name+'_probe.py')).write_text(code,encoding='utf-8')
 p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
 save(name+'_transport.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace'),command_bytes=len(cmd.encode())))
 assert p.returncode==0,'read-only audit failed; no retry'
 v=json.loads(p.stdout);save(name+'.json',v);return v
def main():
 for r in load(T/'local_artifact_sha256_index_v1.json')['files']:assert record(Path(r['path']))==r
 mp=T/'SBC_NRHBS_C_native525_vtsubp_install_mapping_v1.json';m=load(mp)
 qp=HERE/'SBC_NRHBS_C_native525_execution_request_vtsubp_v1.json';q=load(qp);assert sha(qp.read_bytes())==m['request_sha256']
 prior=load(HERE/'installation_attempt_v1/installation_receipt_v1.json');assert prior['status']=='NATIVE525_NO_OVERWRITE_INSTALLATION_COMPLETE' and prior['mapping_sha256']==sha(mp.read_bytes()) and not prior['training_started']
 assert sha(mp.read_bytes())=='3c4912af3f9b30d0e81a4ae1e31e8a029fb01aff5eba6425977f16276ee74a96' and m['request_sha256']=='a5ab68cf24717d981ccd411273f31ee47ada448632cbf4c9774398088d8a67c4'
 assert q['fold']=='C' and q['schema']=='bcsp-sbc-C-native525-v1' and q['identity']==m['identity']
 assert len(m['files'])==4 and len(m['reused_assets'])==168 and q['counts']['forward']==525 and all(v==0 for k,v in q['counts'].items() if k!='forward')
 OUT.mkdir()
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
root=clean(__ROOT__);p=clean(root/'SBC_NRHBS_C_native525_execution_request_vtsubp_v1.json');s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==68038
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==__REQUEST_SHA__;q=json.loads(b)
'''.replace('__ROOT__',repr(m['new_install_root'])).replace('__REQUEST_SHA__',repr(m['request_sha256']))
 inventory=prefix+'''st=root.lstat();assert stat.S_ISDIR(st.st_mode) and st.st_uid==1000 and stat.S_IMODE(st.st_mode)==493
files=[q['bindings'][k] for k in ('worker','scope','matrix')]+[dict(path=q['control_paths'][0],bytes=len(b),sha256=hashlib.sha256(b).hexdigest())]
assert len(files)==len({r['path'] for r in files})==4
assert sorted(str(p) for p in root.iterdir())==sorted(r['path'] for r in files)
observed=[exact(r) for r in files];assert all(r['uid']==1000 and r['nlink']==1 and r['mode']==420 for r in observed)
absent=q['control_paths'][1:]+[q['output']]
for x in absent:assert not os.path.lexists(clean(x))
assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized']
print(json.dumps(dict(root=str(root),root_uid=st.st_uid,root_mode=stat.S_IMODE(st.st_mode),root_mtime_ns=st.st_mtime_ns,files=observed,subdirectories=[],absent=absent)))
'''
 before=probe(inventory,'inventory_before')
 assert [{k:r[k] for k in ('path','bytes','sha256')} for r in before['files']]==[dict(path=r['target'],bytes=r['bytes'],sha256=r['sha256']) for r in m['files']]
 assets=prefix+'''refs={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in q['reused_assets']};assert len(refs)==len(q['reused_assets'])==168
for p,r in refs.items():exact(dict(path=p,**r))
print(json.dumps(dict(count=len(refs),manifest_sha256=hashlib.sha256(json.dumps(refs,sort_keys=True,separators=(',',':')).encode()).hexdigest())))
'''
 a=probe(assets,'reused168_fresh_hashes');assert a==dict(count=168,manifest_sha256=digest(m['reused_assets']))
 uploads=[dict(m['upload'])]
 for suffix in ('.sha256','.size'):
  p=T/(Path(m['upload']['path']).name+suffix);r=record(p);uploads.append(dict(r,path='/home/jovyan/'+p.name))
 u=probe(prefix+'rows='+repr(uploads)+"\nprint(json.dumps([exact(r) for r in rows]))\n",'upload_and_checksums_fresh_hashes')
 assert [{k:r[k] for k in ('path','bytes','sha256')} for r in u]==uploads
 after=probe(inventory,'inventory_after');assert before==after
 save('verified_reused_asset_manifest_v1.json',m['reused_assets'])
 receipt=dict(status='FORMAL_READONLY_POST_INSTALLATION_FREEZE_AUDIT_PASS',stage='N_R_H_B_S_FoldC_Native525_vtsubp_v1',identity=dict(hostname=q['identity']['hostname'],uid=q['identity']['uid']),
  installed_files_hash_verified=4,directories_verified=1,exact_file_directory_inventory=True,installed_files_single_link_owner_mode_verified=True,
  reused_assets_fresh_hash_verified=168,reused_manifest_sha256=a['manifest_sha256'],upload_archive_fresh_hash_verified=True,checksum_files_byte_verified=2,
  total_fresh_file_hashes=175,before_after_inventory_identical=True,output_authorization_runtime_absent=True,request_sha256=m['request_sha256'],mapping_sha256=sha(mp.read_bytes()),
  historical_mother_device_difference_disclosed=True,current_four_FC_arms_same_device_evidence_bound=True,new_device_CUDA_preflight_performed=False,request_status=q['status'],future_execution_counts=q['counts'],execution_authorized=False,training_authorized=False,remote_writes=0,model_imports=0,CUDA_calls=0,
  scope_note='Independent fresh file reads and before/after inventory; installation instant-read hashes do not substitute for this audit.',
  limitation='Snapshot only; revalidate resources, identity and frozen assets before separately authorized Native525 prediction.')
 save('post_installation_freeze_receipt_v1.json',receipt)
 save('evidence_sha256_index_v1.json',dict(files=[record(p) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
 for r in load(OUT/'evidence_sha256_index_v1.json')['files']:assert record(Path(r['path']))==r
 print(json.dumps(dict(status=receipt['status'],installed=4,directories=1,reused=168,total_hashes=175,training_started=False,prediction_started=False)))
if __name__=='__main__':main()
