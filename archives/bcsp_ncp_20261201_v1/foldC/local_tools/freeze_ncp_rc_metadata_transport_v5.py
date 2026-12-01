"""Local-only one-request v4 transport and exclusive supplemental install mapping."""
from pathlib import Path,PurePosixPath
import gzip,hashlib,json,tarfile
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/metadata_binding_revision_v5'
F=B/'pending_request_v5';T=B/'transport_o1g2ql_v5'
QH='118f8a9c8406e09b6f17ce73913c11d88da85f89f45d21d5a919ade64ca22dbc'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def exact(r):
 p=Path(r['path']);assert p.is_absolute() and p.is_file() and not any(x.is_symlink() for x in (p,*p.parents));x=rec(p);assert (x['bytes'],x['sha256'])==(r['bytes'],r['sha256']);return p
def save(p,x):
 with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
p3p=F/'P3_R_C_metadata_binding_v5_receipt.json';p3=json.loads(p3p.read_bytes());qp=exact(p3['request']);assert rec(qp)['sha256']==QH
for r in (p3['CPU_actual_metadata'],p3['CPU_retained_provider'],p3['failure_audit']):exact(r)
c=json.loads(exact(p3['CPU_actual_metadata']).read_bytes());ret=json.loads(exact(p3['CPU_retained_provider']).read_bytes());assert c['status']==ret['status']=='PASS' and c['tests']==9 and ret['tests']==44 and c['real_CUDA_calls']==c['training_steps']==0
q=json.loads(qp.read_bytes());assert not q['execution_authorized'] and q['revision']['version']==5
idxp=F/'future_payload_sources_v5.json';idx=json.loads(idxp.read_bytes());assert len(idx['files'])==idx['files_count']==1 and idx['new_directories']==[]
r=idx['files'][0];assert r['local']==str(qp) and r['remote']==q['control_paths'][0] and (r['bytes'],r['sha256'])==(qp.stat().st_size,QH)
root=PurePosixPath(idx['existing_install_root']);member=PurePosixPath(r['remote']).relative_to(root).as_posix();assert len(PurePosixPath(member).parts)==1 and member==qp.name
reuse={x['path']:x for x in idx['reused_assets']};assert len(reuse)==idx['reused_asset_count']==1308 and r['remote'] not in reuse
for b in list(q['bindings'].values())+q['reused_assets']+q['parent']['provider']+q['dependency_metadata']:
 x=reuse[b['path']];assert (x['bytes'],x['sha256'])==(b['bytes'],b['sha256'])
assert len(q['parent']['provider'])==6 and len(idx['expected_existing_root_members'])==8
for b in q['revision']['added_exact_metadata_bindings']:assert reuse[b['path']]['sha256']==b['sha256']
T.mkdir(exist_ok=False);name='NCP_R_C_FC780_metadatabound_request_o1g2ql_transport_v5.tar.gz';ap=T/name
with ap.open('xb') as raw:
 with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=6) as gz:
  with tarfile.open(fileobj=gz,mode='w|',format=tarfile.USTAR_FORMAT) as tf:
   info=tarfile.TarInfo(member);info.size=r['bytes'];info.mode=0o644;info.mtime=0;info.uid=info.gid=0;info.uname=info.gname=''
   with qp.open('rb') as f:tf.addfile(info,f)
with tarfile.open(ap,'r:gz') as tf:
 ms=tf.getmembers();assert len(ms)==1 and ms[0].isfile() and not ms[0].pax_headers and ms[0].name==member and ms[0].size==r['bytes'];raw=tf.extractfile(ms[0]).read();assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==QH
ar=rec(ap);cs=T/(name+'.sha256');sz=T/(name+'.size');mf=T/(name+'.members.json')
with cs.open('x',encoding='ascii',newline='\n') as f:f.write(ar['sha256']+'  '+name+'\n')
with sz.open('x',encoding='ascii',newline='\n') as f:f.write(str(ar['bytes'])+'\n')
save(mf,dict(schema='NCP-R-C-providerbound-request-exact1-members-v5',request_sha256=QH,archive_name=name,archive_bytes=ar['bytes'],archive_sha256=ar['sha256'],regular_members=1,directory_members=0,link_members=0,unpacked_bytes=r['bytes'],members=[dict(member=member,bytes=r['bytes'],sha256=QH)]))
remote='/home/jovyan/'+name
mapping=dict(schema='NCP-R-C-providerbound-request-exact1-exclusive-install-v5',status='LOCAL_SINGLE_REQUEST_TRANSPORT_FROZEN_INSTALL_EXECUTION_SEPARATE',request_sha256=QH,superseded_consumed_v4_request_sha256=q['revision']['supersedes_request_sha256'],all_prior_requests_must_not_execute=True,identity=q['identity'],resources=q['resources'],upload=dict(path=remote,bytes=ar['bytes'],sha256=ar['sha256']),upload_checksum_path=remote+'.sha256',upload_size_path=remote+'.size',upload_members=dict(path=remote+'.members.json',bytes=mf.stat().st_size,sha256=rec(mf)['sha256']),existing_install_root=str(root),directories_to_create=[],files=[dict(member=member,target=r['remote'],bytes=r['bytes'],sha256=QH)],reused_assets=idx['reused_assets'],reused_asset_count=1308,expected_existing_root_members=idx['expected_existing_root_members'],expected_root_members_after_install=sorted(idx['expected_existing_root_members']+[member]),paths_must_remain_absent=q['control_paths']+[q['output']],minimum_free_before_install_bytes=20132659200+r['bytes'],
 pre_write_conditions=['Revalidate hostname,uid,Python identity,GPU UUID/name/driver/memory; unchanged idle/freeGPU guards andnoactiveGPUprocess.','Revalidate archive andthree sidecars exactly; one regular member withv5 requesthash; no link,extra/duplicate/traversal member.','Rehash1308 reused assets, including four exact provider metadata files and allfour actual provider Python sources,unchanged nativeextension/frozenwheel andpriorfailed controls/artifacts; no environment orsource modification.','Existing root hasexacteight prior frozen files; no links,subdirectories oradded members. Newrequest,authorization,runtime andtrainingoutput absent; parents real/writable.','Disk >=18.75GiB staged envelope plus393512 payload bytes; unchanged4GiB freefloor,RAM>=8GiB,phase caps and20h group feasibility before2026-12-02 23:59 Beijing.'],
 install_policy=dict(files=1,new_directories=0,file_mode='0644',separate_authorization_required=True,overwrite=False,automatic_retry=False,automatic_rollback=False,stop_on_any_error=True,leave_partial_state_for_readonly_audit=True,modify_existing_files=False,modify_environment=False,modify_source=False,model_imports=False,run_tests=False,run_CUDA=False,run_training=False,create_authorization=False,create_runtime=False,cache_directory_permissions_added=False),execution_separate_authorization_required=True,post_installation='Separate formal readonly audit ofnewrequest andunchanged prioreight files (exactnine-file root) required; immediate readback isnot a substitute.',training_counts_if_later_authorized=q['counts'],metadata_binding_policy=dict(Python_sources=4,native_extensions=1,original_provider_six_records_preserved=True,new_exact_metadata_records=q['revision']['added_exact_metadata_bindings'],source_only_project_Python_sources=51),readiness='No new server connection orreadiness check during this localtransport step; allconditions mustbe revalidated beforeinstallation/execution.',evidence=dict(request=rec(qp),P3=rec(p3p),source_index=rec(idxp),previous_failed_start_freeze=p3['failure_audit'],CPU_actual_metadata=p3['CPU_actual_metadata'],CPU_retained_provider=p3['CPU_retained_provider']))
mp=T/'NCP_R_C_FC780_metadatabound_request_o1g2ql_install_mapping_v5.json';save(mp,mapping)
assert rec(qp)['sha256']==QH and int(sz.read_text())==ar['bytes'] and cs.read_text().strip()==ar['sha256']+'  '+name
save(T/'transport_freeze_receipt_v5.json',dict(status='PASS_LOCAL_EXACT1_V5_REQUEST_TRANSPORT_AND_MAPPING',request=rec(qp),archive=ar,checksum=rec(cs),sizefile=rec(sz),members=rec(mf),mapping=rec(mp),payload_files=1,new_directories=0,reused_asset_count=1308,request_unchanged=True,source_bytes_unchanged=True,source_and_archive_member_hash_verified=True,all_binding_records_accounted_for=True,server_operations=0,uploaded=False,installed=False,training_steps=0))
print(json.dumps(dict(status='PASS',archive=ar,mapping=rec(mp),payload_files=1,new_directories=0,reused_assets=1308,request_sha256=QH),ensure_ascii=False))
