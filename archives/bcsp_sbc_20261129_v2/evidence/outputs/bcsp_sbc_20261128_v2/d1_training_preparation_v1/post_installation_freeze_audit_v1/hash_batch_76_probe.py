import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__105__frontoorbital.npz', 'bytes': 501282, 'sha256': '2f76b570a25adc1b38cd37bf2b0b8bacaf7bc174690d5c37d28ef2bd36969d9a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__105__parietotemporal.npz', 'bytes': 503994, 'sha256': 'eb67e73b1bc323b779294be2a05bc7b02a6679d6c7e6baffe4b509a0eba4b3a0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__105__random_1.npz', 'bytes': 504706, 'sha256': '1a9c5d793c15d3eb1087bb6757aa9294a1347aba57de1793dd2a1aef3bbe75df', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__105__random_2.npz', 'bytes': 504881, 'sha256': '268a6b917be6efec87b2308f394137bb06de5875ab10694e3ae1ea3951b4c895', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__107__bilateral.npz', 'bytes': 505265, 'sha256': '4e4823839e7b8dd5c3859e764ed6869d6eadc8dcb0bef439242daa9641f856c9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__107__frontoorbital.npz', 'bytes': 501815, 'sha256': 'a536f308782a014350a5044d1dab16fcf2eb4bfe691b1238903591114220496c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__107__parietotemporal.npz', 'bytes': 501515, 'sha256': 'd0641c2cc4ace759bafe4f0a5b925e6c9b9d6e1d8bd0c3b9082476d252679cbf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__107__random_1.npz', 'bytes': 504259, 'sha256': '0894bef84975e2063533dec4832c43349aca8aeed0c7283fccb9ece2019bb78a', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
