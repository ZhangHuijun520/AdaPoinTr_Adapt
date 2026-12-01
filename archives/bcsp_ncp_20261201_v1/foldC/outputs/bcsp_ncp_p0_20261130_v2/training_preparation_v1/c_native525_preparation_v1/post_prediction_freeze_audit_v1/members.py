
import hashlib as H,json,os,socket
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-o1g2ql-0',1000)
def h(b):return H.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents));return p
def raw(p):
 p=clean(p);assert p.is_file();return p.read_bytes()
def J(p):return json.loads(raw(p))
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_C_native525_20261201_v1/NCP_NRSKT_C_native525_execution_request_v1.json')
b=raw(p);qh=h(b);assert qh=='2217d0d93b1f63443a3d9a313417fd7564035b97bd2bad89d44d5aacf65cd9c0';q=json.loads(b);o=clean(q['output'])
def bound(k):
 r=q['bindings'][k];b=raw(r['path']);assert len(b)==r['bytes'] and h(b)==r['sha256'];return json.loads(b)

import tarfile
c=J(o/'completion.json')['archive'];manifest=raw(o/'manifest.jsonl')
rows=[json.loads(x) for x in manifest.splitlines()];assert len(rows)==525
pred={r['member']:r for r in rows};assert len(pred)==525
listed=raw(o/'archive_members.json');assert h(listed)==c['member_listing_sha256']
lst=json.loads(listed);exp={r['name']:r for r in lst}
evidence={'started.json','events.jsonl','manifest.jsonl','inference_complete.json','resources.jsonl'}
assert len(lst)==len(exp)==530 and set(exp)==set(pred)|evidence
for n,r in pred.items():
 p=Path(n);assert len(p.parts)==2 and p.parts[0]=='predictions' and p.suffix=='.npz'
 assert (r['bytes'],r['sha256'])==(exp[n]['bytes'],exp[n]['sha256'])
assert {str(p.relative_to(o)) for p in (o/'predictions').iterdir()}==set(pred)
seen=set()
with tarfile.open(clean(o/c['name']),'r:gz') as t:
 for m in t:
  assert m.isreg() and m.name in exp and m.name not in seen
  seen.add(m.name);r=exp[m.name];a=t.extractfile(m).read();b=raw(o/m.name)
  assert m.size==len(a)==len(b)==r['bytes'] and h(a)==h(b)==r['sha256']
assert seen==set(exp)
print(json.dumps(dict(members=len(seen),predictions=len(pred),listing_sha256=h(listed),manifest_sha256=h(manifest),evidence_sha256={k:exp[k]['sha256'] for k in evidence})))
