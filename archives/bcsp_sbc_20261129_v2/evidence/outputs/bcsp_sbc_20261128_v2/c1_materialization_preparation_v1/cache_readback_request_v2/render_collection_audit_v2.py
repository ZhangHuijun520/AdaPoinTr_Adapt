"""Render bounded evidence collection and independent CPU freeze verifier."""
from pathlib import Path
D=Path(__file__).resolve().parent;B=D.parent.parent/'p0b_pilot15_preparation_v1'
s=(B/'collect_pilot_freeze_evidence_v2.py').read_text(encoding='utf-8')
pairs=[('HERE=Path(__file__).resolve().parent','HERE=Path(__file__).resolve().parent.parent'),("PREP=HERE/'constructor_request_v2'","PREP=HERE/'cache_readback_request_v2'"),('shu-common-25721452-notebook-mt93wz-0','shu-common-25721452-notebook-vtsubp-0'),('SBC_P0b_pilot15_execution_request_mt93wz_v2.json','SBC_C1_pilot15_execution_request_vtsubp_v2.json'),('c785139a4cde429ecabfcd9287e5f616127a8ed70ef2d47cb1908c12e2c61892','df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d'),('transport_mt93wz_v2/SBC_P0b_constructor_request_mt93wz_install_mapping_v2.json','transport_vtsubp_v2/SBC_C1_pilot15_vtsubp_install_mapping_v2.json'),('1185624b738fbd9c0ed28023c4c34cc6575f79649b6bbec4ece08c316a116cc8','0817b8c64cc06bf6fdb52e645e7ac56ca7a24473f049db53aac29408d50e439c')]
for a,b in pairs:assert a in s,a;s=s.replace(a,b)
start=s.index("    rows=[dict(path=r['target']")
end=s.index("    code='''import json,time",start)
replacement="""    code='''import json,hashlib,stat
from pathlib import Path
p=Path(REQ);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==HASH;q=json.loads(b)
rows=q['reused_assets']+[q['bindings']['worker'],dict(path=REQ,bytes=len(b),sha256=HASH)]+CONTROLS
assert len(rows)==len({r['path'] for r in rows})==96
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=96)))
'''
    controls=[]
    for name in q['control_paths'][1:]:
        p=PREP/'pilot_execution_attempt_v1'/Path(name).name;b=p.read_bytes()
        controls.append(dict(path=name,bytes=len(b),sha256=sha(b)))
    code=code.replace('REQ',repr(q['control_paths'][0])).replace('HASH',repr(m['request_sha256'])).replace('CONTROLS',repr(controls))
    assert probe(code,'source_assets_and_controls_fresh_hashes')==dict(verified=96)
"""
s=s[:start]+replacement+s[end:];s=s.replace('source_asset_control_hashes_verified=92','source_asset_control_hashes_verified=96')
compile(s,'collect_C1_pilot_freeze_v2.py','exec')
with (D/'collect_C1_pilot_freeze_v2.py').open('x',encoding='utf-8') as f:f.write(s)
s=(B/'verify_pilot_freeze_cpu_v2.py').read_text(encoding='utf-8')
pairs=[('HERE=Path(__file__).resolve().parent','HERE=Path(__file__).resolve().parent.parent'),("PREP=HERE/'constructor_request_v2'","PREP=HERE/'cache_readback_request_v2'"),('SBC_P0b_pilot15_execution_request_mt93wz_v2.json','SBC_C1_pilot15_execution_request_vtsubp_v2.json'),('c785139a4cde429ecabfcd9287e5f616127a8ed70ef2d47cb1908c12e2c61892','df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d'),("donor=load(HERE.parent/'p0a_readonly_v1/donor_weight_metadata_v1.json');p=Path(donor['path'])","donor=load(HERE.parent/'c1_p0a_local_readonly_v1/C1_mother_metadata_v1.json')['checkpoint'];p=Path(donor['path'])"),("load(HERE/'pilot15_scope_v1.json')","load(HERE/'label_replay_v1/C315_label_manifest_v1.json')"),("assert passed==r['support_pass_cases']==15 and r['status']=='PILOT_SUPPORT_PASS'","assert passed==r['support_pass_cases'] and r['status']==('PILOT_SUPPORT_PASS' if passed>=12 else 'BAND_SUPPORT_STOP')"),("PREP/'pilot_execution_attempt_v2/B_startup_return.json'","PREP/'pilot_execution_attempt_v1/B_startup_return.json'"),("PREP/'pilot_execution_attempt_v2/D_unique_foreground_execution_return.json'","PREP/'pilot_execution_attempt_v1/D_unique_foreground_C1_PILOT15_return.json'"),('TV_ge_0_10=15','TV_ge_0_10=sum(bool(x[\'metrics\'][\'TV_pass\']) for x in recomputed)'),('installed_dependency_and_control_files_rehashed=92','installed_dependency_and_control_files_rehashed=96')]
for a,b in pairs:assert a in s,a;s=s.replace(a,b)
s=s.replace("next='Separately prepare remaining300 training-case zero-update collection; reuse these15 caches, retain original gates and count budgets.'","next='If the original pilot gate passes, separately prepare remaining300 zero-update collection; otherwise stop. No execution authorized by this audit.'")
compile(s,'verify_C1_pilot_freeze_CPU_v2.py','exec')
with (D/'verify_C1_pilot_freeze_CPU_v2.py').open('x',encoding='utf-8') as f:f.write(s)
print('AUDIT_RENDER_PASS_NO_REMOTE_CALLS')
