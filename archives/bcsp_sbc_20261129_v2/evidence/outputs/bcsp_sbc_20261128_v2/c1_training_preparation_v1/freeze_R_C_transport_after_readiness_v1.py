"""Fresh stdlib-only server readiness, then local11-file transport; no installation/training."""
from pathlib import Path,PurePosixPath
import base64,datetime,hashlib,json,subprocess,tarfile,zlib
D=Path(__file__).resolve().parent;B=D.parent;R=D/'server_readonly_vtsubp_v1';T=D/'transport_vtsubp_v1'
H='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def put(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 qp=D/'SBC_R_C_FC780_execution_request_vtsubp_v1.json';assert rec(qp)['sha256']==H;q=load(qp)
 for r in load(D/'C1_shared_request_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 payload=load(D/'R_C_future_payload_sources_v1.json');assert len(payload['files'])==11 and len(q['reused_assets'])==1009
 for r in payload['files']:assert rec(Path(r['local']['path']))==r['local']
 i=q['identity'];prefix="import os,socket,sys,json,hashlib,stat\nfrom pathlib import Path\nassert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])=="+repr((i['hostname'],i['uid'],i['python_realpath'],i['python_version']))+"\n"
 def render(code,name):
  code=prefix+code;compile(code,'<R-C-readonly-readiness>','exec');blob=base64.b64encode(zlib.compress(code.encode(),9)).decode();cmd=i['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+blob+'\')))"';assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
  return dict(name=name,source=code,command=cmd,command_bytes=len(cmd.encode()))
 def probe(p):
  (R/(p['name']+'_probe.py')).write_text(p['source'],encoding='utf-8')
  r=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',p['command']],capture_output=True,timeout=35)
  v=dict(returncode=r.returncode,stdout=r.stdout.decode('utf-8','replace'),stderr=r.stderr.decode('utf-8','replace'),command_bytes=p['command_bytes']);put(R/(p['name']+'_transport.json'),v);assert r.returncode==0,(p['name'],v)
  got=json.loads(v['stdout']);put(R/(p['name']+'.json'),got);return got
 root=q['install_root'];out=q['output'];g=q['shared_matrix']['group_budget'];lim=q['resources']
 identity='''import subprocess,time
from datetime import datetime
i=IDENTITY;r=LIMITS;root=Path(ROOT);out=Path(OUTPUT)
for p in (root,out):assert not any(x.is_symlink() for x in (p,*p.parents)) and not os.path.lexists(p)
for p in (root.parent,out.parent):assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
argv=['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--format=csv,noheader,nounits']
a=[x.strip() for x in subprocess.check_output(argv+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free'],text=True,timeout=8).strip().split(',')]
assert a[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
assert int(a[4])<=r['idle_used_MiB'] and int(a[5])>=r['minimum_start_free_MiB']
assert not subprocess.check_output(argv+['--query-compute-apps=pid'],text=True,timeout=8).strip()
v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert free>=r['minimum_disk_bytes']+PAYLOAD and free>=GROUP_STORAGE
assert time.time()+GROUP_SECONDS<=datetime.fromisoformat(DEADLINE).timestamp()
rss=next(int(x.split()[1])*1024 for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('VmRSS:'));assert rss<=r['rss_bytes']
print(json.dumps(dict(utc=datetime.now().astimezone().isoformat(),GPU=a,disk_free_bytes=free,rss_bytes=rss,new_install_and_output_absent=True,canonical_writable_parents=True,matrix_time_storage_pass=True,group_GPU_window_guaranteed=False)))
'''
 fields={'IDENTITY':repr({k:i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')}),'LIMITS':repr({k:lim[k] for k in ('idle_used_MiB','minimum_start_free_MiB','minimum_disk_bytes','rss_bytes')}),'ROOT':repr(root),'OUTPUT':repr(out),'PAYLOAD':str(sum(r['local']['bytes'] for r in payload['files'])),'GROUP_STORAGE':str(g['resource_budget']['conservative_total_remaining_storage_bytes']),'GROUP_SECONDS':str(g['time_budget']['total_remaining_phase_seconds']),'DEADLINE':repr(g['time_budget']['hard_deadline_UTC'])}
 for k,v in fields.items():identity=identity.replace(k,v)
 beforeprobe=render(identity,'identity_resources_before');afterprobe=render(identity,'identity_resources_after')
 priorpath=B/'c1_materialization_preparation_v1/remaining300_preparation_v1/SBC_C1_remaining300_execution_request_vtsubp_v1.json';prior=load(priorpath)
 completion=B/'c1_materialization_preparation_v1/remaining300_preparation_v1/post_collection_freeze_audit_v1/downloaded/completion.json';cr=rec(completion)
 manifest_h=sha(json.dumps(q['reused_assets'],sort_keys=True,separators=(',',':')).encode())
 assets='''def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean(REQUEST);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==REQH;q=json.loads(b)
p=clean(q['output']+'/completion.json');b=p.read_bytes();assert len(b)==CSIZE and hashlib.sha256(b).hexdigest()==CH;c=json.loads(b)
assert c['request_sha256']==REQH and c['status']=='FULL315_JOINT_SUPPORT_PASS' and c['state_before']==c['state_after']
rows=q['reused_assets']+[r['labels'] for r in q['cases']]
for r in c['cases_new300']:
 p=clean(q['output']+'/'+r['cache_file']);rows.append(dict(path=str(p),bytes=p.stat().st_size,sha256=r['cache_sha256']))
refs={}
for r in rows:
 if r['path'] in refs:assert refs[r['path']]==r
 refs[r['path']]=r
rows=sorted(refs.values(),key=lambda r:r['path']);assert len(rows)==1009 and hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()==MANIFEST
for r in rows:
 p=clean(r['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 t=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=1009,manifest_sha256=MANIFEST)))
'''
 for k,v in [('REQUEST',repr(prior['control_paths'][0])),('REQH',repr(rec(priorpath)['sha256'])),('CSIZE',str(cr['bytes'])),('CH',repr(cr['sha256'])),('MANIFEST',repr(manifest_h))]:assets=assets.replace(k,v)
 assetprobe=render(assets,'reused1009_fresh_hashes')
 targets=[root,out]+[r['target'] for r in payload['files']]+q['control_paths'][1:]
 assert len(targets)==len(set(targets))==15
 targetprobe=render("targets="+repr(targets)+"\nfor x in targets:\n p=Path(x);assert p.is_absolute() and '..' not in p.parts and not any(s.is_symlink() for s in (p,*p.parents)) and not os.path.lexists(p),x\nprint(json.dumps(dict(absent=targets)))\n",'all_targets_absent')
 R.mkdir(exist_ok=False);stage='identity_resources_before'
 try:
  before=probe(beforeprobe);stage='reused1009_fresh_hashes';verified=probe(assetprobe);assert verified==dict(verified=1009,manifest_sha256=manifest_h)
  stage='all_targets_absent';assert probe(targetprobe)==dict(absent=targets)
  stage='identity_resources_after';after=probe(afterprobe);assert before['GPU'][:4]==after['GPU'][:4]
  ready=dict(status='READONLY_R_C_FC780_READINESS_PASS',request_sha256=H,identity=i,resources=lim,before=before,after=after,reused_assets_hashed=1009,reused_manifest_sha256=manifest_h,training_cases=315,new_files_absent=11,new_directories_absent=1,all_targets_absent=targets,group_time_storage_budget_pass=True,GPU_group_window_confirmation_still_required=True,training_authorized=False,remote_writes=0,model_imports=0,forward_calls=0,limitation='Current snapshot is not a GPU reservation or training authorization; repeat all guards before installation and execution.')
  rp=R/'readiness_receipt_v1.json';put(rp,ready);put(R/'verified1009_asset_manifest_v1.json',q['reused_assets']);put(R/'evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(R.iterdir()) if p.is_file()],self_included=False))
 except BaseException as e:
  put(R/'failure_receipt_v1.json',dict(status='READONLY_READINESS_FAILED_STOP_NO_RETRY',stage=stage,error=repr(e),remote_writes=0,model_calls=0));raise
 T.mkdir(exist_ok=False);ap=T/'SBC_R_C_FC780_vtsubp_transport_v1.tar.gz';members=[]
 for r in payload['files']:
  p=PurePosixPath(r['target']);assert p.parent==PurePosixPath(root);members.append(dict(local=r['local'],member=p.name,target=str(p)))
 assert len(members)==len({r['member'] for r in members})==11
 with ap.open('xb') as f,tarfile.open(fileobj=f,mode='w:gz') as tar:
  for r in members:tar.add(r['local']['path'],arcname=r['member'],recursive=False)
 with tarfile.open(ap,'r:gz') as tar:
  ms=tar.getmembers();assert [m.name for m in ms]==[r['member'] for r in members]
  for m,r in zip(ms,members):
   assert m.isfile() and not m.issym() and not m.islnk() and PurePosixPath(m.name).name==m.name
   b=tar.extractfile(m).read();assert len(b)==r['local']['bytes'] and sha(b)==r['local']['sha256'] and b==Path(r['local']['path']).read_bytes()
 ar=rec(ap)
 for suffix,txt in [('.sha256',ar['sha256']+'  '+ap.name+'\n'),('.size',str(ar['bytes'])+'\n')]:
  with Path(str(ap)+suffix).open('x',encoding='ascii') as f:f.write(txt)
 m=dict(schema='bcsp-sbc-R-C-FC780-no-overwrite-install-v1',status='FROZEN_11_FILE_MAPPING_SEPARATE_UPLOAD_INSTALL_TRAINING_AUTHORIZATION',request_sha256=H,identity=i,resources=lim,upload=dict(path='/home/jovyan/'+ap.name,bytes=ar['bytes'],sha256=ar['sha256']),upload_checksum_path='/home/jovyan/'+ap.name+'.sha256',upload_size_path='/home/jovyan/'+ap.name+'.size',new_install_root=root,directories_to_create=[root],files=[dict(member=r['member'],target=r['target'],bytes=r['local']['bytes'],sha256=r['local']['sha256']) for r in members],reused_assets=q['reused_assets'],reused_asset_count=1009,parents_to_revalidate=[str(PurePosixPath(root).parent),str(PurePosixPath(out).parent)],runtime_controls_must_be_absent=q['control_paths'][1:],output_must_be_absent=out,payload_caps=dict(members=11,total_uncompressed_bytes=sum(r['local']['bytes'] for r in members),max_member_bytes=max(r['local']['bytes'] for r in members)),install_policy=dict(no_overwrite=True,no_symlinks=True,exclusive_create=True,file_mode='0644',directory_mode='0755',new_root_only=True,no_environment_install=True,no_model_import=True,no_tests_or_training=True,fail_stop_no_retry=True,prewrite_revalidate_all_assets_resources_parents_targets=True),future_execution_counts=q['counts'],shared_matrix_budget=q['shared_matrix']['group_budget'],GPU_group_window_confirmation_required=True,GPU_group_window_confirmed=False,installation_authorized=False,execution_authorized=False,readiness_evidence=rec(rp),device_provenance=q['device_provenance'],checkpoint_or_training_cache_repackaging=False)
  # Write only the locally frozen transport mapping and receipts.
 mp=T/'SBC_R_C_FC780_vtsubp_install_mapping_v1.json';put(mp,m);put(T/'local_payload_sources_v1.json',dict(files=members,remote_writes=0))
 receipt=dict(status='R_C_11_FILE_TRANSPORT_AND_MAPPING_FROZEN',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),request=rec(qp),archive=ar,mapping=rec(mp),readiness=rec(rp),new_files=11,new_directories=1,reused_assets=1009,counts=q['counts'],GPU_group_window_confirmation_still_required=True,upload_performed=False,installation_authorized=False,training_authorized=False,remote_writes=0,model_calls=0)
 put(T/'transport_freeze_receipt_v1.json',receipt);put(T/'local_artifact_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(T.iterdir()) if p.is_file()],self_included=False))
 for r in load(T/'local_artifact_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
