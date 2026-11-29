import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
roots=['/home/jovyan/datasets','/home/jovyan/adapointr_work/PoinTr/data']
inventory=[]
for root in roots:
 p=Path(root); children=sorted(x.name for x in p.iterdir())[:100] if p.is_dir() else []
 inventory.append(dict(root=root,children=children))
targets=['/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1','/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_v1']
out=[]
for target in targets:
 p=Path(target);out.append(dict(path=target,absent=not os.path.lexists(p),parent_is_dir=p.parent.is_dir(),parent_canonical=p.parent.resolve()==p.parent,parent_writable=os.access(p.parent,os.W_OK|os.X_OK),ancestor_symlinks=[str(x) for x in p.parents if x.is_symlink()]))
print(json.dumps(dict(known_roots=inventory,targets=out)))
