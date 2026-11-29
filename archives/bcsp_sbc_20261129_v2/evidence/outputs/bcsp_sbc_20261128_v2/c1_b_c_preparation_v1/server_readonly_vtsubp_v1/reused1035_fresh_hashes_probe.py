import os,socket,sys,json,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0', 1000, '/opt/conda/envs/adapointr-mamba/bin/python3.10', '3.10.20')
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_C_FC780_20261129_v1/SBC_H_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='8a8006c1ebf34d281e8cb58e44601278df2b3d75c733147f2c7b64849367ce55';q=json.loads(b)
rows=q['reused_assets']+list(q['bindings'].values())+[dict(path=str(p),bytes=len(b),sha256='8a8006c1ebf34d281e8cb58e44601278df2b3d75c733147f2c7b64849367ce55')]+[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_C_FC780_20261129_v1/H_C_authorization_v1.json', 'bytes': 428, 'sha256': '6fb4143b5e61b165503d43ea1a738637c03ebf9fbb86cf18cb1c1c10e1151731'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_C_FC780_20261129_v1/H_C_runtime_v1.json', 'bytes': 228, 'sha256': '9d48674de7560fe2b155b5f01a0e857a0829c074d7e622054e09b780b658a489'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_H_C_FC780_vtsubp_v1/ckpt-last.pth', 'bytes': 163416154, 'sha256': '34c2bbcb18cdcaedbba634b511240ca02860bb36c59f901567e6ecf485ec255c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_H_C_FC780_vtsubp_v1/completion.json', 'bytes': 203672, 'sha256': '2edfb6a064c274e33258db18fe40e536b9e756d991d542d039096782391c043a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_H_C_FC780_vtsubp_v1/events.jsonl', 'bytes': 1877597, 'sha256': 'aa988c4325461a04d8b728a35e76f87c2351ec4238f8bf648bb46b12b4d9c58f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_H_C_FC780_vtsubp_v1/initial-FC-state.pth', 'bytes': 1885768, 'sha256': 'c6bbdb5accdc3f33daead250fe75ab5ba7687a6e01b30ba9e95a17895e82ad90'}]
refs={}
for r in rows:
 r={k:r[k] for k in ('path','bytes','sha256')}
 if r['path'] in refs:assert refs[r['path']]==r
 refs[r['path']]=r
rows=sorted(refs.values(),key=lambda r:r['path']);assert len(rows)==1035 and hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()=='5caaa4251a6891d2300b2f9739333fb229a3f33f253e327498e0708ee1721128'
for r in rows:
 p=clean(r['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 t=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=1035,manifest_sha256='5caaa4251a6891d2300b2f9739333fb229a3f33f253e327498e0708ee1721128')))
