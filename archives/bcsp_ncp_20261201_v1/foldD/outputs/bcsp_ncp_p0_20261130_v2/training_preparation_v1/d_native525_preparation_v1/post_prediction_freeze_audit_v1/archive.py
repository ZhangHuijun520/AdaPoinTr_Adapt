
import hashlib as H,json,os,socket
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-o1g2ql-0',1000)
def h(b):return H.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents));return p
def raw(p):
 p=clean(p);assert p.is_file();return p.read_bytes()
def J(p):return json.loads(raw(p))
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_D_native525_20261201_v1/NCP_NRSKT_D_native525_execution_request_v1.json')
b=raw(p);qh=h(b);assert qh=='09dc894592b2fd1762cfbb9cae251e4c7ca0057a3537029bc5f5957feebc0d2e';q=json.loads(b);o=clean(q['output'])
def bound(k):
 r=q['bindings'][k];b=raw(r['path']);assert len(b)==r['bytes'] and h(b)==r['sha256'];return json.loads(b)

import subprocess
pane=subprocess.check_output(['tmux','list-panes','-t','=ncp_D_Native525_o1g2ql_v1','-F','#{pane_dead} #{pane_dead_status}'],timeout=8).decode().strip()
assert pane=='1 0',pane
assert not os.path.lexists(o/'failure.json')
c=J(o/'completion.json');assert c['status']=='PREDICTIONS_ARCHIVED_AWAITING_FREEZE_AUDIT' and c['counts']==q['counts'] and c['request_sha256']==qh
a=c['archive'];assert a['name']=='NCP_NRSKT_D_native525.tar.gz' and a['member_listing']=='archive_members.json' and a['members']==530
rows=[]
for name,n,d in [(a['name'],a['bytes'],a['sha256']),(a['member_listing'],None,a['member_listing_sha256'])]:
 b=raw(o/name);assert h(b)==d and (n is None or len(b)==n)
 side=raw(o/(name+'.sha256'));assert side.decode().split()==[d,name]
 rows.extend([dict(name=name,bytes=len(b),sha256=d),dict(name=name+'.sha256',bytes=len(side),sha256=h(side))])
files=[raw(v) for v in q['control_paths']]
a1,r=map(json.loads,files[1:]);ctrl=list(map(h,files))
assert a1['request_sha256']==r['request_sha256']==qh and a1['explicit_user_authorization'] is True and r['authorization_sha256']==ctrl[1]
print(json.dumps(dict(exit_code=0,download_files=rows,controls_sha256=ctrl,completion_sha256=h(raw(o/'completion.json')),seconds=c['seconds'],counts=c['counts'])))
