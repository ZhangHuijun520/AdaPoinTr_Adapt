import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
paths=['/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_launch_v1/launch_result.json', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_launch_v1/stderr.log', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_launch_v1/stdout.log', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_v1/completion.json', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_v1/events.jsonl']
out=[]
for s in paths:
 p=Path(s);row=dict(path=s,exists=p.is_file())
 if p.is_file():
  with p.open('rb') as f:
   n=p.stat().st_size;f.seek(max(0,n-8000));b=f.read(8000)
  row.update(bytes=n,tail=b.decode('utf-8','replace'))
 out.append(row)
print(json.dumps(dict(files=out,server_writes=0)))
