import os,socket,sys
assert (socket.gethostname(),os.getuid(),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0',1000,'3.10.20')
import json,hashlib,stat
from pathlib import Path
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/SBC_C1_pilot15_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375';q=json.loads(b)
import types,time
from datetime import datetime
sup={'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_p2_20261124_v1/oasg_p2_worker_v1.py', 'bytes': 13035, 'sha256': '1622238a71861c842617733c9d5e1c47a1bb22b02491f0e0a48369997d651dfb'};p=clean(sup['path']);b=p.read_bytes();assert len(b)==sup['bytes'] and hashlib.sha256(b).hexdigest()==sup['sha256']
s=types.ModuleType('C1_v2_readonly_resources');exec(compile(b,str(p),'exec'),s.__dict__)
targets=['/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2/SBC_C1_pilot15_execution_request_vtsubp_v2.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2/C1_pilot15_authorization_v2.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2/C1_pilot15_runtime_v2.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2/sbc_C_pilot15_entry_v2.py']
for x in targets:assert not os.path.lexists(clean(x)),x
for x in ['/home/jovyan/adapointr_work/PoinTr/third_party', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba']:
 p=clean(x);assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
assert time.time()+q['resources']['wall_seconds']<=datetime.fromisoformat(q['deadline_UTC']).timestamp()
print(json.dumps(dict(new_targets_absent=True,canonical_writable_parents=True,deadline_full_budget_pass=True,resources=s.resources(dict(identity=q['identity'],resources=q['resources']),Path('/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2'),initial=True))))
