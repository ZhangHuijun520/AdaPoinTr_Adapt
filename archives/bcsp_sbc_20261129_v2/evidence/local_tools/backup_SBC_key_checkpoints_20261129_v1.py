"""Readonly SBC eight final and eight starting FC checkpoint backups; no deserialization."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
R=Path(__file__).resolve().parents[1];B=R/'outputs/bcsp_sbc_20261128_v2';D=Path('E:/ResearchBackups/AdaPoinTr/BCSP_SBC/2026-11-29_key_checkpoints_v1')
def load(p):return json.loads(p.read_bytes())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def put(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def main():
 D.mkdir();rows=[]
 folders={'D':dict(R='d1_training_preparation_v1',H='d1_h_d_preparation_v1',B='d1_b_d_preparation_v1',S='d1_s_d_preparation_v1'),'C':dict(R='c1_training_preparation_v1',H='c1_h_c_preparation_v1',B='c1_b_c_preparation_v1',S='c1_s_c_preparation_v1')}
 wsl=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']
 for fold,arms in folders.items():
  for arm,folder in arms.items():
   ap=B/folder/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json';a=load(ap);assert a['status']==f'FORMAL_READONLY_{arm}_{fold}_FC780_TRAINING_FREEZE_AUDIT_PASS'
   for kind,key in [('final','measured_final_checkpoint'),('initial','measured_initial_checkpoint')]:
    r=a[key];name=f'SBC_{arm}_{fold}_'+('step780' if kind=='final' else 'initial_FC_rng')+'.pth'
    code=f"""import os,socket,stat,hashlib,json
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
p=Path({r['path']!r});a=p.lstat();assert p.resolve(strict=True)==p and stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size=={r['bytes']}
h=hashlib.sha256()
with p.open('rb') as f:
 for b in iter(lambda:f.read(4194304),b''):h.update(b)
z=p.lstat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns) and h.hexdigest()=={r['sha256']!r}
print(json.dumps(dict(bytes=a.st_size,sha256=h.hexdigest(),hostname=socket.gethostname())))
"""
    compile(code,'<checkpoint-readonly>','exec');blob=base64.b64encode(zlib.compress(code.encode(),9)).decode();cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+blob+'\')))"';assert len(cmd.encode())<=2048
    p=subprocess.run(wsl+['exec','--timeout','50','--',cmd],capture_output=True,timeout=60);put(D/(name+'.remote.json'),dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace')));assert p.returncode==0
    target=D/name;dest='/mnt/e/'+target.relative_to('E:/').as_posix();p=subprocess.run(wsl+['get','--timeout','240',r['path'],dest],capture_output=True,timeout=250);put(D/(name+'.download.json'),dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace')));assert p.returncode==0
    assert target.stat().st_size==r['bytes'] and sha(target)==r['sha256']
    with Path(str(target)+'.sha256').open('x',encoding='ascii') as f:f.write(r['sha256']+'  '+name+'\n')
    rows.append(dict(fold=fold,arm=arm,kind=kind,path=str(target),bytes=r['bytes'],sha256=r['sha256'],remote_source=r['path'],audit_sha256=sha(ap)))
    print('VERIFIED '+name,flush=True)
 # Original N donor weights already archived under OASG; verify them in place.
 donors=[]
 for fold in ('C','D'):
  seed=2026112101 if fold=='C' else 2026112102
  p=Path(f'E:/ResearchBackups/AdaPoinTr/BCSP_OASG/2026-11-25_archive_v1/checkpoints/OASG_A_{fold}_seed{seed}_epoch99_step3900.pth')
  q=load(B/folders[fold]['R']/('SBC_R_'+fold+'_FC780_execution_request_'+('vtsubp' if fold=='C' else 'mt93wz')+'_v1.json'))
  r=q['checkpoint'];assert p.stat().st_size==r['bytes'] and sha(p)==r['sha256'];donors.append(dict(path=str(p),bytes=r['bytes'],sha256=r['sha256'],copied_again=False))
 receipt=dict(status='SBC_EIGHT_FINAL_EIGHT_START_CHECKPOINTS_AND_TWO_EXISTING_DONORS_VERIFIED',files=rows,existing_donors=donors,total_new_bytes=sum(r['bytes'] for r in rows),server_writes=0,checkpoint_deserialization=False,GitHub_weights_uploaded=False)
 put(D/'checkpoint_backup_receipt_v1.json',receipt);put(B/'SBC_checkpoint_backup_receipt_v1.json',receipt);print(json.dumps(dict(status=receipt['status'],files=len(rows),total_bytes=receipt['total_new_bytes'])))
if __name__=='__main__':main()
