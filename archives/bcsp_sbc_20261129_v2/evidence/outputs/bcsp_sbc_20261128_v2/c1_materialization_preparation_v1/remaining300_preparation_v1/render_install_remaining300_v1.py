"""Render exact302-file authorized installer; no remote operations."""
from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'install_C1_pilot15_once_v1.py').read_text(encoding='utf-8')
pairs=[('08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375','92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93'),('0df063c1c3830d91f718dfa35c29190668d5e7eeddd033fd4ad5ebeb04baff7e','418a1af0e198140ee8e039947170032912c1f6b9037c651910f41f77364bedca'),('SBC_C1_pilot15_vtsubp_install_mapping_v1.json','SBC_C1_remaining300_vtsubp_install_mapping_v1.json'),('SBC_C1_pilot15_execution_request_vtsubp_v1.json','SBC_C1_remaining300_execution_request_vtsubp_v1.json'),("len(m['reused_assets'])==75","len(m['reused_assets'])==409"),("[q['bindings'][k] for k in ('worker','prefix','scope')]","[q['bindings']['worker']]"),('len(fs)==19','len(fs)==302'),("prior=D.parent/'native_nrhbs525","prior=D.parents[1]/'native_nrhbs525"),("s=s.replace(\"('worker','scope','matrix')\",\"('worker','prefix','scope')\")","s=s.replace(\"('worker','scope','matrix')\",\"('worker',)\")"),(".replace('==168','==75').replace('all168_assets_verified','all75_assets_verified')",".replace('==168','==409').replace('all168_assets_verified','all409_assets_verified')"),('len(data)<19','len(data)<302'),('len(data)==19','len(data)==302'),('len(files)==19','len(files)==302'),('json.dumps([19,2,','json.dumps([302,2,'),('A_reused75_readonly','A_reused409_readonly'),('all75_assets_verified','all409_assets_verified'),('files=19,directories=2','files=302,directories=2'),('安装19个文件','安装302个文件'),('got==[19,2,H]','got==[302,2,H]'),('reused_assets_freshly_verified=75','reused_assets_freshly_verified=409'),('C1_PILOT15_NO_OVERWRITE_INSTALLATION_COMPLETE','C1_REMAINING300_NO_OVERWRITE_INSTALLATION_COMPLETE')]
for a,b in pairs:
 assert a in s,a;s=s.replace(a,b)
# Add an independent deadline-only read probe before the final resource and write phases.
needle=" c=convert('C_targets_resources_readonly.py')"
assert needle in s
s=s.replace(needle," b=a[:a.index(\"assert len(q['reused_assets'])\")]+\"import time\\nfrom datetime import datetime\\nassert time.time()+q['resources']['wall_seconds']<=datetime.fromisoformat(q['deadline_UTC']).timestamp()\\nprint(json.dumps(dict(deadline_full_budget_pass=True)))\\n\"\n"+needle)
s=s.replace("[('A_reused409_readonly',a),('C_targets_resources_readonly',c)","[('A_reused409_readonly',a),('B_deadline_readonly',b),('C_targets_resources_readonly',c)")
s=s.replace('if j==2:assert last','if j==3:assert last')
s=s.replace("   elif j==1:assert len(got)==4", "   elif j==1:assert got==dict(deadline_full_budget_pass=True)\n   elif j==2:assert len(got)==4")
compile(s,'install_C1_remaining300_once_v1.py','exec')
with (D/'install_C1_remaining300_once_v1.py').open('x',encoding='utf-8') as f:f.write(s)
print('INSTALLER_RENDER_PASS_NO_REMOTE_CALLS')
