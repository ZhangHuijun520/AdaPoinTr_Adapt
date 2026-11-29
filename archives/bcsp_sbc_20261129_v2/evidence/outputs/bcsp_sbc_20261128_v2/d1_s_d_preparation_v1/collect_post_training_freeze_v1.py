"""Independent read-only evidence acquisition for S_D training; no model imports."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'post_training_freeze_audit_v1'
H='dad6ae3344756914c4f7ceaa70b3fbec1ed4f63e3454dd75285cbe2532359aad'
WSL=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(p):return json.loads(p.read_bytes())
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False)
def probe(code,name):
 code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)\n"+code
 compile(code,'<S-D-post-training-readonly>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"';assert len(cmd.encode())<=2048
 (OUT/(name+'_probe.py')).write_text(code,encoding='utf-8')
 p=subprocess.run(WSL+['exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
 if p.returncode:
  save(name+'_failure.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace')[-2000:],stderr=p.stderr.decode('utf-8','replace')[-2000:]));raise RuntimeError('read-only acquisition failed; no retry')
 v=json.loads(p.stdout);save(name+'.json',v);return v
def main():
 qp=HERE/'SBC_S_D_FC780_execution_request_mt93wz_v1.json';assert rec(qp)['sha256']==H;q=load(qp)
 mp=HERE/'transport_mt93wz_v1/SBC_S_D_FC780_mt93wz_install_mapping_v1.json';assert rec(mp)['sha256']=='72be54f216fe030a50a7baeff35ddfe8633f7b3b9d17a56877498a0f30cb22ef';m=load(mp)
 assert load(HERE/'training_execution_attempt_v1/execution_call_receipt_v1.json')['status']=='UNIQUE_S_D_FC780_CALL_EXIT_ZERO_AWAITING_FORMAL_FREEZE_AUDIT'
 for r in load(HERE/'S_D_request_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 OUT.mkdir();(OUT/'downloaded').mkdir()
 def snapshot(name):
  code='''import json,hashlib,stat
from pathlib import Path
root=Path(ROOT);install=Path(INSTALL)
def clean(p):
 assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 return p
files=[];dirs=[];total=0
for p in [root,*root.rglob('*')]:
 clean(p);s=p.lstat();assert s.st_uid==1000
 if stat.S_ISDIR(s.st_mode):dirs.append(dict(path=str(p.relative_to(root)),mtime_ns=s.st_mtime_ns))
 else:
  assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and len(files)<200 and s.st_size<=536870912
  total+=s.st_size;assert total<=2147483648
  files.append(dict(path=str(p.relative_to(root)),bytes=s.st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),mtime_ns=s.st_mtime_ns))
clean(install);entries=list(install.iterdir());assert sorted(p.name for p in entries)==NAMES
for p in entries:
 s=clean(p).lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==1000 and s.st_nlink==1
live=[]
for p in Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:b=(p/'cmdline').read_bytes().split(bytes([0]))
 except (FileNotFoundError,PermissionError,ProcessLookupError):continue
 if any(x.decode('utf-8','replace') in WORKERS for x in b):live.append(int(p.name))
assert not live
print(json.dumps(dict(files=sorted(files,key=lambda x:x['path']),directories=sorted(dirs,key=lambda x:x['path']),total_bytes=total,live_worker_pids=live,install_files=sorted(str(p) for p in entries))))
'''
  for k,v in dict(ROOT=repr(q['output']),INSTALL=repr(q['install_root']),NAMES=repr(sorted([Path(r['target']).name for r in m['files']]+[Path(p).name for p in q['control_paths'][1:]])),WORKERS=repr([q['bindings'][k]['path'] for k in ('worker','launcher')])).items():code=code.replace(k,v)
  return probe(code,name)
 before=snapshot('snapshot_before');observed={r['path']:r for r in before['files']}
 assert set(observed)=={'completion.json','events.jsonl','initial-FC-state.pth','ckpt-last.pth'}
 assert {r['path'] for r in before['directories']}=={'.','TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'}
 for name in ('completion.json','events.jsonl'):
  p=OUT/'downloaded'/name;win=str(p.resolve()).replace('\\','/');dest='/mnt/'+win[0].lower()+win[2:]
  result=subprocess.run(WSL+['get','--timeout','25',q['output']+'/'+name,dest],capture_output=True,timeout=35)
  assert result.returncode==0,result.stderr
  r=rec(p);assert (r['bytes'],r['sha256'])==(observed[name]['bytes'],observed[name]['sha256'])
 rows=[dict(path=r['target'],bytes=r['bytes'],sha256=r['sha256'],kind='installed') for r in m['files']]+[dict(r,kind='reused') for r in q['reused_assets']]+[dict(m['upload'],kind='upload')]
 for suffix in ('.sha256','.size'):
  p=HERE/'transport_mt93wz_v1'/(Path(m['upload']['path']).name+suffix);rows.append(dict(rec(p),path=m['upload']['path']+suffix,kind='checksum'))
 for remote in q['control_paths'][1:]:rows.append(dict(rec(HERE/'training_execution_attempt_v1'/Path(remote).name),path=remote,kind='control'))
 assert len(rows)==1070 and len({r['path'] for r in rows})==1070
 extra=[r for r in rows if r['kind'] not in ('reused','installed')]
 code="import json,hashlib,stat\nfrom pathlib import Path\np=Path(__REQUEST__);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==__HASH__;q=json.loads(b)\nrows=[dict(r,kind='reused') for r in q['reused_assets']]+[dict(q['bindings'][k],kind='installed') for k in ('worker','R_credential','H_credential','B_credential')]+[dict(path=str(p),bytes=len(b),sha256=__HASH__,kind='installed')]+__EXTRA__\nassert len(rows)==len({r['path'] for r in rows})==1070\nfor r in rows:\n p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))\n st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)\n if r['kind'] in ('installed','control'):assert st.st_uid==1000 and st.st_nlink==1\n h=hashlib.sha256()\n with p.open('rb') as f:\n  for b in iter(lambda:f.read(1048576),b''):h.update(b)\n assert h.hexdigest()==r['sha256'],str(p)\nrefs=sorted(rows,key=lambda r:r['path'])\nprint(json.dumps(dict(count=len(refs),manifest_sha256=hashlib.sha256(json.dumps(refs,sort_keys=True,separators=(',',':')).encode()).hexdigest())))\n"
 for k,v in dict(__REQUEST__=repr(q['control_paths'][0]),__HASH__=repr(H),__EXTRA__=repr(extra)).items():code=code.replace(k,v)
 result=probe(code,'all1070_frozen_files_fresh_hashes')
 expected=hashlib.sha256(json.dumps(sorted(rows,key=lambda r:r['path']),sort_keys=True,separators=(',',':')).encode()).hexdigest()
 assert result==dict(count=1070,manifest_sha256=expected)
 save('fresh_hash_manifest_v1.json',dict(files=rows,manifest_sha256=expected));results=rows
 after=snapshot('snapshot_after');assert before==after
 save('evidence_acquisition_receipt_v1.json',dict(status='READONLY_POST_TRAINING_EVIDENCE_ACQUISITION_COMPLETE_PENDING_RECALCULATION',request_sha256=H,
  frozen_files_fresh_hashed=len(results),installed_files=5,reused_files=1060,controls=2,upload_files=3,
  output_files=4,output_snapshots_identical=True,no_live_workers=True,downloaded=[rec(OUT/'downloaded'/n) for n in ('completion.json','events.jsonl')],
  server_writes=0,new_model_calls=0,formal_admission_decision_pending=True))
 print('READONLY_EVIDENCE_ACQUIRED_PENDING_INDEPENDENT_RECALCULATION',flush=True)
if __name__=='__main__':main()
