"""Read-only remote collection for formal SBC15 audit; no CUDA/model imports."""
from pathlib import Path,PurePosixPath
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent
PREP=HERE
OUT=PREP/'post_collection_freeze_audit_v1'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(name,obj):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2,ensure_ascii=False)
def probe(code,name):
    code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)\n"+code
    compile(code,'<read-only-pilot-freeze>','exec')
    encoded=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+encoded+'\')))"'
    assert len(cmd.encode())<=2048
    (OUT/(name+'_probe.py')).open('x',encoding='utf-8').write(code)
    p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
    if p.returncode:
        save(name+'_failure.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace')[-3000:],stderr=p.stderr.decode('utf-8','replace')[-3000:]))
        raise RuntimeError('read-only evidence probe failed; no retry')
    result=json.loads(p.stdout);save(name+'.json',result);return result
def main():
    qp=PREP/'SBC_C1_remaining300_execution_request_vtsubp_v1.json'
    assert sha(qp.read_bytes())=='92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93'
    q=load(qp);mp=PREP/'transport_vtsubp_v1/SBC_C1_remaining300_vtsubp_install_mapping_v1.json'
    assert sha(mp.read_bytes())=='418a1af0e198140ee8e039947170032912c1f6b9037c651910f41f77364bedca'
    m=load(mp);OUT.mkdir(exist_ok=False);(OUT/'downloaded').mkdir()
    def snapshot(name):
        code='''import json,stat,hashlib,time
from pathlib import Path
root=Path(OUTPUT);assert root.resolve(strict=True)==root
todo=[root];files=[];dirs=[];total=0;nodes=0;start=time.monotonic()
while todo:
 p=todo.pop();nodes+=1;assert nodes<=2048 and time.monotonic()-start<20
 assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert st.st_uid==1000
 if stat.S_ISDIR(st.st_mode):dirs.append(str(p.relative_to(root)));todo.extend(p.iterdir())
 else:
  assert stat.S_ISREG(st.st_mode) and st.st_nlink==1
  total+=st.st_size;assert total<=2147483648
  h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  files.append(dict(relative_path=str(p.relative_to(root)),bytes=st.st_size,sha256=h.hexdigest(),mtime_ns=st.st_mtime_ns))
print(json.dumps(dict(files=sorted(files,key=lambda x:x['relative_path']),directories=sorted(dirs),total_bytes=total)))
'''.replace('OUTPUT',repr(q['output']))
        return probe(code,name)
    before=snapshot('artifact_snapshot_before')
    expected={r['case_id']+'.npz' for r in q['cases']}|{'completion.json','events.jsonl'}
    at_root={r['relative_path'] for r in before['files'] if '/' not in r['relative_path']}
    assert at_root==expected
    roots={'TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'}
    assert {d.split('/')[0] for d in before['directories'] if d!='.'}==roots
    for row in before['files']:
        rel=PurePosixPath(row['relative_path'])
        assert rel.parts[0] in roots or row['relative_path'] in expected
        if row['relative_path'] not in expected:continue
        assert row['bytes']<=4194304
        dest=(OUT/'downloaded'/row['relative_path']).resolve()
        wsllocal='/mnt/'+dest.drive[0].lower()+'/'+dest.relative_to(dest.anchor).as_posix()
        p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','get','--timeout','25',
            q['output']+'/'+row['relative_path'],wsllocal],capture_output=True,timeout=35)
        assert p.returncode==0,(row['relative_path'],p.stdout.decode('utf-8','replace')[-2000:])
        assert dest.stat().st_size==row['bytes'] and sha(dest.read_bytes())==row['sha256']
        if row['relative_path'].endswith('.json') or len(list((OUT/'downloaded').glob('*.npz')))%25==0:print('READ_BACK_CACHES',len(list((OUT/'downloaded').glob('*.npz'))),'/300',flush=True)
    controls=[]
    for name in q['control_paths'][1:]:
        p=PREP/'remaining300_execution_attempt_v1'/Path(name).name;b=p.read_bytes()
        controls.append(dict(path=name,bytes=len(b),sha256=sha(b)))
    code='''import json,hashlib,stat
from pathlib import Path
p=Path(REQ);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==HASH;q=json.loads(b)
rows=q['reused_assets']+[q['bindings']['worker']]+[r['labels'] for r in q['cases']]+[dict(path=REQ,bytes=len(b),sha256=HASH)]+CONTROLS
assert len(rows)==len({r['path'] for r in rows})==713
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 end=p.lstat();assert (st.st_ino,st.st_size,st.st_mtime_ns)==(end.st_ino,end.st_size,end.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=713)))
'''.replace('REQ',repr(q['control_paths'][0])).replace('HASH',repr(m['request_sha256'])).replace('CONTROLS',repr(controls))
    assert probe(code,'frozen_sources_inputs_labels_pilot_controls')==dict(verified=713)
    code='''import json,time
from pathlib import Path
needle=NEEDLE.encode();hits=[];denied=0;raced=0;scanned=0;total=0;start=time.monotonic()
paths=list(Path('/proc').iterdir());assert len(paths)<8192
for p in paths:
 if not p.name.isdigit() or int(p.name)==os.getpid():continue
 assert time.monotonic()-start<10;scanned+=1
 try:
  with (p/'cmdline').open('rb') as f:b=f.read(65537)
  assert len(b)<=65536;total+=len(b);assert total<=8388608
  if needle in b:hits.append(dict(pid=int(p.name)))
 except PermissionError:denied+=1
 except (FileNotFoundError,ProcessLookupError):raced+=1
print(json.dumps(dict(scope='current container visible procfs',hits=hits,denied=denied,raced=raced,scanned=scanned)))
'''.replace('NEEDLE',repr(q['control_paths'][0]))
    process=probe(code,'worker_process_state');assert not process['hits'] and process['denied']==0
    after=snapshot('artifact_snapshot_after');assert before==after
    save('collection_receipt_v1.json',dict(status='READONLY_EVIDENCE_COLLECTION_COMPLETE_PENDING_CPU_AUDIT',
        downloaded_files=len(expected),downloaded_cache_files=300,source_asset_control_hashes_verified=713,
        artifact_snapshots_identical=True,visible_worker_processes=0,remote_writes=0,
        full_model_forwards=0,new_GPU_calls=0))
    print('READONLY_COLLECTION_COMPLETE',len(expected),flush=True)
if __name__=='__main__':main()
