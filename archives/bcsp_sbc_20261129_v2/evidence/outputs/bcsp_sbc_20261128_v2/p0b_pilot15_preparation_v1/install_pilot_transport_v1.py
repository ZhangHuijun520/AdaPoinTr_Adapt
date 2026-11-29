"""One separately authorized no-overwrite installation, no retries/model execution."""
import base64,hashlib,json,subprocess,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
T=HERE/'transport_mt93wz_v1'
OUT=HERE/'installation_attempt_v1'
def h(b):return hashlib.sha256(b).hexdigest()
def save(name,v):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False)
def main():
    idx=json.loads((T/'local_artifact_sha256_index_v1.json').read_bytes())
    for r in idx['files']:
        b=Path(r['path']).read_bytes();assert len(b)==r['bytes'] and h(b)==r['sha256']
    mapping=json.loads((T/'SBC_P0b_pilot15_mt93wz_install_mapping_v1.json').read_bytes())
    verified=json.loads((HERE/'upload_readonly_verification_v1/upload_readonly_receipt_v1.json').read_bytes())
    assert verified['install_mapping_sha256']==h((T/'SBC_P0b_pilot15_mt93wz_install_mapping_v1.json').read_bytes())
    assert verified['request_sha256']==mapping['request_sha256']
    # All remote mutation is explicit below: mkdir twice and exclusive file creation.
    code='''import os,sys,socket,json,hashlib,tarfile,io,stat,subprocess
from pathlib import Path,PurePosixPath
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts
 assert not any(x.is_symlink() for x in (p,*p.parents)),str(p)
 return p
def sha(p):
 s=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):s.update(b)
 return s.hexdigest()
def exact(r):
 p=clean(r['path']);assert p.is_file() and p.stat().st_size==r['bytes'] and sha(p)==r['sha256'],str(p)
 return p
p=clean(UPLOAD);assert p.stat().st_size==UPSIZE and sha(p)==UPSHA
for suffix,digest in CHECKS:
 assert sha(clean(str(p)+suffix))==digest
data={}
with tarfile.open(p,'r:gz') as tar:
 for m in tar:
  n=PurePosixPath(m.name)
  assert m.isfile() and not m.issym() and not m.islnk() and not n.is_absolute() and '..' not in n.parts
  assert n.as_posix()==m.name and m.name not in data and len(data)<21 and m.size<=131072
  data[m.name]=tar.extractfile(m).read(m.size+1);assert len(data[m.name])==m.size
assert len(data)==21
raw=data[REQNAME];assert hashlib.sha256(raw).hexdigest()==REQSHA
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
files=list(q['bindings'].values())+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0],bytes=len(raw),sha256=REQSHA)]
assert len(files)==21 and {str(PurePosixPath(x['path']).relative_to(root)) for x in files}==set(data)
for x in files:
 b=data[str(PurePosixPath(x['path']).relative_to(root))];assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256']
parent=q['parent'];refs={}
def add(x):
 val={k:x[k] for k in ('bytes','sha256')};p=x['path'];assert p not in refs or refs[p]==val;refs[p]=val
for x in parent['dependencies']+parent['provider']+list(parent['implementation'].values())+[parent[k] for k in ('p2_support','parent_scope','static_config')]+[q['checkpoint']]+[c['point'] for c in q['cases']]:add(x)
scope=json.loads(exact(parent['parent_scope']).read_bytes())['bindings'];mr=PurePosixPath(parent['model_root'])
for x in scope['candidate']:add(dict(x,path=str(mr/x['relative_target'])))
for x in scope['isolated_model_project_sources']:add(dict(x,path=str(mr/x['relative_path'])))
add(dict(scope['base_config'],path=str(mr/'base_model.yaml')))
add(dict(path=i['python_realpath'],bytes=PYBYTES,sha256=PYSHA))
assert len(refs)==69
for path,x in refs.items():exact(dict(x,path=path))
print(json.dumps(dict(stage='all69_assets_verified')),flush=True)
def before():
 for p in (root.parent,clean(q['output']).parent):
  assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
 for p in [root,root/'labels',clean(q['output'])]+[clean(x['path']) for x in files]+[clean(x) for x in q['control_paths'][1:]]:assert not os.path.lexists(p),str(p)
 argv=['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--format=csv,noheader,nounits']
 line=subprocess.check_output(argv+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free'],text=True,timeout=8)
 a=[x.strip() for x in line.split(',')];assert a[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
 assert int(a[4])<=r['idle_used_MiB'] and int(a[5])>=r['minimum_start_free_MiB']
 assert not subprocess.check_output(argv+['--query-compute-apps=pid'],text=True,timeout=8).strip()
 v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize;assert free>=r['minimum_disk_bytes']+sum(map(len,data.values()))
 rss=next(int(x.split()[1])*1024 for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('VmRSS:'));assert rss<=r['rss_bytes']
 return dict(gpu_used_MiB=int(a[4]),gpu_free_MiB=int(a[5]),disk_free_bytes=free,rss_bytes=rss)
resources=before();assert p.stat().st_size==UPSIZE and sha(p)==UPSHA
print(json.dumps(dict(stage='all_prewrite_conditions_pass',resources=resources)),flush=True)
os.mkdir(root,0o755);os.mkdir(root/'labels',0o755)
for x in files:
 target=clean(x['path']);assert target.parent.resolve(strict=True)==target.parent
 b=data[str(PurePosixPath(target).relative_to(root))]
 fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 exact(x)
actual={str(x.relative_to(root)) for x in root.rglob('*') if x.is_file()}
assert actual==set(data) and {str(x.relative_to(root)) for x in root.rglob('*') if x.is_dir()}=={'labels'}
print(json.dumps(dict(status='NO_OVERWRITE_INSTALLATION_COMPLETE',files=len(files),directories=2,assets_verified=len(refs),request_sha256=REQSHA,installed=files,model_calls=0)),flush=True)
'''
    py=mapping['reused_assets'][mapping['identity']['python_realpath']]
    substitutions=dict(UPLOAD=repr(mapping['upload']['path']),UPSIZE=str(mapping['upload']['bytes']),
        UPSHA=repr(mapping['upload']['sha256']),REQNAME=repr(Path(mapping['files'][-1]['member']).name),
        REQSHA=repr(mapping['request_sha256']),PYBYTES=str(py['bytes']),PYSHA=repr(py['sha256']),
        CHECKS=repr([(s,h((T/(Path(mapping['upload']['path']).name+s)).read_bytes())) for s in ('.sha256','.size')]))
    for k,v in substitutions.items():code=code.replace(k,v)
    compile(code,'<sbc-install-once>','exec')
    OUT.mkdir(exist_ok=False)
    (OUT/'remote_install_once_v1.py').open('x',encoding='utf-8').write(code)
    compressed=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd=mapping['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+compressed+'\')))"'
    save('local_render_receipt_v1.json',dict(status='STATIC_COMPILE_PASS_SINGLE_CALL',command_bytes=len(cmd.encode()),
        request_sha256=mapping['request_sha256'],mapping_sha256=verified['install_mapping_sha256'],remote_script_sha256=h(code.encode()),
        retry=False,model_calls=0))
    assert len(cmd.encode())<8192
    result=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','55','--',cmd],
        capture_output=True,timeout=65)
    raw=result.stdout.decode('utf-8','replace');(OUT/'remote_stdout.txt').open('x',encoding='utf-8').write(raw)
    (OUT/'remote_stderr.txt').open('x',encoding='utf-8').write(result.stderr.decode('utf-8','replace'))
    if result.returncode:
        save('installation_receipt_v1.json',dict(status='INSTALL_ATTEMPT_FAILED_STOP_NO_RETRY',returncode=result.returncode,model_calls=0,
            next='Read-only actual-state audit required; do not reinstall or delete.'))
        raise RuntimeError('installation failed; no retry')
    lines=[json.loads(line) for line in raw.splitlines() if line.strip()]
    final=lines[-1];assert final['status']=='NO_OVERWRITE_INSTALLATION_COMPLETE'
    assert final['files']==21 and final['directories']==2 and final['assets_verified']==69
    final.update(independent_post_installation_audit_performed=False,execution_authorized=False,
                 mapping_sha256=verified['install_mapping_sha256'])
    save('installation_receipt_v1.json',final)
    print(json.dumps({k:final[k] for k in ('status','files','directories','assets_verified','model_calls')}))
if __name__=='__main__':main()
