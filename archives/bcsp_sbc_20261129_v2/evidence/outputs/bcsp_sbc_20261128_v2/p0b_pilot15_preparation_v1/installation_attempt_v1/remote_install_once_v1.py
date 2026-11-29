import os,sys,socket,json,hashlib,tarfile,io,stat,subprocess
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
p=clean('/home/jovyan/SBC_P0b_pilot15_mt93wz_transport_v1.tar.gz');assert p.stat().st_size==1148395 and sha(p)=='d6439be4d719e9ee8051eff2cb706780ee8961c82030c9ef694b847ea215ac12'
for suffix,digest in [('.sha256', 'fae2f5bdfece3e5003a4bcf5328dd78c7ec5b868b32c4fed063de89f6f867b4b'), ('.size', '59ece069f944393943c68b34af00e1a90d7fbdc47118cb0f530b5877627bbf09')]:
 assert sha(clean(str(p)+suffix))==digest
data={}
with tarfile.open(p,'r:gz') as tar:
 for m in tar:
  n=PurePosixPath(m.name)
  assert m.isfile() and not m.issym() and not m.islnk() and not n.is_absolute() and '..' not in n.parts
  assert n.as_posix()==m.name and m.name not in data and len(data)<21 and m.size<=131072
  data[m.name]=tar.extractfile(m).read(m.size+1);assert len(data[m.name])==m.size
assert len(data)==21
raw=data['SBC_P0b_pilot15_execution_request_mt93wz_v1.json'];assert hashlib.sha256(raw).hexdigest()=='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
files=list(q['bindings'].values())+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0],bytes=len(raw),sha256='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f')]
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
add(dict(path=i['python_realpath'],bytes=17331920,sha256='01b4275dc374dcae51d245bda004daad6d7882d3f5de7f9852567bb7ab83180d'))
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
resources=before();assert p.stat().st_size==1148395 and sha(p)=='d6439be4d719e9ee8051eff2cb706780ee8961c82030c9ef694b847ea215ac12'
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
print(json.dumps(dict(status='NO_OVERWRITE_INSTALLATION_COMPLETE',files=len(files),directories=2,assets_verified=len(refs),request_sha256='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f',installed=files,model_calls=0)),flush=True)
