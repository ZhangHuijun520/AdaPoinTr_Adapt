"""Render bounded upload verifier from prior stdlib-only verifier, without remote calls."""
from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'verify_uploaded_C1_pilot15_readonly_v1.py').read_text(encoding='utf-8')
pairs=[("transport_vtsubp_v1","transport_vtsubp_v2"),('SBC_C1_pilot15_vtsubp_install_mapping_v1.json','SBC_C1_pilot15_vtsubp_install_mapping_v2.json'),('SBC_C1_pilot15_execution_request_vtsubp_v1.json','SBC_C1_pilot15_execution_request_vtsubp_v2.json'),('local_artifact_sha256_index_v1.json','local_artifact_sha256_index_v2.json'),('08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375','df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d'),("len(mapping['files'])==19","len(mapping['files'])==2"),("mapping['reused_asset_count']==75","mapping['reused_asset_count']==92"),('len(seen)<19','len(seen)<2'),('len(members)==19','len(members)==2'),('len(actual)==19','len(actual)==2'),('ALL19_MEMBERS','ALL2_MEMBERS'),('members_verified=19','members_verified=2'),('members=19','members=2'),('and75 reused','and92 reused')]
for a,b in pairs:
 assert a in s,a
 s=s.replace(a,b)
needle="    q=load(HERE/"
assert needle in s
s=s.replace(needle,"    assert h((TRANSPORT/'SBC_C1_pilot15_vtsubp_install_mapping_v2.json').read_bytes())=='0817b8c64cc06bf6fdb52e645e7ac56ca7a24473f049db53aac29408d50e439c'\n"+needle)
compile(s,'verify_uploaded_C1_pilot15_readonly_v2.py','exec')
with (D/'verify_uploaded_C1_pilot15_readonly_v2.py').open('x',encoding='utf-8') as f:f.write(s)
print('STATIC_VERIFIER_RENDER_PASS')
