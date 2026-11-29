import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import importlib.metadata as md,ast
site=Path('/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages')
versions={}
for dist in md.distributions(path=[str(site)]):
 name=dist.metadata.get('Name','').lower()
 if name in ('torch','numpy','timm','scipy'):versions[name]=dist.version
t=ast.parse((site/'torch/version.py').read_bytes());cuda=None
for x in t.body:
 if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id=='cuda' for y in x.targets):cuda=ast.literal_eval(x.value)
print(json.dumps(dict(versions=versions,torch_cuda_version=cuda,model_imports=0)))
