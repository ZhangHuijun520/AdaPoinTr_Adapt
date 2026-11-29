import os,socket,sys,json,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0', 1000, '/opt/conda/envs/adapointr-mamba/bin/python3.10', '3.10.20')
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_remaining300_20261129_v1/SBC_C1_remaining300_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93';q=json.loads(b)
p=clean(q['output']+'/completion.json');b=p.read_bytes();assert len(b)==1993021 and hashlib.sha256(b).hexdigest()=='25dc9e023b51eb032cb674cf22bf267d5b3077b4e90e31b9b5a4a03480b26647';c=json.loads(b)
assert c['request_sha256']=='92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93' and c['status']=='FULL315_JOINT_SUPPORT_PASS' and c['state_before']==c['state_after']
rows=q['reused_assets']+[r['labels'] for r in q['cases']]
for r in c['cases_new300']:
 p=clean(q['output']+'/'+r['cache_file']);rows.append(dict(path=str(p),bytes=p.stat().st_size,sha256=r['cache_sha256']))
refs={}
for r in rows:
 if r['path'] in refs:assert refs[r['path']]==r
 refs[r['path']]=r
rows=sorted(refs.values(),key=lambda r:r['path']);assert len(rows)==1009 and hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()=='329dab08da5848cdb83e5078e8fae437813af0f58ff12d8a2a13debd3755d849'
for r in rows:
 p=clean(r['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 t=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=1009,manifest_sha256='329dab08da5848cdb83e5078e8fae437813af0f58ff12d8a2a13debd3755d849')))
