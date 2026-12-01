"""Freeze a one-request supplemental transport; no server/installation/execution."""
from pathlib import Path,PurePosixPath
import gzip,hashlib,json,tarfile
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
O=B/'timm_binding_revision_v2';F=O/'pending_request_v2';T=O/'transport_o1g2ql_v2'
QH='e914fdcaefe2d8e0dcffd60599ad26f4343da88731b7acf17f73f88b2bf55277'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def exact(r):
 p=Path(r['path']);assert p.is_absolute() and p.is_file() and not any(x.is_symlink() for x in (p,*p.parents))
 x=rec(p);assert (x['bytes'],x['sha256'])==(r['bytes'],r['sha256']);return p
def save(p,x):
 with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
p3p=F/'P3_R_C_timm_binding_revision_v2_receipt.json';p3=json.loads(p3p.read_bytes());qp=exact(p3['request']);assert rec(qp)['sha256']==QH
for r in (p3['CPU'],p3['CPU_script'],p3['installation22_audit'],p3['field_investigation']):exact(r)
cpu=json.loads(exact(p3['CPU']).read_bytes());assert cpu['status']=='PASS' and cpu['tests']==8 and cpu['real_CUDA_calls']==cpu['real_training_steps']==0
q=json.loads(qp.read_bytes());assert q['execution_authorized'] is False and q['identity']['timm_version']==q['parent']['identity']['timm_version']=='1.0.27'
idxp=F/'future_payload_sources_v2.json';idx=json.loads(idxp.read_bytes());assert idx['files_count']==len(idx['files'])==1 and idx['new_directories']==[]
r=idx['files'][0];assert r['local']==str(qp) and r['remote']==q['control_paths'][0] and (r['bytes'],r['sha256'])==(qp.stat().st_size,QH)
root=PurePosixPath(idx['existing_install_root']);target=PurePosixPath(r['remote']);member=target.relative_to(root).as_posix()
assert len(PurePosixPath(member).parts)==1 and member==qp.name and str(root)==q['install_root']
reuse={x['path']:x for x in idx['reused_assets']};assert len(reuse)==idx['reused_asset_count']==1285 and str(target) not in reuse
for b in list(q['bindings'].values())+q['reused_assets']:
 x=reuse[b['path']];assert (x['bytes'],x['sha256'])==(b['bytes'],b['sha256'])
audit=json.loads(exact(p3['installation22_audit']).read_bytes());assert len(audit['files'])==22
for b in audit['files']:
 x=reuse[b['target']];assert (x['bytes'],x['sha256'])==(b['bytes'],b['sha256'])
T.mkdir(exist_ok=False);name='NCP_R_C_FC780_request_o1g2ql_transport_v2.tar.gz';archive=T/name
with archive.open('xb') as raw:
 with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0,compresslevel=6) as gz:
  with tarfile.open(fileobj=gz,mode='w|',format=tarfile.USTAR_FORMAT) as tf:
   info=tarfile.TarInfo(member);info.size=r['bytes'];info.mode=0o644;info.mtime=0;info.uid=info.gid=0;info.uname=info.gname=''
   with qp.open('rb') as fp:tf.addfile(info,fp)
with tarfile.open(archive,'r:gz') as tf:
 ms=tf.getmembers();assert len(ms)==1 and ms[0].isfile() and not ms[0].pax_headers and ms[0].name==member and ms[0].size==r['bytes']
 b=tf.extractfile(ms[0]).read();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==QH
ar=rec(archive);cs=T/(name+'.sha256');sz=T/(name+'.size');mf=T/(name+'.members.json')
with cs.open('x',encoding='ascii',newline='\n') as f:f.write(ar['sha256']+'  '+name+'\n')
with sz.open('x',encoding='ascii',newline='\n') as f:f.write(str(ar['bytes'])+'\n')
save(mf,dict(schema='NCP-R-C-FC780-request-exact1-members-v2',request_sha256=QH,archive_name=name,archive_bytes=ar['bytes'],archive_sha256=ar['sha256'],regular_members=1,directory_members=0,link_members=0,unpacked_bytes=r['bytes'],members=[dict(member=member,bytes=r['bytes'],sha256=QH)]))
remote='/home/jovyan/'+name
mapping=dict(schema='NCP-R-C-FC780-request-exact1-exclusive-install-v2',status='LOCAL_SUPPLEMENTAL_TRANSPORT_FROZEN_UPLOAD_INSTALL_TRAINING_SEPARATE',request_sha256=QH,superseded_request_sha256=q['revision']['supersedes_request_sha256'],old_request_must_not_execute=True,identity=q['identity'],resources=q['resources'],upload=dict(path=remote,bytes=ar['bytes'],sha256=ar['sha256']),upload_checksum_path=remote+'.sha256',upload_size_path=remote+'.size',upload_members=dict(path=remote+'.members.json',bytes=mf.stat().st_size,sha256=rec(mf)['sha256']),existing_install_root=str(root),directories_to_create=[],files=[dict(member=member,target=str(target),bytes=r['bytes'],sha256=QH)],reused_assets=idx['reused_assets'],reused_asset_count=1285,expected_existing_root_members=sorted(PurePosixPath(b['target']).name for b in audit['files']),expected_root_members_after_install=sorted([member]+[PurePosixPath(b['target']).name for b in audit['files']]),paths_must_remain_absent=q['control_paths']+[q['output']],minimum_free_before_install_bytes=20132659200+r['bytes'],
 pre_write_conditions=['Revalidate hostname,uid,Python identity,GPU UUID/name/driver/memory and unchanged idle/freeGPU guards.','Revalidate uploaded archive andthree sidecars; exactlyone regular member,new request exacthash; no link,extra member or traversal.','Rehash1285 reused assets, including all22 installed files; existing root contains exactly22 prior frozen regular members, no additions/links/subdirectories.','New request,authorization,runtime and training output absent; existing root and parents real,writable; preserve old request and all installed payload bytes.','Disk >=18.75GiB staged envelope plus373632 unpacked bytes; unchanged4GiB operation floor,RAM,per-arm limits and20h group feasibility before deadline2026-12-02 23:59 Beijing.'],
 install_policy=dict(files=1,new_directories=0,file_mode='0644',separate_authorization_required=True,overwrite=False,automatic_retry=False,automatic_rollback=False,stop_on_any_error=True,leave_partial_state_for_readonly_audit=True,modify_existing_files=False,modify_environment=False,model_imports=False,run_tests=False,run_CUDA=False,run_training=False,create_authorization=False,create_runtime=False),execution_separate_authorization_required=True,post_installation='Separate formal readonly audit ofnew request and unchanged22 original members (exact23-file root); immediate readback is not a substitute.',training_counts_if_later_authorized=q['counts'],evidence=dict(request=rec(qp),P3=rec(p3p),source_index=rec(idxp),installed22_freeze=p3['installation22_audit'],field_investigation=p3['field_investigation']))
mp=T/'NCP_R_C_FC780_request_o1g2ql_install_mapping_v2.json';save(mp,mapping)
assert rec(qp)['sha256']==QH and int(sz.read_text())==ar['bytes'] and cs.read_text().strip()==ar['sha256']+'  '+name
save(T/'transport_freeze_receipt_v2.json',dict(status='PASS_LOCAL_EXACT1_SUPPLEMENTAL_TRANSPORT_AND_MAPPING',request=rec(qp),archive=ar,checksum=rec(cs),sizefile=rec(sz),members=rec(mf),mapping=rec(mp),payload_files=1,new_directories=0,reused_asset_count=1285,original22_payload_files_preserved=True,request_unchanged=True,only_request_packaged=True,source_and_archive_member_hashes_verified=True,server_operations=0,uploaded=False,installed=False,training_steps=0))
print(json.dumps(dict(status='PASS',archive=ar,mapping=rec(mp),files=1,new_directories=0,reused_assets=1285,request_sha256=QH),ensure_ascii=False))
