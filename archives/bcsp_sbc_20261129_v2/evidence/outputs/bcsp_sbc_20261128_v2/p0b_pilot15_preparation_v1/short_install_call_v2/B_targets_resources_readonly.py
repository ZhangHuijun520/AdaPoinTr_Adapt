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

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_P0b_pilot15_execution_request_mt93wz_v1.json').read(131073)
assert hashlib.sha256(raw).hexdigest()=='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
files=list(q['bindings'].values())+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0])]
def before():
 for p in (root.parent,clean(q['output']).parent):
  assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
 for p in [root,root/'labels',clean(q['output'])]+[clean(x['path']) for x in files]+[clean(x) for x in q['control_paths'][1:]]:assert not os.path.lexists(p),str(p)
 argv=['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--format=csv,noheader,nounits']
 line=subprocess.check_output(argv+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free'],text=True,timeout=8)
 a=[x.strip() for x in line.split(',')];assert a[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
 assert int(a[4])<=r['idle_used_MiB'] and int(a[5])>=r['minimum_start_free_MiB']
 assert not subprocess.check_output(argv+['--query-compute-apps=pid'],text=True,timeout=8).strip()
 v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize;assert free>=r['minimum_disk_bytes']+131072*21
 rss=next(int(x.split()[1])*1024 for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('VmRSS:'));assert rss<=r['rss_bytes']
 return dict(gpu_used_MiB=int(a[4]),gpu_free_MiB=int(a[5]),disk_free_bytes=free,rss_bytes=rss)
print(json.dumps(dict(stage='all_prewrite_conditions_pass',resources=before())),flush=True)
