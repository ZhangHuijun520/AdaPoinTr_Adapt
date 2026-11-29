import os,socket,sys,json,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0', 1000, '/opt/conda/envs/adapointr-mamba/bin/python3.10', '3.10.20')
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2/SBC_C1_pilot15_execution_request_vtsubp_v2.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d';old=json.loads(b)
r=old['parent']['fold'];p=clean(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'];fold=json.loads(b)['folds']['C']
ids=fold['train_case_ids'];pilot=[r['case_id'] for r in old['cases']];new=[x for x in ids if x not in set(pilot)]
assert len(ids)==len(set(ids))==315 and len(new)==300 and len(pilot)==15 and not set(ids)&set(fold['dev_case_ids'])
import types,time
from datetime import datetime
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_remaining300_20261129_v1');out=clean('/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_remaining300_vtsubp_v1')
targets=[root,root/'labels',out,root/'SBC_C1_remaining300_execution_request_vtsubp_v1.json',root/'sbc_C_remaining300_entry_v1.py',root/'C1_remaining300_authorization_v1.json',root/'C1_remaining300_runtime_v1.json']+[root/'labels'/(cid+'_labels.npz') for cid in new]
assert len(targets)==len(set(targets))==307
for p in targets:assert not os.path.lexists(p),str(p)
for p in (root.parent,out.parent):assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
r=old['parent']['p2_support'];p=clean(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
s=types.ModuleType('C300_readonly_resources');exec(compile(b,str(p),'exec'),s.__dict__)
assert time.time()+old['resources']['wall_seconds']<=datetime.fromisoformat(old['deadline_UTC']).timestamp()
print(json.dumps(dict(new_targets=sorted(str(p) for p in targets),deadline_full_budget_pass=True,canonical_writable_parents=True,resources=s.resources(dict(identity=old['identity'],resources=old['resources']),out,initial=True))))
