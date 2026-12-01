import os,socket,json,hashlib,subprocess,time,shutil,shlex
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
qp=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3/NCP_R_C_FC780_execution_request_v6.json');b=qp.read_bytes();qh=hashlib.sha256(b).hexdigest();assert qh=='d529bcf0df883896f815b36c15c155832b9df736079906212b017c18d531dafc';q=json.loads(b)

assert len(q['reused_assets'])==1314;rr=q['reused_assets']+list(q['bindings'].values());rr=list({r['path']:r for r in rr}.values());assert len(rr)==1315
d='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/OASG_A_D_seed2026112102_a7jkrj_v1/ckpt-last.pth'
if not any(r['path']==d for r in rr):rr.append(dict(path=d,bytes=478859115,sha256='90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048'))
t=time.monotonic();total=0
for r in rr:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'],str(p);h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):h.update(b);total+=len(b);assert time.monotonic()-t<45
 assert h.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
print(json.dumps(dict(status='PASS_C_WORKER_REUSE_AND_D_MOTHER',source_request_sha256=qh,verified_files=len(rr),verified_paths_digest=hashlib.sha256(json.dumps(sorted((x['path'],x['bytes'],x['sha256']) for x in rr),separators=(',',':')).encode()).hexdigest(),D_mother=d,hashed_bytes=total,seconds=time.monotonic()-t)))