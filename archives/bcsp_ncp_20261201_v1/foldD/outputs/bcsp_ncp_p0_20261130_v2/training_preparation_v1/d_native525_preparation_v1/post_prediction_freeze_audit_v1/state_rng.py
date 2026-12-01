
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

s=bound('scope');a=raw(o/'inference_complete.json');v=json.loads(a)
start=J(o/'started.json');c=J(o/'completion.json')
assert start['request_sha256']==v['request_sha256']==c['request_sha256']==qh
assert start['counts']==v['counts']==c['counts']==q['counts'] and v['paired_cases']==105
assert v['status']=='NCP_NATIVE525_COMPLETE' and [r['arm'] for r in v['states']]==q['arms']
rows=[]
for r in v['states']:
 b=r['before'];assert b==r['after'] and r['forwards']==105
 assert set(b)=={'state','buffers','modes','requires_grad','rng'} and all(not x for x in b['modes'].values()) and all(not x for x in b['requires_grad'].values())
 d=h(json.dumps(b['state'],sort_keys=True,separators=(',',':')).encode())
 assert d==s['full_state_map_sha256'][r['arm']] and len(b['rng'])==64
 rows.append(dict(arm=r['arm'],forwards=105,state_map_sha256=d,rng_sha256=b['rng'],before_after_match=True))
z=raw(o/'resources.jsonl');r=[json.loads(l) for l in z.splitlines()];lim=q['resources']
assert r and all(x['seconds']<=lim['wall_seconds'] and x['rss_bytes']<=lim['rss_bytes'] and x['used_MiB']<=lim['device_used_MiB'] and x['disk_free_bytes']>=lim['minimum_disk_bytes'] and x['output_bytes']<=lim['output_bytes'] for x in r)
peaks=[x['torch_peak_allocated_bytes'] for x in r if x['torch_peak_allocated_bytes'] is not None]
assert len(peaks)==525 and max(peaks)<=lim['torch_peak_bytes']
print(json.dumps(dict(state_rng=rows,inference_sha256=h(a),resources_sha256=h(z),resource_samples=len(r),peak_bytes=max(peaks))))
