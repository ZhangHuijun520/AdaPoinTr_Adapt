import os,sys,socket,json,hashlib,tarfile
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
p=clean('/home/jovyan/SBC_P0c_remaining300_mt93wz_transport_v1.tar.gz');assert p.stat().st_size==22469957 and sha(p)=='6d63aae4bfcbf3235242ef293ece7ea0e1a2c397f5d08f0caa8c6185bd874983'
for suffix,digest in [('.sha256', '42b2f2dab7a9eb440f704e41a8eef854d0cdcdb9077c788b77611648b7b7171f'), ('.size', '7ede3edeb476743c51f616e1900e74477229e8ab49b3c5072652413d1537d80c')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_P0c_remaining300_execution_request_mt93wz_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='ca4191b6b92910377b489bcc86f117fa7c5d8a972e8af1ce7c0e9ef46fac0ff7'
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
for k in ('constructor','native','stats'):add(q['bindings'][k])
for x in [q['pilot']['completion'],*q['pilot']['caches']]:add(x)
assert len(refs)==373
for path,x in refs.items():exact(dict(x,path=path))
print(json.dumps(dict(stage='all373_assets_verified')),flush=True)
