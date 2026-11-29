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
