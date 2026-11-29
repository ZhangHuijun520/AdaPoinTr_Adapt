import os,sys,socket,json,hashlib,tarfile,subprocess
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
p=clean('/home/jovyan/SBC_NS_deployment128_vtsubp_transport_v1.tar.gz');assert p.stat().st_size==19948 and sha(p)=='9b1997018d969a5564614ffd65f39115f20bd148617b0999d1aa509b9cfdf8c7'
for suffix,digest in [('.sha256', 'a35ae5ffe8ffd3a3d9b630b4477841aa9f6b4f0eef9be7e3d559c3ddeb1758e9'), ('.size', '8f95608612910b89c9913154342cd976363be62af3d9f34cd7a74dbc916b9e5e')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_NS_deployment128_execution_request_vtsubp_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='418eeb006b144d9fa25b1fd6d860f056982428c49c0304be3fe4d118491b7de7'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
files=[q['bindings'][k] for k in ('core','worker','scope')]+[dict(path=q['control_paths'][0])]
def before():
 for p in (root.parent,clean(q['output']).parent):
  assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
 for p in [root,clean(q['output'])]+[clean(x['path']) for x in files]+[clean(x) for x in q['control_paths'][1:]]:assert not os.path.lexists(p),str(p)
 argv=['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--format=csv,noheader,nounits']
 line=subprocess.check_output(argv+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free'],text=True,timeout=8)
 a=[x.strip() for x in line.split(',')];assert a[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
 assert int(a[4])<=r['idle_used_MiB'] and int(a[5])>=r['minimum_start_free_MiB']
 assert not subprocess.check_output(argv+['--query-compute-apps=pid'],text=True,timeout=8).strip()
 v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize;assert free>=r['minimum_disk_bytes']+93210
 rss=next(int(x.split()[1])*1024 for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('VmRSS:'));assert rss<=r['rss_bytes']
 return [int(a[4]),int(a[5]),free,rss]
print(json.dumps(before()),flush=True)
