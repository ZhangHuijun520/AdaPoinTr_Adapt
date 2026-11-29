import os,socket,sys,json,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0', 1000, '/opt/conda/envs/adapointr-mamba/bin/python3.10', '3.10.20')
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/SBC_B_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='97ac6912cf17b06a2d18139832218b1141f83b5821fbe5a8cc76fa4a302bf27d';q=json.loads(b)
rows=q['reused_assets']+list(q['bindings'].values())+[dict(path=str(p),bytes=len(b),sha256='97ac6912cf17b06a2d18139832218b1141f83b5821fbe5a8cc76fa4a302bf27d')]+[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/B_C_authorization_v1.json', 'bytes': 428, 'sha256': '0e8b99f84747ef18d2da6400827488843293fc2978754928f3105ae6a560478f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/B_C_runtime_v1.json', 'bytes': 228, 'sha256': '20225103a8d83b3029f8e5dddfd764106214fa6b9255ad4b75d51fe5fe437f32'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_B_C_FC780_vtsubp_v1/ckpt-last.pth', 'bytes': 163416154, 'sha256': 'b3663e696734b53a35d9bb79365e60769b27c2865dfaeb9cba536fad2ef9618b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_B_C_FC780_vtsubp_v1/completion.json', 'bytes': 203673, 'sha256': '7bd763319bb1d6e3462c34d3cfade0a00e2c8ae34898b681a4e2f87d25ba8067'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_B_C_FC780_vtsubp_v1/events.jsonl', 'bytes': 1875201, 'sha256': 'aa3cb75fc6609f4be2ce90616fb30716eb41dd4f5fed277f0016631d7a46b36c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_B_C_FC780_vtsubp_v1/initial-FC-state.pth', 'bytes': 1885768, 'sha256': '5992c7f5dfc4e0a067ee2f717f136090f9f423b68bb257653ea9333af560e749'}]
refs={}
for r in rows:
 r={k:r[k] for k in ('path','bytes','sha256')}
 if r['path'] in refs:assert refs[r['path']]==r
 refs[r['path']]=r
rows=sorted(refs.values(),key=lambda r:r['path']);assert len(rows)==1045 and hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()=='bfdd6e66ca194a4f94ebf08a13b13fef57cf5604625c1a8501a7f525ee0dfae8'
for r in rows:
 p=clean(r['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 t=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=1045,manifest_sha256='bfdd6e66ca194a4f94ebf08a13b13fef57cf5604625c1a8501a7f525ee0dfae8')))
