
import hashlib as H,json,os,socket,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-o1g2ql-0',1000)
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
def h(b):return H.sha256(b).hexdigest()
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_C_native525_20261201_v1/NCP_NRSKT_C_native525_execution_request_v1.json');b=p.read_bytes();assert h(b)=='2217d0d93b1f63443a3d9a313417fd7564035b97bd2bad89d44d5aacf65cd9c0';q=json.loads(b)
def exact(r):
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'],str(p)
 d=H.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):d.update(b)
 t=p.stat();assert d.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns),str(p)
 return p

root=clean(q['install_root']);st=root.stat();assert root.is_dir() and st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o755
rows=[q['bindings'][k] for k in ('worker','scope','matrix')]+[dict(path=str(p),bytes=len(b),sha256=h(b))]
names={Path(r['path']).name for r in rows};assert len(names)==4 and names=={x.name for x in root.iterdir()}
for r in rows:
 f=exact(r);s=f.stat();assert f.parent==root and s.st_uid==1000 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644
absent=q['control_paths'][1:]+[q['output']]
for p in absent:assert not os.path.lexists(clean(p)),p
assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized']
print(json.dumps(dict(files=rows,root=str(root),members=sorted(names),absent=absent,root_mode='0755',file_mode='0644')))
