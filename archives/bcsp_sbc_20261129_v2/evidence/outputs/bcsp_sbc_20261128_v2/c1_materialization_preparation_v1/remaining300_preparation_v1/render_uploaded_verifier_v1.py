"""Render stdlib-only upload verifier for the 302-member frozen transport."""
from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'cache_readback_request_v2/verify_uploaded_C1_pilot15_readonly_v2.py').read_text(encoding='utf-8')
pairs=[('transport_vtsubp_v2','transport_vtsubp_v1'),('local_artifact_sha256_index_v2.json','local_artifact_sha256_index_v1.json'),('SBC_C1_pilot15_vtsubp_install_mapping_v2.json','SBC_C1_remaining300_vtsubp_install_mapping_v1.json'),('0817b8c64cc06bf6fdb52e645e7ac56ca7a24473f049db53aac29408d50e439c','418a1af0e198140ee8e039947170032912c1f6b9037c651910f41f77364bedca'),('SBC_C1_pilot15_execution_request_vtsubp_v2.json','SBC_C1_remaining300_execution_request_vtsubp_v1.json'),('df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d','92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93'),("len(mapping['files'])==2 and mapping['reused_asset_count']==92","len(mapping['files'])==302 and mapping['reused_asset_count']==409"),('len(seen)<2','len(seen)<302'),('len(members)==2','len(members)==302'),('len(actual)==2','len(actual)==302'),('C1_PILOT15_UPLOADED_ALL2_MEMBERS_READONLY_PASS','C1_REMAINING300_UPLOADED_ALL302_MEMBERS_READONLY_PASS'),('members_verified=2','members_verified=302'),('members=2,checksum_files','members=302,checksum_files'),('and92 reused assets','and409 reused assets'),('raw=p.read_bytes()','assert p.stat().st_size==SIZE\nraw=p.read_bytes()')]
for old,new in pairs:
 assert old in s,old;s=s.replace(old,new)
compile(s,'verify_uploaded_C1_remaining300_readonly_v1.py','exec')
with (D/'verify_uploaded_C1_remaining300_readonly_v1.py').open('x',encoding='utf-8') as f:f.write(s)
print('STATIC_UPLOAD_VERIFIER_PASS_NO_REMOTE_CALLS')
