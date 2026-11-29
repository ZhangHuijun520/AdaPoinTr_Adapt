"""Fresh server read-only checks then local two-member supplemental transport freeze."""
from pathlib import Path,PurePosixPath
import datetime,hashlib,importlib.util,json,tarfile
D=Path(__file__).resolve().parent;V=D/'cache_readback_request_v2';R=V/'server_readiness_v1';T=V/'transport_vtsubp_v2'
H='df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def put(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 qp=V/'SBC_C1_pilot15_execution_request_vtsubp_v2.json';assert rec(qp)['sha256']==H;q=load(qp)
 for r in load(V/'evidence_sha256_index_v2.json')['files']:assert rec(Path(r['path']))==r
 payload=load(V/'pending_installation_payload_sources_v2.json');assert len(payload['new_files'])==2 and payload['reused_assets']==q['reused_assets'] and len(q['reused_assets'])==92
 for r in payload['new_files']:assert rec(Path(r['local']['path']))==r['local']
 spec=importlib.util.spec_from_file_location('ro_probe',D/'audit_C1_post_installation_v1.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a);a.O=R
 R.mkdir(exist_ok=False);i=q['identity']
 got=a.probe("import json,subprocess\nfrom pathlib import Path\nassert str(Path(sys.executable).resolve())=="+repr(i['python_realpath'])+"\nr=subprocess.run(['/usr/bin/nvidia-smi','--id="+i['gpu_uuid']+"','--query-gpu=uuid,name,driver_version,memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8)\nassert r.returncode==0,r.stderr\nprint(json.dumps([x.strip() for x in r.stdout.strip().split(',')]))\n",'identity_GPU')
 assert got==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
 oldq=load(D/'SBC_C1_pilot15_execution_request_vtsubp_v1.json')
 prefix='''import json,hashlib,stat
from pathlib import Path
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean(OLD);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==HASH;q=json.loads(b)
'''.replace('OLD',repr(oldq['control_paths'][0])).replace('HASH',repr('08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375'))
 assets=prefix+'''rows=q['reused_assets']+[q['bindings'][k] for k in ('prefix','scope')]+[r['labels'] for r in q['cases']];refs={}
for r in rows:
 if r['path'] in refs:assert refs[r['path']]==r
 refs[r['path']]=r
assert len(refs)==92
for r in refs.values():
 p=clean(r['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 t=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(count=92,manifest_sha256=hashlib.sha256(json.dumps(list(refs.values()),sort_keys=True,separators=(',',':')).encode()).hexdigest())))
'''
 verified=a.probe(assets,'reused92_fresh_hashes');assert verified==dict(count=92,manifest_sha256=sha(json.dumps(q['reused_assets'],sort_keys=True,separators=(',',':')).encode()))
 partition=prefix+'''r=q['parent']['fold'];p=clean(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
f=json.loads(b)['folds']['C'];ids=[r['case_id'] for r in q['cases']]
assert len(ids)==15 and len({r['source_id'] for r in q['cases']})==15 and set(ids)<=set(f['train_case_ids']) and not set(ids)&set(f['dev_case_ids'])
print(json.dumps(dict(cases=15,distinct_training_sources=15,development_excluded=True)))
'''
 assert a.probe(partition,'C_partition')==dict(cases=15,distinct_training_sources=15,development_excluded=True)
 targets=[q['install_root'],q['output']]+q['control_paths']+[q['bindings']['worker']['path']]
 support=q['parent']['p2_support']
 check=prefix+'''import types,time
from datetime import datetime
sup=SUP;p=clean(sup['path']);b=p.read_bytes();assert len(b)==sup['bytes'] and hashlib.sha256(b).hexdigest()==sup['sha256']
s=types.ModuleType('C1_v2_readonly_resources');exec(compile(b,str(p),'exec'),s.__dict__)
targets=TARGETS
for x in targets:assert not os.path.lexists(clean(x)),x
for x in PARENTS:
 p=clean(x);assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
assert time.time()+q['resources']['wall_seconds']<=datetime.fromisoformat(q['deadline_UTC']).timestamp()
print(json.dumps(dict(new_targets_absent=True,canonical_writable_parents=True,deadline_full_budget_pass=True,resources=s.resources(dict(identity=q['identity'],resources=q['resources']),Path(OUTPUT),initial=True))))
'''.replace('SUP',repr(support)).replace('TARGETS',repr(targets)).replace('PARENTS',repr([str(PurePosixPath(q['install_root']).parent),str(PurePosixPath(q['output']).parent)])).replace('OUTPUT',repr(q['output']))
 resource=a.probe(check,'new_targets_resources');assert resource['new_targets_absent'] and resource['canonical_writable_parents'] and resource['deadline_full_budget_pass']
 readiness=dict(status='C1_PILOT15_V2_FRESH_SERVER_READONLY_READINESS_PASS',request_sha256=H,identity=i,reused_assets_freshly_hashed=92,manifest=verified,training_cases=15,development_excluded=True,new_targets_absent=True,canonical_writable_parents=True,deadline_full_budget_pass=True,resources=resource['resources'],remote_writes=0,model_imports=0,forward_calls=0,CUDA_preflight=False,limitation='Snapshot only; revalidate before separately authorized installation/execution. No new C support or final state/RNG admission established.')
 rp=R/'readiness_receipt_v1.json';put(rp,readiness);put(R/'verified92_asset_manifest_v1.json',q['reused_assets']);put(R/'evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(R.iterdir()) if p.is_file()],self_included=False))
 T.mkdir(exist_ok=False);ap=T/'SBC_C1_pilot15_vtsubp_transport_v2.tar.gz';members=[]
 for r in payload['new_files']:
  target=PurePosixPath(r['target']);assert target.parent==PurePosixPath(q['install_root'])
  members.append(dict(local=r['local'],member=target.name,target=str(target)))
 with ap.open('xb') as f,tarfile.open(fileobj=f,mode='w:gz') as tar:
  for r in members:tar.add(r['local']['path'],arcname=r['member'],recursive=False)
 with tarfile.open(ap,'r:gz') as tar:
  ms=tar.getmembers();assert len(ms)==2 and [x.name for x in ms]==[r['member'] for r in members]
  for x,r in zip(ms,members):
   assert x.isfile() and not x.issym() and not x.islnk() and x.name==PurePosixPath(x.name).name
   b=tar.extractfile(x).read();assert len(b)==r['local']['bytes'] and sha(b)==r['local']['sha256']
 ar=rec(ap)
 for suffix,text in [('.sha256',ar['sha256']+'  '+ap.name+'\n'),('.size',str(ar['bytes'])+'\n')]:
  with Path(str(ap)+suffix).open('x',encoding='ascii') as f:f.write(text)
 mapping=dict(schema='bcsp-sbc-C1-pilot15-no-overwrite-install-v2',status='FROZEN_SUPPLEMENTAL_TWO_FILE_MAPPING_SEPARATE_UPLOAD_INSTALL_EXECUTION',request_sha256=H,identity=i,resources=q['resources'],upload=dict(path='/home/jovyan/'+ap.name,bytes=ar['bytes'],sha256=ar['sha256']),upload_checksum_path='/home/jovyan/'+ap.name+'.sha256',upload_size_path='/home/jovyan/'+ap.name+'.size',new_install_root=q['install_root'],directories_to_create=[q['install_root']],files=[dict(member=r['member'],target=r['target'],bytes=r['local']['bytes'],sha256=r['local']['sha256']) for r in members],reused_assets=q['reused_assets'],reused_asset_count=92,parents_to_revalidate=[str(PurePosixPath(q['install_root']).parent),str(PurePosixPath(q['output']).parent)],runtime_controls_must_be_absent=q['control_paths'][1:],output_must_be_absent=q['output'],payload_caps=dict(members=2,total_uncompressed_bytes=sum(r['local']['bytes'] for r in members),max_member_bytes=max(r['local']['bytes'] for r in members)),install_policy=dict(no_overwrite=True,no_symlinks=True,exclusive_create=True,file_mode='0644',directory_mode='0755',new_root_only=True,no_environment_install=True,no_model_import=True,no_tests_or_collection=True,fail_stop_no_retry=True,prewrite_revalidate_all_assets_resources_parents_targets=True),future_execution_counts=q['counts'],installation_authorized=False,execution_authorized=False,remaining300_authorized=False,training_authorized=False,readiness_evidence=rec(rp),prior_failed_evidence_preserved=True,failed_cache_reuse=False,device_provenance='Current vtsubp/4090D/550.107.02 collection; historical C mother GPU differs; original continuity condition not retroactively passed.')
 mp=T/'SBC_C1_pilot15_vtsubp_install_mapping_v2.json';put(mp,mapping);put(T/'local_payload_sources_v2.json',dict(files=members,server_writes=0))
 receipt=dict(status='C1_PILOT15_V2_TWO_FILE_TRANSPORT_AND_MAPPING_FROZEN',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),request=rec(qp),archive=ar,mapping=rec(mp),readiness=rec(rp),members=2,new_directories=1,reused_assets=92,counts=q['counts'],upload_performed=False,installation_authorized=False,execution_authorized=False,server_writes=0,model_calls=0)
 put(T/'transport_freeze_receipt_v2.json',receipt);put(T/'local_artifact_sha256_index_v2.json',dict(files=[rec(p) for p in sorted(T.iterdir()) if p.is_file()],self_included=False))
 for r in load(T/'local_artifact_sha256_index_v2.json')['files']:assert rec(Path(r['path']))==r
 print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
