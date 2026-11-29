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
p=clean('/home/jovyan/SBC_P0b_constructor_request_mt93wz_supplement_v2.tar.gz');assert p.stat().st_size==12206 and sha(p)=='c460a548eac7d991cc7195468a02f64c4175789df13398584f3f7f09914e34e1'
for suffix,digest in [('.sha256', '19a26204622ee1dc3ef15b49fb7a64a798fd28e9a2a7d45434ee114706b31860'), ('.size', '0cb33833ebf2ddee26e70bb6f9d176c9004d0a9678b38b60a32a876fe7a0ceca')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_P0b_pilot15_execution_request_mt93wz_v2.json').read(131073)
assert hashlib.sha256(raw).hexdigest()=='c785139a4cde429ecabfcd9287e5f616127a8ed70ef2d47cb1908c12e2c61892'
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
for k,x in q['bindings'].items():
 if k!='prefix':add(x)
for c in q['cases']:add(c['labels'])
assert len(refs)==88
for path,x in refs.items():exact(dict(x,path=path))
print(json.dumps(dict(stage='all88_assets_verified')),flush=True)
