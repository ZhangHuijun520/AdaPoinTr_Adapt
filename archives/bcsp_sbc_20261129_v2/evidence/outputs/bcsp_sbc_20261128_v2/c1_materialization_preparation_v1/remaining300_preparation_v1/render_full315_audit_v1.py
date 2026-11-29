"""Render fresh remote-read-only acquisition and independent C315 CPU verifier."""
from pathlib import Path
D=Path(__file__).resolve().parent;B=D.parents[1]/'p0c_remaining300_preparation_v1'
s=(B/'collect_full315_freeze_evidence_v1.py').read_text(encoding='utf-8')
pairs=[('shu-common-25721452-notebook-mt93wz-0','shu-common-25721452-notebook-vtsubp-0'),('SBC_P0c_remaining300_execution_request_mt93wz_v1.json','SBC_C1_remaining300_execution_request_vtsubp_v1.json'),('ca4191b6b92910377b489bcc86f117fa7c5d8a972e8af1ce7c0e9ef46fac0ff7','92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93'),('transport_mt93wz_v1/SBC_P0c_remaining300_mt93wz_install_mapping_v1.json','transport_vtsubp_v1/SBC_C1_remaining300_vtsubp_install_mapping_v1.json'),('ee74882e603d9c3fc23dc278e7db46b96a1b7d6e9b9e45864139b49afa2b4fc3','418a1af0e198140ee8e039947170032912c1f6b9037c651910f41f77364bedca')]
for a,b in pairs:assert a in s,a;s=s.replace(a,b)
start=s.index("    rows=[dict(path=r['target']");end=s.index("    code='''import json,time",start)
new="""    controls=[]
    for name in q['control_paths'][1:]:
        p=PREP/'remaining300_execution_attempt_v1'/Path(name).name;b=p.read_bytes()
        controls.append(dict(path=name,bytes=len(b),sha256=sha(b)))
    code='''import json,hashlib,stat
from pathlib import Path
p=Path(REQ);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==HASH;q=json.loads(b)
rows=q['reused_assets']+[q['bindings']['worker']]+[r['labels'] for r in q['cases']]+[dict(path=REQ,bytes=len(b),sha256=HASH)]+CONTROLS
assert len(rows)==len({r['path'] for r in rows})==713
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 end=p.lstat();assert (st.st_ino,st.st_size,st.st_mtime_ns)==(end.st_ino,end.st_size,end.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=713)))
'''.replace('REQ',repr(q['control_paths'][0])).replace('HASH',repr(m['request_sha256'])).replace('CONTROLS',repr(controls))
    assert probe(code,'frozen_sources_inputs_labels_pilot_controls')==dict(verified=713)
"""
s=s[:start]+new+s[end:];s=s.replace('source_asset_control_hashes_verified=678','source_asset_control_hashes_verified=713')
compile(s,'collect_C1_full315_freeze_v1.py','exec')
with (D/'collect_C1_full315_freeze_v1.py').open('x',encoding='utf-8') as f:f.write(s)
s=(B/'verify_full315_freeze_cpu_v1.py').read_text(encoding='utf-8')
pairs=[('ROOT=HERE.parents[2]','ROOT=HERE.parents[3]'),("PILOT=HERE.parent/'p0b_pilot15_preparation_v1/constructor_request_v2/post_collection_freeze_audit_v2'","PILOT=HERE.parent/'cache_readback_request_v2/post_collection_freeze_audit_v2'"),("helper_path=HERE.parent/'p0b_pilot15_preparation_v1/verify_pilot_freeze_cpu_v2.py'","helper_path=HERE.parent/'cache_readback_request_v2/verify_C1_pilot_freeze_CPU_v2.py'"),('SBC_P0c_remaining300_execution_request_mt93wz_v1.json','SBC_C1_remaining300_execution_request_vtsubp_v1.json'),('ca4191b6b92910377b489bcc86f117fa7c5d8a972e8af1ce7c0e9ef46fac0ff7','92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93'),("donor=load(HERE.parent/'p0a_readonly_v1/donor_weight_metadata_v1.json');p=Path(donor['path'])","donor=load(HERE.parents[1]/'c1_p0a_local_readonly_v1/C1_mother_metadata_v1.json')['checkpoint'];p=Path(donor['path'])"),("load(HERE.parent/'p0a_readonly_v1/D315_label_point_identity_readonly_v1.json')['files']","load(HERE.parent/'label_replay_v1/C315_label_manifest_v1.json')['cases']"),("HERE.parent/'p0b_pilot15_preparation_v1/constructor_request_v2/SBC_P0b_pilot15_execution_request_mt93wz_v2.json'","HERE.parent/'cache_readback_request_v2/SBC_C1_pilot15_execution_request_vtsubp_v2.json'"),("HERE/'collection_execution_attempt_v1/B_startup_return.json'","HERE/'remaining300_execution_attempt_v1/B_startup_return.json'"),("HERE/'collection_execution_attempt_v1/D_unique_foreground_execution_return.json'","HERE/'remaining300_execution_attempt_v1/D_unique_foreground_C1_REMAINING300_return.json'"),('source_dependency_control_fresh_hashes_verified=678','source_dependency_control_fresh_hashes_verified=713')]
for a,b in pairs:assert a in s,a;s=s.replace(a,b)
compile(s,'verify_C1_full315_freeze_CPU_v1.py','exec')
with (D/'verify_C1_full315_freeze_CPU_v1.py').open('x',encoding='utf-8') as f:f.write(s)
print('FULL315_AUDIT_RENDER_PASS_NO_REMOTE_CALLS')
