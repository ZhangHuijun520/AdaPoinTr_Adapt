
import hashlib as H,json,os,socket
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def sha(b):return H.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents));return p
def read(p):
 p=clean(p);assert p.is_file();return p.read_bytes()
def J(p):return json.loads(read(p))
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3/NCP_R_C_FC780_execution_request_v6.json')
b=read(p);assert sha(b)=='d529bcf0df883896f815b36c15c155832b9df736079906212b017c18d531dafc';q=json.loads(b);o=clean(q['output'])
def bound(k):
 r=q['bindings'][k];b=read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'];return b

import subprocess
pane=subprocess.check_output(['tmux','list-panes','-t','=ncp_R_C_FC780_o1g2ql_v6','-F','#{pane_dead} #{pane_dead_status}'],timeout=8).decode().strip();assert pane=='1 0',pane
names=['ckpt-last.pth','completion.json','events.jsonl','initial-FC-state.pth']
dirs=['HF_HOME','MPLCONFIGDIR','TMPDIR','TRITON_CACHE_DIR','XDG_CACHE_HOME']
assert sorted(x.name for x in o.iterdir())==sorted(names+dirs)
assert all(clean(o/d).is_dir() and not list((o/d).iterdir()) for d in dirs)
def digest(p):
 p=clean(p);s=p.stat();assert p.is_file() and s.st_size<2**31
 h=H.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 t=p.stat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns)
 return dict(file=p.name,bytes=s.st_size,sha256=h.hexdigest())
rows={n:digest(o/n) for n in names}
c=J(o/'completion.json');assert c['request_sha256']==sha(b) and c['checkpoint']==rows['ckpt-last.pth']
e=[json.loads(x) for x in read(o/'events.jsonl').splitlines()]
initial=[x['record'] for x in e if x['event']=='initial_checkpoint'];assert initial==[rows['initial-FC-state.pth']]
assert c['status']=='FC780_TRAINING_COMPLETE_AWAITING_FORMAL_FREEZE_AUDIT'
ctl=[digest(p) for p in q['control_paths']]
a,t=map(J,q['control_paths'][1:]);assert a['explicit_user_authorization'] is True and a['request_sha256']==sha(b)
assert t['authorization_sha256']==ctl[1]['sha256'] and t['request_sha256']==sha(b)
print(json.dumps(dict(files=rows,controls=ctl,empty_directories=dirs,exit_code=0,seconds=c['seconds'],counts=c['counts'])))
