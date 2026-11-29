import os,socket,sys,json,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0', 1000, '/opt/conda/envs/adapointr-mamba/bin/python3.10', '3.10.20')
targets=['/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_B_C_FC780_vtsubp_v1', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/sbc_B_C_training_entry_v1.py', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/R_C_pairing_freeze_credential_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/H_C_pairing_freeze_credential_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/SBC_B_C_FC780_execution_request_vtsubp_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/B_C_authorization_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/B_C_runtime_v1.json']
for x in targets:
 p=Path(x);assert p.is_absolute() and '..' not in p.parts and not any(s.is_symlink() for s in (p,*p.parents)) and not os.path.lexists(p),x
print(json.dumps(dict(absent=targets)))
