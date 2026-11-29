"""Render a new single-attempt caller; no remote operations or scientific changes."""
from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'execute_C1_pilot15_once_v1.py').read_text(encoding='utf-8')
pairs=[('08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375','df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d'),('SBC_C1_pilot15_execution_request_vtsubp_v1.json','SBC_C1_pilot15_execution_request_vtsubp_v2.json'),('transport_vtsubp_v1/SBC_C1_pilot15_vtsubp_install_mapping_v1.json','transport_vtsubp_v2/SBC_C1_pilot15_vtsubp_install_mapping_v2.json'),('0df063c1c3830d91f718dfa35c29190668d5e7eeddd033fd4ad5ebeb04baff7e','0817b8c64cc06bf6fdb52e645e7ac56ca7a24473f049db53aac29408d50e439c'),('f42251b3f5d209b99948114fe59bd39fc4362dec59fa6d6b3945d85747633a42','e4c05460e5beadebe30651170eb634a9b63d16bb5dba274dc53e0ddb64fd4144'),('A_reused75','A_reused92'),('all75_assets_verified','all92_assets_verified'),("[q['bindings'][k] for k in ('worker','prefix','scope')]+[c['labels'] for c in q['cases']]","[q['bindings']['worker']]"),("=={r['path'] for r in files}|{str(root/'labels')}","=={r['path'] for r in files}"),('files_verified=19','files_verified=2'),("['files_verified']==19","['files_verified']==2")]
for a,b in pairs:
 assert a in s,a;s=s.replace(a,b)
assert "root/'labels'" not in s
compile(s,'execute_C1_pilot15_once_v2.py','exec')
with (D/'execute_C1_pilot15_once_v2.py').open('x',encoding='utf-8') as f:f.write(s)
print('STATIC_CALLER_RENDER_PASS')
