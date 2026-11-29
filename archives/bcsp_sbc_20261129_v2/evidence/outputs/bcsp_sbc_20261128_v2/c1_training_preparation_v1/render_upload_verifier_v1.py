"""Render stdlib-only11-member R_C uploaded transport verifier; no remote calls."""
from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'c1_materialization_preparation_v1/remaining300_preparation_v1/verify_uploaded_C1_remaining300_readonly_v1.py').read_text(encoding='utf-8')
pairs=[('SBC_C1_remaining300_vtsubp_install_mapping_v1.json','SBC_R_C_FC780_vtsubp_install_mapping_v1.json'),('418a1af0e198140ee8e039947170032912c1f6b9037c651910f41f77364bedca','75548f1754dc263af039a0f19cfd55aaab0691f015183886415fa16895c6f346'),('SBC_C1_remaining300_execution_request_vtsubp_v1.json','SBC_R_C_FC780_execution_request_vtsubp_v1.json'),('92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93','81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369'),("len(mapping['files'])==302 and mapping['reused_asset_count']==409","len(mapping['files'])==11 and mapping['reused_asset_count']==1009"),('len(seen)<302','len(seen)<11'),('len(members)==302','len(members)==11'),('len(actual)==302','len(actual)==11'),('C1_REMAINING300_UPLOADED_ALL302_MEMBERS_READONLY_PASS','R_C_FC780_UPLOADED_ALL11_MEMBERS_READONLY_PASS'),('members_verified=302','members_verified=11'),('members=302,checksum_files','members=11,checksum_files'),('and409 reused assets','and1009 reused assets')]
for a,b in pairs:
 assert a in s,a;s=s.replace(a,b)
compile(s,'verify_uploaded_R_C_readonly_v1.py','exec')
with (D/'verify_uploaded_R_C_readonly_v1.py').open('x',encoding='utf-8') as f:f.write(s)
print('STATIC_UPLOAD_VERIFIER_RENDER_PASS')
