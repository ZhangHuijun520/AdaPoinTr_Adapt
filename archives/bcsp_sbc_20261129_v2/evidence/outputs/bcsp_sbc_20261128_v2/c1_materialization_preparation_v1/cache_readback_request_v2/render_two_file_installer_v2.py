"""Render installation-only supplemental mapping caller; no remote operations."""
from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'install_C1_pilot15_once_v1.py').read_text(encoding='utf-8')
pairs=[('transport_vtsubp_v1','transport_vtsubp_v2'),('08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375','df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d'),('0df063c1c3830d91f718dfa35c29190668d5e7eeddd033fd4ad5ebeb04baff7e','0817b8c64cc06bf6fdb52e645e7ac56ca7a24473f049db53aac29408d50e439c'),('SBC_C1_pilot15_vtsubp_install_mapping_v1.json','SBC_C1_pilot15_vtsubp_install_mapping_v2.json'),('local_artifact_sha256_index_v1.json','local_artifact_sha256_index_v2.json'),('SBC_C1_pilot15_execution_request_vtsubp_v1.json','SBC_C1_pilot15_execution_request_vtsubp_v2.json'),("==75","==92"),("[q['install_root'],q['install_root']+'/labels']","[q['install_root']]"),("[q['bindings'][k] for k in ('worker','prefix','scope')]+[c['labels'] for c in q['cases']]","[q['bindings']['worker']]"),('len(fs)==19','len(fs)==2'),("prior=D.parent/'native_nrhbs525", "prior=D.parents[1]/'native_nrhbs525"),("s=s.replace(\"('worker','scope','matrix')\",\"('worker','prefix','scope')\")","s=s.replace(\"('worker','scope','matrix')\",\"('worker',)\")"),("        UNREACHABLE","        UNREACHABLE")]
for a,b in pairs[:-1]:
 assert a in s,a;s=s.replace(a,b)
line='  s=s.replace("]+[dict(path=q[\'control_paths\'][0]", "]+[c[\'labels\'] for c in q[\'cases\']]+[dict(path=q[\'control_paths\'][0]")\n'
assert line in s;s=s.replace(line,'')
s=s.replace(".replace('==168','==92').replace('all168_assets_verified','all75_assets_verified')",".replace('==168','==92').replace('all168_assets_verified','all92_assets_verified')")
# The original source replacement literal still contains ==75, since the broad replacement above changed it.
assert 'all92_assets_verified' in s
s=s.replace(" c=c.replace(\"[root,clean(q['output'])]\",\"[root,clean(str(root)+'/labels'),clean(q['output'])]\")\n",'')
s=s.replace(".replace('len(data)<4','len(data)<19').replace('len(data)==4','len(data)==19').replace('len(files)==4','len(files)==19')",".replace('len(data)<4','len(data)<2').replace('len(data)==4','len(data)==2').replace('len(files)==4','len(files)==2')")
for line in [" d=d.replace(\"[root,clean(q['output'])]\",\"[root,clean(str(root)+'/labels'),clean(q['output'])]\")\n"," d=d.replace('os.mkdir(root,0o755)',\"os.mkdir(root,0o755)\\nos.mkdir(root/'labels',0o755)\")\n"]:
 assert line in s;s=s.replace(line,'')
s=s.replace(" d=d.replace('==set()','=={\\'labels\\'}').replace('json.dumps([4,1,','json.dumps([19,2,')"," d=d.replace('json.dumps([4,1,','json.dumps([2,1,')")
s=s.replace('A_reused75_readonly','A_reused92_readonly').replace('all75_assets_verified','all92_assets_verified')
s=s.replace('files=19,directories=2','files=2,directories=1').replace('安装19个文件、创建2个目录','安装2个文件、创建1个目录').replace('got==[19,2,H]','got==[2,1,H]').replace('reused_assets_freshly_verified=75','reused_assets_freshly_verified=92')
assert 'len(data)<19' not in s and 'labels\' for c' not in s and 'files=19' not in s
compile(s,'install_C1_pilot15_two_files_once_v2.py','exec')
with (D/'install_C1_pilot15_two_files_once_v2.py').open('x',encoding='utf-8') as f:f.write(s)
print('RENDERED_INSTALLER_NO_REMOTE_CALLS')
