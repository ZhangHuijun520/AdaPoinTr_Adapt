import os,socket,sys,json,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0', 1000, '/opt/conda/envs/adapointr-mamba/bin/python3.10', '3.10.20')
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_FC780_20261129_v1/SBC_R_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369';q=json.loads(b)
rows=q['reused_assets']+list(q['bindings'].values())+[dict(path=str(p),bytes=len(b),sha256='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369')]+[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_FC780_20261129_v1/R_C_authorization_v1.json', 'bytes': 428, 'sha256': '0d56d6d13a6a94c2c9f1ecb302e3affb26b277a1eea6ee8cc053d98a53253c10'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_FC780_20261129_v1/R_C_runtime_v1.json', 'bytes': 228, 'sha256': '6e6ed234f45a8ba3dbde25895d5e14a1356ca5e87872e3bc4f6b073c129062fd'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_R_C_FC780_vtsubp_v1/ckpt-last.pth', 'bytes': 163416154, 'sha256': '5bc30af01f60a3c30ada8571732dfe9a44d375930c54125b2556294439de8a61'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_R_C_FC780_vtsubp_v1/completion.json', 'bytes': 203671, 'sha256': '61ed1651fa9ebbb3a4c5d9a5d046b9b8837271220b4b73d6ee1240885bb8f0f8'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_R_C_FC780_vtsubp_v1/events.jsonl', 'bytes': 1846968, 'sha256': '9d606a5eecdf98cbe6f412e7062cee917afaa11104e21bdc975c00086bfedb79'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_R_C_FC780_vtsubp_v1/initial-FC-state.pth', 'bytes': 1885768, 'sha256': 'a5b64859d44eaa96d4c7bfccc05f8c33994b41895638755a0a842324994251d2'}]
refs={}
for r in rows:
 r={k:r[k] for k in ('path','bytes','sha256')}
 if r['path'] in refs:assert refs[r['path']]==r
 refs[r['path']]=r
rows=sorted(refs.values(),key=lambda r:r['path']);assert len(rows)==1026 and hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()=='b8695f660fb4763f679439df2b239057c795739449c38d4136bc1376b8362a2c'
for r in rows:
 p=clean(r['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 t=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=1026,manifest_sha256='b8695f660fb4763f679439df2b239057c795739449c38d4136bc1376b8362a2c')))
