import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,stat
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_isolated_preflight_v3/utils/pointnet2_utils.py', 'bytes': 4275, 'sha256': '6e814a64b244d018047ffefa92004dd4e59fc941145476af1424aae1742c43ec'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_isolated_preflight_v3/utils/registry.py', 'bytes': 11111, 'sha256': 'a7c49418d587ae84778390b67a50c2bd98cbc93da2e0a506e6d309b5c159ecf7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_training_foldc_8192_seed0_v1/static_training_config_v1.json', 'bytes': 2024, 'sha256': '86dbbb7b216a932209abd446bdd28408ad5327433834336f2584b087c1b35647'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lqi_cuda_20261111_v1/bcsp_lqi_decoder_v1.py', 'bytes': 6053, 'sha256': '92a52949ec037edd13bac7bfae7395bfafad84c5ffc204e1d178ea1f68507ea8'}]
out=[]
for r in rows:
 p=Path(r['path']); item=dict(expected=r,exists=os.path.lexists(p))
 if p.is_file() and not any(x.is_symlink() for x in (p,*p.parents)):
  a=p.stat();h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  b=p.stat();item.update(bytes=b.st_size,sha256=h.hexdigest(),stable=(a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_ino,b.st_size,b.st_mtime_ns))
  item['match']=item['stable'] and item['bytes']==r['bytes'] and item['sha256']==r['sha256']
 else:item['match']=False
 out.append(item)
print(json.dumps(dict(files=out)))
