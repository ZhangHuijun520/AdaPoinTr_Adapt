"""Read-only current readiness, no model imports, file creation or CUDA initialization."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent
OUT=HERE/'server_readonly_mt93wz_v1'
def load(p):return json.loads(p.read_bytes())
def save(name,v):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False)
def probe(code,name):
    code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)\n"+code
    compile(code,'<remaining300-readonly>','exec')
    encoded=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+encoded+'\')))"'
    assert len(cmd.encode())<=2048
    p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
    if p.returncode:
        save(name+'_failure.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace')[-2000:],stderr=p.stderr.decode('utf-8','replace')[-2000:]))
        raise RuntimeError('read-only readiness failed; no retry')
    v=json.loads(p.stdout);save(name+'.json',v);return v
def main():
    q=load(HERE/'local_request_draft_v1.json');OUT.mkdir(exist_ok=False)
    oldmap=load(HERE.parent/'p0b_pilot15_preparation_v1/constructor_request_v2/transport_mt93wz_v2/SBC_P0b_constructor_request_mt93wz_install_mapping_v2.json')
    refs={}
    def add(r):
        val={k:r[k] for k in ('bytes','sha256')};p=r['path'];assert p not in refs or refs[p]==val;refs[p]=val
    # Drop pilot point inputs and label files: pilot caches/completion are reused directly.
    for p,r in oldmap['reused_assets'].items():
        if '/points/' not in p and not p.endswith('_labels.npz') and not p.endswith('sbc_pilot15_entry_v1.py') and not p.endswith('bcsp_sbc_fc_v2.py'):
            add(dict(r,path=p))
    for key in ('constructor','native','stats'):add(q['bindings'][key])
    add(q['pilot']['completion'])
    for r in q['pilot']['caches']:add(r)
    for r in q['cases']:add(r['point'])
    save('reused_assets_to_bind_v1.json',refs)
    def identity(name):
        code='''import json,subprocess,sys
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
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),gpu_uuid=a[0],used_MiB=int(a[4]),free_MiB=int(a[5]),disk_free_bytes=free,new_roots_absent=True)))
'''
        for k,v in {'IDENTITY':repr(q['identity']),'RESOURCES':repr(q['resources']),'ROOT':repr(q['install_root']),'OUTPUT':repr(q['output'])}.items():code=code.replace(k,v)
        return probe(code,name)
    first=identity('identity_resources_before')
    results=[];rows=[dict(path=p,**r) for p,r in refs.items()]
    for i in range(0,len(rows),5):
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
'''.replace('ROWS',repr(rows[i:i+5]))
        results.extend(probe(code,'asset_hash_batch_%02d'%(i//5)))
        if i%50==0:print('VERIFIED_ASSETS',min(i+5,len(rows)),'/',len(rows),flush=True)
    targets=[q['bindings'][k]['path'] for k in ('worker','capture')]+[r['labels']['path'] for r in q['cases']]+[q['control_paths'][0]]
    assert len(targets)==len(set(targets))==303
    absent=[]
    for i in range(0,len(targets),30):
        code='''import json
from pathlib import Path
targets=TARGETS
for s in targets:
 p=Path(s);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)) and not os.path.lexists(p),s
print(json.dumps(dict(absent=targets)))
'''.replace('TARGETS',repr(targets[i:i+30]))
        absent.extend(probe(code,'new_targets_absent_%02d'%(i//30))['absent'])
    assert absent==targets
    final=identity('identity_resources_after')
    save('remaining300_server_readiness_receipt_v1.json',dict(status='READONLY_REMAINING300_READINESS_PASS',
        identity=q['identity'],resources=q['resources'],new_training_inputs=300,existing_pilot_caches_verified=15,
        reused_assets_hashed=len(results),all303_new_file_targets_absent=True,new_install_and_output_roots_absent=True,
        before=first,after=final,remote_writes=0,model_imports=0,forward_calls=0,training_started=False))
    print('READONLY_REMAINING300_READY',len(results),flush=True)
if __name__=='__main__':main()
