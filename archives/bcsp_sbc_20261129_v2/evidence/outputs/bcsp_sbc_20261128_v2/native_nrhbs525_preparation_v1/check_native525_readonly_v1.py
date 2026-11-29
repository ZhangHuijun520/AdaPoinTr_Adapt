"""Read-only current identity, five weights and105 development paths; no model."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'server_readonly_mt93wz_v1'
def load(p):return json.loads(p.read_bytes())
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def probe(code,name):
 code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)\n"+code
 compile(code,'<native525-readonly>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"';assert len(cmd.encode())<=2048,len(cmd.encode())
 p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
 save(name+'_transport.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace'),command_bytes=len(cmd.encode())))
 assert p.returncode==0,'readonly failure,no retry';v=json.loads(p.stdout);save(name+'.json',v);return v
def main():
 OUT.mkdir();d=load(HERE/'SBC_NRHBS_D_native525_scope_draft_v1.json');sp=HERE.parent/'d1_s_d_preparation_v1/SBC_S_D_FC780_execution_request_mt93wz_v1.json';q=load(sp)
 prefix='''import json,hashlib,stat
from pathlib import Path
def exact(r):
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'];h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 return p
r=__QREF__;q=json.loads(exact(r).read_bytes())
'''.replace('__QREF__',repr(dict(path=q['control_paths'][0],bytes=sp.stat().st_size,sha256=hashlib.sha256(sp.read_bytes()).hexdigest())))
 code=prefix+'''checkpoints=dict(N=q['checkpoint'],R=q['paired_R_checkpoint'],H=q['paired_H_checkpoint'],B=q['paired_B_checkpoint'],S=__S__)
for r in checkpoints.values():exact(r)
fold=json.loads(exact(q['parent']['fold']).read_bytes())['folds']['D'];rows={r['case_id']:r for r in map(json.loads,exact(q['parent']['point_manifest']).read_text().splitlines())};ids=fold['dev_case_ids'];assert len(ids)==len(set(ids))==105
roots=[q['parent']['data_root'],'/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1'];candidate=[]
for root in roots:
 paths=[Path(root)/rows[c]['point_path'] for c in ids];candidate.append(dict(root=root,present=sum(p.is_file() for p in paths)))
valid=[r['root'] for r in candidate if r['present']==105];assert valid
root=valid[0];inputs=[]
for c in ids:
 row=rows[c];p=Path(root)/row['point_path'];r=dict(path=str(p),bytes=p.stat().st_size,sha256=row['sha256']);exact(r);inputs.append(dict(case_id=c,input=r))
print(json.dumps(dict(checkpoints=checkpoints,input_root=root,candidates=candidate,inputs=inputs,fold_sources=fold['dev_sources'])))
'''.replace('__S__',repr(d['checkpoint_bindings']['S']))
 files=probe(code,'five_weights_and105_inputs')
 assert files['checkpoints']==d['checkpoint_bindings'] and [r['case_id'] for r in files['inputs']]==d['case_ids']
 for r,old in zip(files['inputs'],d['inputs']):assert r['input']['bytes']==old['input']['bytes'] and r['input']['sha256']==old['input']['sha256']
 code=prefix+'''import subprocess,datetime,sys
i=q['identity'];r=q['resources'];root=Path(__ROOT__);output=Path(__OUT__)
assert str(Path(sys.executable).resolve())==i['python_realpath'] and sys.version.split()[0]==i['python_version']
for p in (root,output):assert not os.path.lexists(p) and not any(a.is_symlink() for a in (p,*p.parents)) and p.parent.resolve(strict=True)==p.parent and os.access(p.parent,os.W_OK|os.X_OK)
a=['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--format=csv,noheader,nounits'];v=[x.strip() for x in subprocess.check_output(a+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free'],text=True,timeout=8).split(',')]
assert v[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(v[4])<=r['idle_used_MiB'] and int(v[5])>=r['minimum_start_free_MiB']
assert not subprocess.check_output(a+['--query-compute-apps=pid'],text=True,timeout=8).strip()
st=os.statvfs(root.parent);free=st.f_bavail*st.f_frsize;g=q['shared_matrix']['group_budget'];now=datetime.datetime.now(datetime.timezone.utc)
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes'] and now.timestamp()+g['time_budget']['total_remaining_phase_seconds']<=datetime.datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
print(json.dumps(dict(utc=now.isoformat(),gpu=v,disk_free_bytes=free,install_and_output_absent=True)))
'''.replace('__ROOT__',repr(d['planned_install_root'])).replace('__OUT__',repr(d['planned_output']))
 identity=probe(code,'identity_resources_targets')
 save('readiness_receipt_v1.json',dict(status='READONLY_NATIVE525_IDENTITY_FIVE_WEIGHTS_105_INPUTS_PASS',identity=q['identity'],resources_snapshot=identity,input_root=files['input_root'],input_files_hashed=105,checkpoint_files_hashed=5,server_writes=0,model_calls=0))
 print(json.dumps(dict(status='NATIVE525_READONLY_READY',input_root=files['input_root'],checkpoints=5,inputs=105,disk_GiB=identity['disk_free_bytes']/1024**3)))
if __name__=='__main__':main()
