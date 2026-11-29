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
p=clean('/home/jovyan/SBC_C1_remaining300_vtsubp_transport_v1.tar.gz');assert p.stat().st_size==22549380 and sha(p)=='398c108cb5ada3dd36a8ca9569606b2c287bda2137b5ac27cc7ae865efb67586'
for suffix,digest in [('.sha256', '741030e9668cd86917633857b8c3ddb32bbb480b4449c2e4a877a8bfda147a27'), ('.size', 'e23b766820e668efbd478acceb4281aa38f033b1304c1b905678d0f67d73bcb1')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_C1_remaining300_execution_request_vtsubp_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
files=[q['bindings'][k] for k in ('worker',)]+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0])]
def before():
 for p in (root.parent,clean(q['output']).parent):
  assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
 for p in [root,clean(str(root)+'/labels'),clean(q['output'])]+[clean(x['path']) for x in files]+[clean(x) for x in q['control_paths'][1:]]:assert not os.path.lexists(p),str(p)
 argv=['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--format=csv,noheader,nounits']
 line=subprocess.check_output(argv+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free'],text=True,timeout=8)
 a=[x.strip() for x in line.split(',')];assert a[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
 assert int(a[4])<=r['idle_used_MiB'] and int(a[5])>=r['minimum_start_free_MiB']
 assert not subprocess.check_output(argv+['--query-compute-apps=pid'],text=True,timeout=8).strip()
 v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize;assert free>=r['minimum_disk_bytes']+23115644
 rss=next(int(x.split()[1])*1024 for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('VmRSS:'));assert rss<=r['rss_bytes']
 return [int(a[4]),int(a[5]),free,rss]
print(json.dumps(before()),flush=True)
