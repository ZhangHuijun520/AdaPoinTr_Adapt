import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,stat
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__frontoorbital_8192.npz', 'bytes': 155819, 'sha256': '60d9f24dbd83644072535cf494fb9a0e351eef6e750c1a28cb06bb2a2f24a8c3'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__031__bilateral_8192.npz', 'bytes': 158151, 'sha256': '0172aed7b4fd2ae5fc34792f83bf089ab9cd5a789dedb0b364da384c368eb222'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/OASG_A_D_seed2026112102_a7jkrj_v1/ckpt-last.pth', 'bytes': 478859115, 'sha256': '90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_f0_cuda_20261110_v1/bcsp_mamba_encoder_v1.py', 'bytes': 3546, 'sha256': '5c5d32ccaead239ca4db542a8041f0f81ac1596e8f5c6519788a879642111bd8'}]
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
