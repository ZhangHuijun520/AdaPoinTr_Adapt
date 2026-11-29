"""Local rendering of an independent read-only two-file installation audit."""
from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'audit_C1_post_installation_v1.py').read_text(encoding='utf-8')
pairs=[('transport_vtsubp_v1','transport_vtsubp_v2'),('08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375','df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d'),('0df063c1c3830d91f718dfa35c29190668d5e7eeddd033fd4ad5ebeb04baff7e','0817b8c64cc06bf6fdb52e645e7ac56ca7a24473f049db53aac29408d50e439c'),('SBC_C1_pilot15_vtsubp_install_mapping_v1.json','SBC_C1_pilot15_vtsubp_install_mapping_v2.json'),('SBC_C1_pilot15_execution_request_vtsubp_v1.json','SBC_C1_pilot15_execution_request_vtsubp_v2.json'),('local_artifact_sha256_index_v1.json','local_artifact_sha256_index_v2.json'),("len(m['files'])==19 and len(m['directories_to_create'])==2 and len(m['reused_assets'])==75","len(m['files'])==2 and len(m['directories_to_create'])==1 and len(m['reused_assets'])==92"),('len(b)==61058','len(b)==67460'),("[q['bindings'][k] for k in ('worker','prefix','scope')]+[c['labels'] for c in q['cases']]","[q['bindings']['worker']]"),("len(files)==len({r['path'] for r in files})==19","len(files)==len({r['path'] for r in files})==2"),("dirs=[root,root/'labels']","dirs=[root]"),("=={r['path'] for r in files}|{str(root/'labels')}","=={r['path'] for r in files}"),("len(rows)==len({r['path'] for r in rows})==75","len(rows)==len({r['path'] for r in rows})==92"),('count=75','count=92'),('reused75_fresh_hashes','reused92_fresh_hashes'),('installed_files_hash_verified=19,directories_verified=2,reused_assets_fresh_hash_verified=75','installed_files_hash_verified=2,directories_verified=1,reused_assets_fresh_hash_verified=92'),("stage='SBC_C1_PILOT15'","stage='SBC_C1_PILOT15_CACHE_READBACK_V2'")]
for old,new in pairs:
 assert old in s,old;s=s.replace(old,new)
assert "root/'labels'" not in s and 'count=75' not in s
compile(s,'audit_C1_post_installation_v2.py','exec')
with (D/'audit_C1_post_installation_v2.py').open('x',encoding='utf-8') as f:f.write(s)
print('STATIC_AUDIT_RENDER_PASS_NO_REMOTE_CALLS')
