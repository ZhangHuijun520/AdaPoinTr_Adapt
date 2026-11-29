import os,socket,sys,json,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0', 1000, '/opt/conda/envs/adapointr-mamba/bin/python3.10', '3.10.20')
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2/SBC_C1_pilot15_execution_request_vtsubp_v2.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d';old=json.loads(b)
r=old['parent']['fold'];p=clean(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'];fold=json.loads(b)['folds']['C']
ids=fold['train_case_ids'];pilot=[r['case_id'] for r in old['cases']];new=[x for x in ids if x not in set(pilot)]
assert len(ids)==len(set(ids))==315 and len(new)==300 and len(pilot)==15 and not set(ids)&set(fold['dev_case_ids'])
print(json.dumps(dict(canonical_case_ids_315=ids,new_case_ids_300=new,pilot_case_ids=pilot,train_sources=fold['train_sources'],development_excluded=True)))
