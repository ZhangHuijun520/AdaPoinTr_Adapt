"""Local22-file transport only. No server, installation, authorization or training."""
from pathlib import Path,PurePosixPath
import ast,gzip,hashlib,json,tarfile
R=Path(__file__).resolve().parent.parent
O=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
F=O/'pending_request_v1';T=O/'transport_o1g2ql_v1'
QH='b6f1220a7dd5b8d194a1180e98307c04d085c70c92330a762c9a22c3f6b1d2b2'
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):h.update(b)
 return h.hexdigest()
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=digest(p))
def exact(r,key='path'):
 p=Path(r[key]);assert p.is_absolute() and p.is_file() and not any(x.is_symlink() for x in (p,*p.parents)),str(p)
 assert p.stat().st_size==r['bytes'] and digest(p)==r['sha256'],str(p)
 return p
def save(p,x):
 with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
idx=json.loads((F/'future_payload_sources_v1.json').read_bytes());p3=json.loads((F/'P3_R_C_final_training_preparation_receipt_v1.json').read_bytes())
qp=exact(p3['request']);assert digest(qp)==QH
q=json.loads(qp.read_bytes());assert q['execution_authorized'] is False and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION'
assert p3['status']=='P3_PASS_FINAL_R_C_REQUEST_FROZEN_NOT_EXECUTED'
for r in p3['sources']+[p3['CPU'],p3['CPU_script'],p3['reference630'],p3['readiness']['evidence']]:exact(r)
cpu=json.loads(exact(p3['CPU']).read_bytes());assert cpu['status']=='PASS' and cpu['tests']==15 and cpu['real_training_steps']==cpu['CUDA_calls']==0
assert len(idx['files'])==idx['files_count']==22 and idx['new_directories']==[q['install_root']]
root=PurePosixPath(q['install_root']);assert root.parent==PurePosixPath(q['parent']['project'])/'third_party'
rows=[]
for r in idx['files']:
 p=exact(r,'local');target=PurePosixPath(r['remote']);n=target.relative_to(root)
 assert target.is_absolute() and len(n.parts)==1 and n.name not in ('.','..') and '\\' not in str(n)
 if p.suffix=='.py':ast.parse(p.read_bytes())
 rows.append(dict(member=n.as_posix(),target=str(target),bytes=r['bytes'],sha256=r['sha256'],local=str(p)))
rows.sort(key=lambda x:x['member']);assert len({r['member'] for r in rows})==len({r['target'] for r in rows})==22
lookup={r['target']:r for r in rows};reuse={r['path']:r for r in idx['reused_assets']}
assert len(reuse)==len(idx['reused_assets'])==1263 and list(reuse.values())==q['reused_assets']
assert lookup[q['control_paths'][0]]['sha256']==QH and all(p not in lookup for p in q['control_paths'][1:]+[q['output']])
def check(r):
 a=lookup.get(r['path'],reuse.get(r['path']));assert a is not None and (a['bytes'],a['sha256'])==(r['bytes'],r['sha256']),r['path']
for r in list(q['bindings'].values())+[q['checkpoint'],q['chamfer'],q['raw_reference_index']]:check(r)
for r in q['parent']['dependencies']+q['parent']['provider']+list(q['parent']['implementation'].values())+[q['parent'][k] for k in ('parent_scope','static_config','p2_support','initialization')]:check(r)
manifest=json.loads(Path(lookup[q['bindings']['manifest']['path']]['local']).read_bytes())
refs=json.loads(Path(lookup[q['bindings']['reference_index']['path']]['local']).read_bytes())
for f in ('C','D'):
 m=manifest['folds'][f];i=refs['folds'][f]
 assert i['formal_freeze_pass'] is True and set(i['cases'])==set(m['cases']) and len(i['cases'])==315
 for r in m['cases'].values():check(r['input'])
 for r in i['cases'].values():check(r['file'])
 check(m['N_FC'])
T.mkdir(exist_ok=False);name='NCP_R_C_FC780_o1g2ql_transport_v1.tar.gz';archive=T/name
with archive.open('xb') as raw:
 with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=6) as gz:
  with tarfile.open(fileobj=gz,mode='w|',format=tarfile.USTAR_FORMAT) as tf:
   for r in rows:
    p=exact(r,'local');s=p.stat();info=tarfile.TarInfo(r['member']);info.size=r['bytes'];info.mode=0o644;info.uid=info.gid=0;info.uname=info.gname='';info.mtime=0
    with p.open('rb') as src:tf.addfile(info,src)
    assert (s.st_size,s.st_mtime_ns)==(p.stat().st_size,p.stat().st_mtime_ns)
expected={r['member']:r for r in rows};members=[];seen=set()
with tarfile.open(archive,'r|gz') as tf:
 for m in tf:
  assert m.isfile() and m.name in expected and m.name not in seen and not m.pax_headers
  seen.add(m.name);r=expected[m.name];assert m.size==r['bytes'];h=hashlib.sha256();size=0
  with tf.extractfile(m) as fp:
   for b in iter(lambda:fp.read(8388608),b''):h.update(b);size+=len(b)
  assert size==r['bytes'] and h.hexdigest()==r['sha256']
  members.append(dict(member=m.name,bytes=size,sha256=h.hexdigest()))
assert seen==set(expected) and len(seen)==22
ar=rec(archive);cs=T/(name+'.sha256');sz=T/(name+'.size');mf=T/(name+'.members.json');unpacked=sum(r['bytes'] for r in rows)
with cs.open('x',encoding='ascii',newline='\n') as f:f.write(ar['sha256']+'  '+name+'\n')
with sz.open('x',encoding='ascii',newline='\n') as f:f.write(str(ar['bytes'])+'\n')
save(mf,dict(schema='NCP-R-C-FC780-exact22-members-v1',request_sha256=QH,archive_name=name,archive_bytes=ar['bytes'],archive_sha256=ar['sha256'],regular_members=22,directory_members=0,link_members=0,unpacked_bytes=unpacked,members=members))
remote='/home/jovyan/'+name
mapping=dict(schema='NCP-R-C-FC780-exact22-exclusive-install-v1',status='LOCAL_TRANSPORT_FROZEN_UPLOAD_INSTALL_TRAINING_SEPARATE',request_sha256=QH,identity=q['identity'],resources=q['resources'],upload=dict(path=remote,bytes=ar['bytes'],sha256=ar['sha256']),upload_checksum_path=remote+'.sha256',upload_size_path=remote+'.size',upload_members=dict(path=remote+'.members.json',bytes=mf.stat().st_size,sha256=digest(mf)),new_install_root=str(root),directories_to_create=[str(root)],files=[{k:r[k] for k in ('member','target','bytes','sha256')} for r in rows],reused_assets=idx['reused_assets'],reused_asset_count=1263,paths_must_remain_absent=q['control_paths'][1:]+[q['output']],minimum_free_before_install_bytes=20132659200+unpacked,
 pre_write_conditions=['Revalidate current hostname,uid,Python identity,GPU UUID/name/driver/memory; original idle/free GPU limits unchanged.','Revalidate uploaded archive,three sidecars,exact22 regular members; reject extra/duplicate/traversal/link members.','Rehash1263 reused assets; preserve bothfold315 inputs/references and full mothers; no linked application paths or ancestors.','New root andall22 targets absent; existing parent real/writable; authorization,runtime and training output absent.','Available disk >=18.75GiB staged envelope plus unpacked payload; preserve original4GiB operation floor,per-arm2GiB cap,RAM and deadline guards.'],
 install_policy=dict(files=22,new_directories=1,file_mode='0644',separate_authorization_required=True,overwrite=False,automatic_retry=False,automatic_rollback=False,stop_on_any_error=True,leave_partial_state_for_readonly_audit=True,model_imports=False,run_tests=False,run_CUDA=False,run_training=False,create_authorization=False,create_runtime=False,modify_environment=False),execution_separate_authorization_required=True,post_installation='Separate formal readonly22-file/one-directory installation freeze audit required; immediate readback is not a substitute.',training_counts_if_later_authorized=q['counts'],group_policy=dict(GPU_reserved_seconds=21600,total_remaining_seconds=72000,deadline_Beijing='2026-12-02 23:59',required_staged_start_free_bytes=20132659200,foldD_requires_C_verified_local_archive_and_separately_authorized_cleanup=True),evidence=dict(request=rec(qp),P3=rec(F/'P3_R_C_final_training_preparation_receipt_v1.json'),source_index=rec(F/'future_payload_sources_v1.json')))
mp=T/'NCP_R_C_FC780_o1g2ql_install_mapping_v1.json';save(mp,mapping)
assert int(sz.read_text())==ar['bytes'] and cs.read_text().strip()==ar['sha256']+'  '+name and digest(qp)==QH
save(T/'transport_freeze_receipt_v1.json',dict(status='PASS_LOCAL_EXACT22_TRANSPORT_AND_MAPPING',request=rec(qp),archive=ar,checksum=rec(cs),sizefile=rec(sz),members=rec(mf),mapping=rec(mp),payload_files=22,new_directories=1,reused_asset_count=1263,unpacked_bytes=unpacked,all_sources_rechecked=True,all_members_independently_rehashed=True,full630_binding_closure_verified=True,request_unchanged=True,server_operations=0,uploaded=False,installed=False,training_steps=0))
print(json.dumps(dict(status='PASS',archive=ar,mapping=rec(mp),files=22,new_directories=1,reused_assets=1263,request_sha256=QH,unpacked_bytes=unpacked),ensure_ascii=False))
