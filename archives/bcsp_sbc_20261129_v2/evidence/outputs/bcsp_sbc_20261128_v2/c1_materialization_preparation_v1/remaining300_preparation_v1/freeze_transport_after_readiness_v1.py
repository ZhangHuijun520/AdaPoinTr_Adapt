"""Bounded fresh read-only 409-asset readiness, then local 302-member transport."""
from pathlib import Path,PurePosixPath
import base64,datetime,hashlib,json,subprocess,tarfile,zlib
D=Path(__file__).resolve().parent;C=D.parent;R=D/'server_readiness_v1';T=D/'transport_vtsubp_v1'
H='92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def put(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 qp=D/'SBC_C1_remaining300_execution_request_vtsubp_v1.json';assert rec(qp)['sha256']==H;q=load(qp)
 for r in load(D/'request_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 payload=load(D/'minimal_payload_sources_v1.json');assert len(payload['files'])==302 and len(q['reused_assets'])==409 and payload['reused_assets']==q['reused_assets']
 for r in payload['files']:assert rec(Path(r['local']['path']))==r['local']
 i=q['identity'];prefix="import os,socket,sys,json,hashlib,stat\nfrom pathlib import Path\nassert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])=="+repr((i['hostname'],i['uid'],i['python_realpath'],i['python_version']))+"\n"
 def render(code,name):
  code=prefix+code;compile(code,'<C1-remaining300-readonly>','exec');blob=base64.b64encode(zlib.compress(code.encode(),9)).decode()
  cmd=i['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+blob+'\')))"';assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
  return dict(name=name,source=code,command=cmd,command_bytes=len(cmd.encode()))
 def probe(p):
  (R/(p['name']+'_probe.py')).write_text(p['source'],encoding='utf-8')
  proc=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',p['command']],capture_output=True,timeout=35)
  v=dict(returncode=proc.returncode,stdout=proc.stdout.decode('utf-8','replace'),stderr=proc.stderr.decode('utf-8','replace'),command_bytes=p['command_bytes']);put(R/(p['name']+'_transport.json'),v);assert proc.returncode==0,(p['name'],v)
  result=json.loads(v['stdout']);put(R/(p['name']+'.json'),result);return result
 gpu=render("import subprocess\np=subprocess.run(['/usr/bin/nvidia-smi','--id="+i['gpu_uuid']+"','--query-gpu=uuid,name,driver_version,memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8)\nassert p.returncode==0,p.stderr\nprint(json.dumps([x.strip() for x in p.stdout.strip().split(',')]))\n",'identity_GPU')
 check='''def exact(r):
 p=Path(r['path']);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 t=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
 return dict(r,verified=True)
'''
 batches=[]
 for start in range(0,409,6):
  rows=q['reused_assets'][start:start+6];batches.append((rows,render(check+'rows='+repr(rows)+'\nprint(json.dumps([exact(r) for r in rows]))\n','assets_'+str(start//6+1).zfill(2))))
 pilot_path=q['pilot']['completion']['path'];pilot_hash=q['pilot']['completion']['sha256'];old=P=C/'cache_readback_request_v2/SBC_C1_pilot15_execution_request_vtsubp_v2.json';oldq=load(old)
 remote_prefix='''def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean(OLD);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==OLDH;old=json.loads(b)
r=old['parent']['fold'];p=clean(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'];fold=json.loads(b)['folds']['C']
ids=fold['train_case_ids'];pilot=[r['case_id'] for r in old['cases']];new=[x for x in ids if x not in set(pilot)]
assert len(ids)==len(set(ids))==315 and len(new)==300 and len(pilot)==15 and not set(ids)&set(fold['dev_case_ids'])
'''.replace('OLDH',repr(rec(old)['sha256'])).replace('OLD',repr(oldq['control_paths'][0]))
 part=render(remote_prefix+"print(json.dumps(dict(canonical_case_ids_315=ids,new_case_ids_300=new,pilot_case_ids=pilot,train_sources=fold['train_sources'],development_excluded=True)))\n",'C_partition')
 target_code=remote_prefix+'''import types,time
from datetime import datetime
root=clean(ROOT);out=clean(OUTPUT)
targets=[root,root/'labels',out,root/REQUEST,root/WORKER,root/AUTH,root/RUNTIME]+[root/'labels'/(cid+'_labels.npz') for cid in new]
assert len(targets)==len(set(targets))==307
for p in targets:assert not os.path.lexists(p),str(p)
for p in (root.parent,out.parent):assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
r=old['parent']['p2_support'];p=clean(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
s=types.ModuleType('C300_readonly_resources');exec(compile(b,str(p),'exec'),s.__dict__)
assert time.time()+old['resources']['wall_seconds']<=datetime.fromisoformat(old['deadline_UTC']).timestamp()
print(json.dumps(dict(new_targets=sorted(str(p) for p in targets),deadline_full_budget_pass=True,canonical_writable_parents=True,resources=s.resources(dict(identity=old['identity'],resources=old['resources']),out,initial=True))))
'''
 for k,v in [('ROOT',q['install_root']),('OUTPUT',q['output']),('REQUEST',Path(q['control_paths'][0]).name),('WORKER',Path(q['bindings']['worker']['path']).name),('AUTH',Path(q['control_paths'][1]).name),('RUNTIME',Path(q['control_paths'][2]).name)]:target_code=target_code.replace(k,repr(v))
 targets=render(target_code,'new_targets_resources')
 R.mkdir(exist_ok=False);stage='identity_GPU'
 try:
  assert probe(gpu)==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
  verified=[]
  for rows,p in batches:
   stage=p['name'];got=probe(p);assert got==[dict(r,verified=True) for r in rows];verified.extend(got)
   if len(verified)%60==0 or len(verified)==409:print('VERIFIED_ASSETS',len(verified),flush=True)
  stage='C_partition';partition=probe(part);assert partition['canonical_case_ids_315']==q['canonical_case_ids_315'] and partition['new_case_ids_300']==[r['case_id'] for r in q['cases']] and partition['pilot_case_ids']==q['pilot']['case_ids'] and len(partition['train_sources'])==63
  stage='new_targets_resources';resource=probe(targets)
  expected=[q['install_root'],q['install_root']+'/labels',q['output']]+q['control_paths']+[q['bindings']['worker']['path']]+[r['labels']['path'] for r in q['cases']]
  assert sorted(expected)==resource['new_targets'] and resource['canonical_writable_parents'] and resource['deadline_full_budget_pass']
  rp=R/'readiness_receipt_v1.json';put(rp,dict(status='C1_REMAINING300_FRESH_SERVER_READONLY_READINESS_PASS',request_sha256=H,identity=i,reused_assets_hashed=409,pilot_caches_rehashed=15,training_input_cases_hashed=315,new_training_cases=300,reused_cases=15,exact_C_partition_verified=True,development_excluded=True,new_files_absent=302,new_directories_absent=2,all_new_targets_absent=True,canonical_writable_parents=True,resources=resource['resources'],deadline_full_budget_pass=True,remote_writes=0,model_imports=0,CUDA_calls=0,limitation='Snapshot only; all conditions must be revalidated before separately authorized installation/execution. Not full315 support or accuracy evidence.'))
  put(R/'verified409_asset_manifest_v1.json',verified);put(R/'evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(R.iterdir()) if p.is_file()],self_included=False))
 except BaseException as e:
  put(R/'failure_receipt_v1.json',dict(status='READONLY_READINESS_FAILED_STOP_NO_RETRY',stage=stage,error=repr(e),remote_writes=0,model_calls=0));raise
 # Local transport creation only, after every remote check has passed.
 T.mkdir(exist_ok=False);ap=T/'SBC_C1_remaining300_vtsubp_transport_v1.tar.gz';members=[];root=PurePosixPath(q['install_root'])
 for r in payload['files']:
  target=PurePosixPath(r['target']);rel=target.relative_to(root).as_posix();assert not rel.startswith('../')
  members.append(dict(local=r['local'],member=rel,target=str(target)))
 assert len(members)==len({r['member'] for r in members})==302
 with ap.open('xb') as f,tarfile.open(fileobj=f,mode='w:gz') as tar:
  for r in members:tar.add(r['local']['path'],arcname=r['member'],recursive=False)
 with tarfile.open(ap,'r:gz') as tar:
  ms=tar.getmembers();assert [x.name for x in ms]==[r['member'] for r in members]
  for x,r in zip(ms,members):
   n=PurePosixPath(x.name);assert x.isfile() and not x.issym() and not x.islnk() and not n.is_absolute() and '..' not in n.parts
   b=tar.extractfile(x).read();assert len(b)==r['local']['bytes'] and sha(b)==r['local']['sha256'] and b==Path(r['local']['path']).read_bytes()
 ar=rec(ap)
 for suffix,text in [('.sha256',ar['sha256']+'  '+ap.name+'\n'),('.size',str(ar['bytes'])+'\n')]:
  with Path(str(ap)+suffix).open('x',encoding='ascii') as f:f.write(text)
 mapping=dict(schema='bcsp-sbc-C1-remaining300-no-overwrite-install-v1',status='FROZEN_EXACT_302_FILE_MAPPING_SEPARATE_UPLOAD_INSTALL_EXECUTION',request_sha256=H,identity=i,resources=q['resources'],upload=dict(path='/home/jovyan/'+ap.name,bytes=ar['bytes'],sha256=ar['sha256']),upload_checksum_path='/home/jovyan/'+ap.name+'.sha256',upload_size_path='/home/jovyan/'+ap.name+'.size',new_install_root=q['install_root'],directories_to_create=payload['new_directories'],files=[dict(member=r['member'],target=r['target'],bytes=r['local']['bytes'],sha256=r['local']['sha256']) for r in members],reused_assets=q['reused_assets'],reused_asset_count=409,parents_to_revalidate=[str(root.parent),str(PurePosixPath(q['output']).parent)],runtime_controls_must_be_absent=q['control_paths'][1:],output_must_be_absent=q['output'],payload_caps=dict(members=302,total_uncompressed_bytes=sum(r['local']['bytes'] for r in members),max_member_bytes=max(r['local']['bytes'] for r in members)),install_policy=dict(no_overwrite=True,no_symlinks=True,exclusive_create=True,file_mode='0644',directory_mode='0755',new_root_only=True,no_environment_install=True,no_model_import=True,no_tests_or_collection=True,fail_stop_no_retry=True,prewrite_revalidate_all_assets_resources_parents_targets=True),future_execution_counts=q['counts'],pilot_caches_reused=15,pilot_cache_copying=False,checkpoint_or_input_repackaging=False,installation_authorized=False,execution_authorized=False,training_authorized=False,readiness_evidence=rec(rp),device_provenance='vtsubp/4090D/550.107.02 collection; C donor historical GPU differs; original device continuity not retroactively passed.')
 mp=T/'SBC_C1_remaining300_vtsubp_install_mapping_v1.json';put(mp,mapping);put(T/'local_payload_sources_v1.json',dict(files=members,remote_writes=0))
 receipt=dict(status='C1_REMAINING300_302_FILE_TRANSPORT_AND_MAPPING_FROZEN',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),request=rec(qp),archive=ar,mapping=rec(mp),readiness=rec(rp),members=302,new_directories=2,reused_assets=409,reused_caches=15,counts=q['counts'],upload_performed=False,installation_authorized=False,execution_authorized=False,remote_writes=0,model_calls=0)
 put(T/'transport_freeze_receipt_v1.json',receipt);put(T/'local_artifact_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(T.iterdir()) if p.is_file()],self_included=False))
 for r in load(T/'local_artifact_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
