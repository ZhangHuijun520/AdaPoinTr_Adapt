"""Independent read-only evidence acquisition for R_C training; no model imports."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'post_training_freeze_audit_v1'
H='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369'
WSL=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(p):return json.loads(p.read_bytes())
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False)
def probe(code,name):
 code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)\n"+code
 compile(code,'<R-D-post-training-readonly>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"';assert len(cmd.encode())<=2048
 (OUT/(name+'_probe.py')).write_text(code,encoding='utf-8')
 p=subprocess.run(WSL+['exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
 if p.returncode:
  save(name+'_failure.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace')[-2000:],stderr=p.stderr.decode('utf-8','replace')[-2000:]));raise RuntimeError('read-only acquisition failed; no retry')
 v=json.loads(p.stdout);save(name+'.json',v);return v
def main():
 qp=HERE/'SBC_R_C_FC780_execution_request_vtsubp_v1.json';assert rec(qp)['sha256']==H;q=load(qp)
 mp=HERE/'transport_vtsubp_v1/SBC_R_C_FC780_vtsubp_install_mapping_v1.json';assert rec(mp)['sha256']=='75548f1754dc263af039a0f19cfd55aaab0691f015183886415fa16895c6f346';m=load(mp)
 assert load(HERE/'training_execution_attempt_v1/execution_call_receipt_v1.json')['status']=='UNIQUE_R_C_FC780_CALL_EXIT_ZERO_AWAITING_FORMAL_FREEZE_AUDIT'
 for r in load(HERE/'C1_shared_request_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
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
  p=HERE/'transport_vtsubp_v1'/(Path(m['upload']['path']).name+suffix);rows.append(dict(rec(p),path=m['upload']['path']+suffix,kind='checksum'))
 for remote in q['control_paths'][1:]:rows.append(dict(rec(HERE/'training_execution_attempt_v1'/Path(remote).name),path=remote,kind='control'))
 assert len(rows)==1025
 # Read the frozen request to reconstruct all installed and reused records; external upload/control hashes are bound locally.
 installed=[r for r in rows if r['kind']=='installed'];extras=[r for r in rows if r['kind'] not in ('installed','reused')]
 code="""import json,hashlib,stat
from pathlib import Path
p=Path(REQ);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==HASH;q=json.loads(b)
rows=[dict(q['bindings'][k],kind='installed') for k in ('worker','core','adapter','loss','contract','order','initial','assets','lambdas','group_budget')]+[dict(path=REQ,bytes=len(b),sha256=HASH,kind='installed')]+[dict(r,kind='reused') for r in q['reused_assets']]+EXTRAS
assert len(rows)==len({r['path'] for r in rows})==1025
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 if r['kind'] in ('installed','control'):assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=1025)))
""".replace('REQ',repr(q['control_paths'][0])).replace('HASH',repr(H)).replace('EXTRAS',repr(extras))
 assert probe(code,'all1025_frozen_hashes')==dict(verified=1025)
 results=rows
 after=snapshot('snapshot_after');assert before==after
 save('evidence_acquisition_receipt_v1.json',dict(status='READONLY_POST_TRAINING_EVIDENCE_ACQUISITION_COMPLETE_PENDING_RECALCULATION',request_sha256=H,
  frozen_files_fresh_hashed=len(results),installed_files=11,reused_files=1009,controls=2,upload_files=3,
  output_files=4,output_snapshots_identical=True,no_live_workers=True,downloaded=[rec(OUT/'downloaded'/n) for n in ('completion.json','events.jsonl')],
  server_writes=0,new_model_calls=0,formal_admission_decision_pending=True))
 print('READONLY_EVIDENCE_ACQUIRED_PENDING_INDEPENDENT_RECALCULATION',flush=True)
if __name__=='__main__':main()
