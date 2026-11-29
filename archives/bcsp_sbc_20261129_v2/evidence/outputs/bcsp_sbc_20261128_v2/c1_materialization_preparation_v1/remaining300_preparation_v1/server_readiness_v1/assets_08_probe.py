import os,socket,sys,json,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0', 1000, '/opt/conda/envs/adapointr-mamba/bin/python3.10', '3.10.20')
def exact(r):
 p=Path(r['path']);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 t=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
 return dict(r,verified=True)
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_p2_20261124_v1/bcsp_oasg_head_v1.py', 'bytes': 2508, 'sha256': 'ee92fbca3ee04bfde3c2921526bef640ca6151354acfa64029beb84b6c7b5d93'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_p2_20261124_v1/oasg_p2_worker_v1.py', 'bytes': 13035, 'sha256': '1622238a71861c842617733c9d5e1c47a1bb22b02491f0e0a48369997d651dfb'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_p6_b_c_20261124_v1/bcsp_oasg_entry_foldc_v1.py', 'bytes': 9311, 'sha256': 'fc2b8e8305c259cf89cf213fc384cbfd0f2447f75ce9b37f79b4a773c5d4fc97'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/oasg_sf_native_v2.py', 'bytes': 21010, 'sha256': '0d1f30ac43fb6b5002429100bafd54e117156f9a40989e153aaf3da4c7c9a3d5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/sbc_pilot_support_v1.py', 'bytes': 3102, 'sha256': 'ce0db7b1bc2e3d6b4a9b8b59c714523df39514f7b771f3eab6c8007caa90d13b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2/sbc_constructor_adapter_v1.py', 'bytes': 2718, 'sha256': 'caa4acbecb1ced54289b32fe3a28ce9b5d36157941739593124b1007da044594'}]
print(json.dumps([exact(r) for r in rows]))
