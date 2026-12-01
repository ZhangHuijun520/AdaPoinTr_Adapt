"""Local exact3 source-only transport after readonly1290-asset/device revalidation."""
from pathlib import Path,PurePosixPath
import ast,gzip,hashlib,json,tarfile
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/source_only_revision_v3'
F=B/'pending_request_v3';T=B/'transport_o1g2ql_v3'
QH='0fcf758bb16309a8c5924eb28ca468bdf106ca1a2157c31078db14febbfadbd8'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def exact(r,k='path'):
 p=Path(r[k]);assert p.is_absolute() and p.is_file() and not any(x.is_symlink() for x in (p,*p.parents))
 s=rec(p);assert (s['bytes'],s['sha256'])==(r['bytes'],r['sha256']);return p
def save(p,x):
 with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
p3p=F/'P3_R_C_source_only_revision_v3_receipt.json';p3=json.loads(p3p.read_bytes());qp=exact(p3['request']);assert rec(qp)['sha256']==QH
for r in p3['new_sources']+[p3['CPU'],p3['CPU_script'],p3['CPU_child'],p3['original_failure_audit']]:exact(r)
c=json.loads(exact(p3['CPU']).read_bytes());assert c['status']=='PASS' and c['tests']==34 and c['real_file_guard_subprocesses']==10
q=json.loads(qp.read_bytes());assert not q['execution_authorized'] and q['revision']['version']==3
idxp=F/'future_payload_sources_v3.json';idx=json.loads(idxp.read_bytes());assert idx['files_count']==len(idx['files'])==3 and idx['new_directories']==[q['install_root']]
readyp=B/'server_readonly_v3/readiness_receipt_v3.json';ready=json.loads(readyp.read_bytes());assert ready['status']=='PASS_READONLY_V3_DEVICE1290_TARGETS_READY_FOR_LOCAL_TRANSPORT' and ready['request_sha256']==QH and ready['reused_assets']==1290
canonical=hashlib.sha256(json.dumps(sorted(idx['reused_assets'],key=lambda r:r['path']),sort_keys=True,separators=(',',':')).encode()).hexdigest();assert canonical==ready['binding_list_sha256']
assert ready['resources']['identity']==q['identity'] and ready['resources']['free_bytes']>=ready['minimum_preinstall_free_bytes'] and ready['local_free_bytes']>=38654705664
root=PurePosixPath(q['install_root']);assert str(root) in ready['targets']['absent'] and q['output'] in ready['targets']['absent']
rows=[]
for r in idx['files']:
 p=exact(r,'local');n=PurePosixPath(r['remote']).relative_to(root)
 assert len(n.parts)==1 and n.name not in ('.','..') and '\\' not in str(n)
 if p.suffix=='.py':ast.parse(p.read_bytes())
 rows.append(dict(member=n.as_posix(),target=r['remote'],bytes=r['bytes'],sha256=r['sha256'],local=str(p)))
rows.sort(key=lambda r:r['member']);assert len({r['target'] for r in rows})==3
new={r['target']:r for r in rows};reuse={r['path']:r for r in idx['reused_assets']};assert len(reuse)==1290 and not set(new)&set(reuse)
for r in list(q['bindings'].values())+q['reused_assets']:
 x=new.get(r['path'],reuse.get(r['path']));assert x and (x['bytes'],x['sha256'])==(r['bytes'],r['sha256'])
assert new[q['control_paths'][0]]['sha256']==QH
source_scope=json.loads((F/'source_only_python_binding_scope_v3.json').read_bytes());assert source_scope['source_count']==49 and source_scope['cache_files_included']==0
for r in source_scope['files']:
 x=new.get(r['path'],reuse.get(r['path']));assert x and (x['bytes'],x['sha256'])==(r['bytes'],r['sha256'])
T.mkdir(exist_ok=False);name='NCP_R_C_FC780_sourceonly_o1g2ql_transport_v3.tar.gz';ap=T/name
with ap.open('xb') as raw:
 with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=6) as gz:
  with tarfile.open(fileobj=gz,mode='w|',format=tarfile.USTAR_FORMAT) as tf:
   for r in rows:
    p=exact(r,'local');s=p.stat();info=tarfile.TarInfo(r['member']);info.size=r['bytes'];info.mode=0o644;info.mtime=0;info.uid=info.gid=0;info.uname=info.gname=''
    with p.open('rb') as fp:tf.addfile(info,fp)
    assert (s.st_size,s.st_mtime_ns)==(p.stat().st_size,p.stat().st_mtime_ns)
members=[]
with tarfile.open(ap,'r:gz') as tf:
 ms=tf.getmembers();assert len(ms)==len({m.name for m in ms})==3
 expected={r['member']:r for r in rows}
 for m in ms:
  assert m.isfile() and not m.pax_headers and m.name in expected
  r=expected[m.name];raw=tf.extractfile(m).read();assert len(raw)==m.size==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']
  members.append(dict(member=m.name,bytes=m.size,sha256=r['sha256']))
ar=rec(ap);cs=T/(name+'.sha256');sz=T/(name+'.size');mf=T/(name+'.members.json');unpacked=sum(r['bytes'] for r in rows)
with cs.open('x',encoding='ascii',newline='\n') as f:f.write(ar['sha256']+'  '+name+'\n')
with sz.open('x',encoding='ascii',newline='\n') as f:f.write(str(ar['bytes'])+'\n')
save(mf,dict(schema='NCP-R-C-sourceonly-exact3-members-v3',request_sha256=QH,archive_name=name,archive_bytes=ar['bytes'],archive_sha256=ar['sha256'],regular_members=3,directory_members=0,link_members=0,unpacked_bytes=unpacked,members=members))
remote='/home/jovyan/'+name
mapping=dict(schema='NCP-R-C-sourceonly-exact3-exclusive-install-v3',status='LOCAL_TRANSPORT_FROZEN_UPLOAD_INSTALL_TRAINING_SEPARATE',request_sha256=QH,superseded_consumed_request_sha256=q['revision']['supersedes_request_sha256'],old_requests_must_not_execute=True,identity=q['identity'],resources=q['resources'],upload=dict(path=remote,bytes=ar['bytes'],sha256=ar['sha256']),upload_checksum_path=remote+'.sha256',upload_size_path=remote+'.size',upload_members=dict(path=remote+'.members.json',bytes=mf.stat().st_size,sha256=rec(mf)['sha256']),new_install_root=str(root),directories_to_create=[str(root)],files=[{k:r[k] for k in ('member','target','bytes','sha256')} for r in rows],reused_assets=idx['reused_assets'],reused_asset_count=1290,paths_must_remain_absent=[q['install_root']]+q['control_paths']+[q['output']],minimum_free_before_install_bytes=20132659200+unpacked,
 pre_write_conditions=['Revalidate exact hostname,uid,Python identity,GPU UUID/name/driver/memory; preserve idle<=256MiB/startfree>=20480MiB andnoactiveGPUprocess gates.','Revalidate uploaded archive andallthree sidecars; exactthree regular-member inventory; reject links,extra/duplicate/traversal paths.','Rehashall1290 reused assets, including25 old installation/control files andtwo frozen failure artifacts; preserve old failed request/evidence.','New root,allthree targets,new authorization/runtime andnew output absent; parents real andwritable; no linked application paths.','Disk >=18.75GiB staged envelope plus unpacked bytes,RAM>=8GiB and20h group budget still fits2026-12-02 23:59 Beijing; unchanged per-phase resource guards.'],
 install_policy=dict(files=3,new_directories=1,file_mode='0644',separate_authorization_required=True,overwrite=False,automatic_retry=False,automatic_rollback=False,stop_on_any_error=True,leave_partial_state_for_readonly_audit=True,model_imports=False,run_tests=False,run_CUDA=False,run_training=False,create_authorization=False,create_runtime=False,modify_environment=False,modify_existing_files=False,cache_directory_permissions_added=False),execution_separate_authorization_required=True,post_installation='Separate formal readonly exactthree-file/one-directory installation freeze audit required. Immediate readback is not a substitute.',training_counts_if_later_authorized=q['counts'],source_only_policy=dict(exact_request_derived_project_python_sources=49,cache_permission_expansion=False,original_project_guard_unchanged=True,environment_and_binary_loaders_unchanged=True),group_policy=dict(GPU_reserved_seconds=21600,total_remaining_seconds=72000,deadline_Beijing='2026-12-02 23:59',required_staged_start_free_bytes=20132659200,foldD_requires_C_verified_local_archive_and_separate_cleanup_authorization=True),evidence=dict(request=rec(qp),P3=rec(p3p),source_index=rec(idxp),fresh_readiness=rec(readyp),prior_failed_start_freeze=p3['original_failure_audit']))
mp=T/'NCP_R_C_FC780_sourceonly_o1g2ql_install_mapping_v3.json';save(mp,mapping)
assert rec(qp)['sha256']==QH and int(sz.read_text())==ar['bytes'] and cs.read_text().strip()==ar['sha256']+'  '+name
save(T/'transport_freeze_receipt_v3.json',dict(status='PASS_LOCAL_EXACT3_SOURCE_ONLY_TRANSPORT_AND_MAPPING',request=rec(qp),archive=ar,checksum=rec(cs),sizefile=rec(sz),members=rec(mf),mapping=rec(mp),fresh_readiness=rec(readyp),payload_files=3,new_directories=1,reused_asset_count=1290,unpacked_bytes=unpacked,all_source_and_member_hashes_verified=True,full_request_binding_closure_verified=True,request_unchanged=True,source_guard_permissions_unchanged=True,server_writes=0,uploaded=False,installed=False,training_steps=0))
print(json.dumps(dict(status='PASS',archive=ar,mapping=rec(mp),payload_files=3,new_directories=1,reused_assets=1290,request_sha256=QH,unpacked_bytes=unpacked),ensure_ascii=False))
