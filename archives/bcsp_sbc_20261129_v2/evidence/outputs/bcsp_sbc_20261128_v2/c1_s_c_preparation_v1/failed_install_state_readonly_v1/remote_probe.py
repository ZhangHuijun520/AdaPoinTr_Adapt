import os,socket,json,time,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
targets=['/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/sbc_S_C_training_entry_v1.py', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/R_C_pairing_freeze_credential_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/H_C_pairing_freeze_credential_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/B_C_pairing_freeze_credential_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/SBC_S_C_FC780_execution_request_vtsubp_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/S_C_authorization_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/S_C_runtime_v1.json', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_S_C_FC780_vtsubp_v1']
for x in targets:
 p=Path(x);assert p.is_absolute() and not any(y.is_symlink() for y in (p,*p.parents))
assert all(not os.path.lexists(x) for x in targets)
root=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1');workers=['/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/sbc_S_C_training_entry_v1.py', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/sbc_p1_launcher_v1.py'];hits=[];denied=0;start=time.monotonic();total=0
paths=list(Path('/proc').iterdir());assert len(paths)<8192
for p in paths:
 if not p.name.isdigit() or int(p.name)==os.getpid():continue
 assert time.monotonic()-start<10
 try:
  with (p/'cmdline').open('rb') as f:b=f.read(65537)
  assert len(b)<=65536;total+=len(b);assert total<=8388608
  if any(x.decode('utf-8','replace') in workers for x in b.split(bytes([0]))):hits.append(int(p.name))
 except PermissionError:denied+=1
 except (FileNotFoundError,ProcessLookupError):pass
assert not hits and denied==0
p=Path('/home/jovyan/SBC_S_C_FC780_vtsubp_transport_v1.tar.gz');assert p.resolve(strict=True)==p and p.stat().st_size==92554 and hashlib.sha256(p.read_bytes()).hexdigest()=='edd6c84db4ea589feb16084ceba56a7abb6ac47e718fff70e87a1576067b1f85'
print(json.dumps(dict(absent=targets,live_worker_pids=hits,proc_denied=denied,upload_hash_match=True,root_parent_exists=root.parent.is_dir(),remote_writes=0)))
