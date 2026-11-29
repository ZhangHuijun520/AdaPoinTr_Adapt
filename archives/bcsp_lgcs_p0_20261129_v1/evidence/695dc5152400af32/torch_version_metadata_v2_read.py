import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import ast
p=Path('/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages/torch/version.py'); tree=ast.parse(p.read_bytes()); values={}
for x in tree.body:
 if isinstance(x,ast.Assign):
  for y in x.targets:
   if isinstance(y,ast.Name) and y.id in ('__version__','cuda','hip'):values[y.id]=ast.literal_eval(x.value)
 elif isinstance(x,ast.AnnAssign) and isinstance(x.target,ast.Name) and x.target.id in ('__version__','cuda','hip'):values[x.target.id]=ast.literal_eval(x.value)
print(json.dumps(dict(values=values,metadata_only=True)))
