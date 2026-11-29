import os,socket,sys
assert (socket.gethostname(),os.getuid(),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0',1000,'3.10.20')
import json,hashlib,stat
from pathlib import Path
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/SBC_C1_pilot15_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375';q=json.loads(b)
r=q['parent']['fold'];p=clean(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
f=json.loads(b)['folds']['C'];ids=[r['case_id'] for r in q['cases']]
assert len(ids)==15 and len({r['source_id'] for r in q['cases']})==15 and set(ids)<=set(f['train_case_ids']) and not set(ids)&set(f['dev_case_ids'])
print(json.dumps(dict(cases=15,distinct_training_sources=15,development_excluded=True)))
