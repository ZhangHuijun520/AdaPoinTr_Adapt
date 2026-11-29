"""Bounded read-only P1 readiness: no remote writes, CUDA imports or execution."""
from pathlib import Path
import base64,json,subprocess,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'server_readonly_mt93wz_v2'
def save(n,v):
    with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def probe(code,name):
    code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)\n"+code
    compile(code,'<sbc-p1-readonly>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"'
    assert len(cmd.encode())<=2048
    p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
    if p.returncode:
        save(name+'_failure.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace')[-2000:],stderr=p.stderr.decode('utf-8','replace')[-2000:]));raise RuntimeError('read-only probe failed, no retry')
    v=json.loads(p.stdout);save(name+'.json',v);return v
def main():
    OUT.mkdir();q=json.loads((HERE/'R_D_local_candidate_v1.json').read_bytes())
    def identity(name):
        code='''import json,subprocess,sys,datetime
from pathlib import Path
i=IDENTITY;r=RESOURCES;root=Path(ROOT);output=Path(OUTPUT)
assert str(Path(sys.executable).resolve())==i['python_realpath'] and sys.version.split()[0]==i['python_version']
for p in (root,output):assert not os.path.lexists(p) and not any(x.is_symlink() for x in (p,*p.parents))
for p in (root.parent,output.parent):assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
args=['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--format=csv,noheader,nounits']
a=[x.strip() for x in subprocess.check_output(args+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free'],text=True,timeout=8).split(',')]
assert a[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
assert int(a[4])<=r['idle_used_MiB'] and int(a[5])>=r['minimum_start_free_MiB']
assert not subprocess.check_output(args+['--query-compute-apps=pid'],text=True,timeout=8).strip()
v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize;assert free>=r['minimum_disk_bytes']
g=GROUP;deadline=datetime.datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes']
assert datetime.datetime.now(datetime.timezone.utc).timestamp()+g['time_budget']['total_remaining_phase_seconds']<=deadline
print(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),hostname=socket.gethostname(),uid=os.getuid(),gpu=a,disk_free_bytes=free,install_output_absent=True)))
'''
        for k,v in {'IDENTITY':repr({k:q['identity'][k] for k in ('python_realpath','python_version','gpu_uuid','gpu_name','driver_version','total_MiB')}),'RESOURCES':repr({k:q['resources'][k] for k in ('idle_used_MiB','minimum_start_free_MiB','minimum_disk_bytes')}),'ROOT':repr(q['install_root']),'OUTPUT':repr(q['output']),'GROUP':repr(dict(time_budget={k:q['shared_matrix']['group_budget']['time_budget'][k] for k in ('hard_deadline_UTC','total_remaining_phase_seconds')},resource_budget={k:q['shared_matrix']['group_budget']['resource_budget'][k] for k in ('conservative_total_remaining_storage_bytes',)}))}.items():code=code.replace(k,v)
        return probe(code,name)
    first=identity('identity_resources_before');rows=q['reused_assets'];verified=[]
    for i in range(0,len(rows),8):
        code='''import json,hashlib,stat
from pathlib import Path
out=[]
for r in ROWS:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
'''.replace('ROWS',repr(rows[i:i+8]))
        verified.extend(probe(code,'asset_hash_batch_%02d'%(i//8)));print('HASHED',len(verified),'/',len(rows),flush=True)
    targets=[q['bindings'][k]['path'] for k in ('worker','core','adapter','contract','order','initial','assets','lambdas','group_budget')]+q['control_paths']
    code='''import json
from pathlib import Path
t=TARGETS
for s in t:
 p=Path(s);assert p.is_absolute() and not os.path.lexists(p) and not any(x.is_symlink() for x in (p,*p.parents))
print(json.dumps(dict(absent=t)))
'''.replace('TARGETS',repr(targets))
    absent=probe(code,'targets_absent');last=identity('identity_resources_after')
    save('readiness_receipt_v1.json',dict(status='READONLY_R_D_FC780_READINESS_PASS',identity=q['identity'],resources=q['resources'],before=first,after=last,
        reused_assets_hashed=len(verified),unique_cases=315,all_targets_absent=absent['absent'],remote_writes=0,model_imports=0,forward_calls=0))
    print('READONLY_R_D_FC780_READY',len(verified),flush=True)
if __name__=='__main__':main()
