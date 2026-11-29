import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
root='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1'
targets=[x.replace('<ROOT>',root) for x in ['<ROOT>', '<ROOT>/raw', '<ROOT>/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json', '<ROOT>/lgcs_d_replay_v1.py', '<ROOT>/lgcs_native_observer_v1.py', '<ROOT>/lgcs_pilot2_entry_v1.py', '<ROOT>/lgcs_pilot2_launcher_v1.py', '<ROOT>/lgcs_point_kernels_v1.py', '<ROOT>/lgcs_reference_v1.py', '<ROOT>/raw/train__025__frontoorbital_D.nrrd', '<ROOT>/raw/train__025__frontoorbital_G.nrrd', '<ROOT>/raw/train__031__bilateral_D.nrrd', '<ROOT>/raw/train__031__bilateral_G.nrrd', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_v1', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_launch_v1', '<ROOT>/authorization.json', '<ROOT>/runtime.json']]
for s in targets:
 p=Path(s);assert not os.path.lexists(p) and not any(x.is_symlink() for x in p.parents),s
parents=[str(Path(root).parent),str(Path('/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_v1').parent)]
for s in parents:
 p=Path(s);assert p.is_dir() and p.resolve()==p and os.access(p,os.W_OK|os.X_OK)
print(json.dumps(dict(absent_targets=targets,canonical_writable_parents=parents)))
