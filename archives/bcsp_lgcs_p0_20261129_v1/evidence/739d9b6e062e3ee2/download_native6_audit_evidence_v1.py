"""Read-only remote get of exact existing audit files; no remote mutations."""
from pathlib import Path
import hashlib
import json
import subprocess
D=Path(__file__).resolve().parent/'post_diagnostic_freeze_audit_v1'
plan=json.loads((D/'download_plan_v1.json').read_bytes())
records=[]
for row in plan['files']:
    p=Path(row['local']);p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists()
    # WSL has the same authorized E: workspace mounted at /mnt/e.
    destination='/mnt/'+p.drive[0].lower()+p.as_posix()[2:]
    r=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','get','--timeout','45',row['remote']['path'],destination],capture_output=True,timeout=55)
    receipt=dict(remote=row['remote']['path'],local=str(p),returncode=r.returncode,stdout=r.stdout.decode('utf-8','replace'),stderr=r.stderr.decode('utf-8','replace'))
    with (D/('get_'+str(len(records)+1).zfill(2)+'.json')).open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    assert r.returncode==0
    b=p.read_bytes();assert len(b)==row['remote']['bytes'] and hashlib.sha256(b).hexdigest()==row['remote']['sha256']
    records.append(dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),remote_path=row['remote']['path']))
    print(json.dumps(dict(downloaded=len(records),total=len(plan['files']),file=p.name)),flush=True)
with (D/'download_verification_receipt_v1.json').open('x',encoding='utf-8') as f:
    json.dump(dict(status='ALL_EXISTING_AUDIT_FILES_LOCAL_HASH_VERIFIED',files=records,server_writes=0),f,indent=2)
