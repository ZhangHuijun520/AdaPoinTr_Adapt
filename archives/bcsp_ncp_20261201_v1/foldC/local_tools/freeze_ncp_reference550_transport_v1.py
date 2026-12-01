"""Local exact554-member transport and exclusive two-directory installation mapping."""
from pathlib import Path,PurePosixPath
import ast,gzip,hashlib,json,tarfile
R=Path(__file__).resolve().parent.parent;O=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/reference550_materialization_preparation_v1';F=O/'pending_request_v1';T=O/'transport_o1g2ql_v1'
QH='17f6beaed2690a29067bdf28071ad905f77122297ac87f3e373a7ff2f2f825af'
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):h.update(b)
 return h.hexdigest()
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=digest(p))
def exact(r,k='path'):
 p=Path(r[k]);assert p.is_absolute() and p.is_file() and not any(x.is_symlink() for x in (p,*p.parents))
 assert p.stat().st_size==r['bytes'] and digest(p)==r['sha256'];return p
def save(p,v):
 with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
idx=json.loads((F/'future_payload_sources_v1.json').read_bytes());p3=json.loads((F/'P3_reference550_final_request_freeze_receipt_v1.json').read_bytes())
qp=exact(p3['request']);assert digest(qp)==QH;q=json.loads(qp.read_bytes());assert not q['execution_authorized']
for r in p3['source_files']+[p3['CPU'],p3['fresh_readiness']]:exact(r)
assert json.loads(Path(p3['CPU']['path']).read_bytes())['status']=='PASS' and p3['CPU_tests']==7
assert len(idx['files'])==idx['files_count']==554 and len(idx['reused_assets'])==idx['reused_asset_count']==115
root=PurePosixPath(idx['directories'][0]);assert idx['directories']==[str(root),str(root/'inputs550')]
rows=[]
for r in idx['files']:
 p=exact(r,'local');n=PurePosixPath(r['remote']).relative_to(root)
 assert not n.is_absolute() and '..' not in n.parts and (len(n.parts)==1 or (len(n.parts)==2 and n.parts[0]=='inputs550'))
 if p.suffix=='.py':ast.parse(p.read_bytes())
 rows.append(dict(member=n.as_posix(),target=r['remote'],bytes=r['bytes'],sha256=r['sha256'],local=str(p)))
rows.sort(key=lambda r:r['member']);assert len({r['member'] for r in rows})==len({r['target'] for r in rows})==554
assert sum(r['member'].startswith('inputs550/') for r in rows)==550
lookup={r['target']:r for r in rows};reuse={r['path']:r for r in idx['reused_assets']}
assert lookup[q['request_path']]['sha256']==QH and q['authorization_path'] not in lookup
for r in list(q['sources'].values())+q['dependencies']+[q['manifest']]:
 p=lookup.get(r['path'],reuse.get(r['path']));assert p and (p['bytes'],p['sha256'])==(r['bytes'],r['sha256'])
m=json.loads(Path(lookup[q['manifest']['path']]['local']).read_bytes())
for f in m['folds'].values():
 assert len(f['cases'])==315 and len(f['reused_references'])==40
 for c,r in f['cases'].items():
  p=(reuse if c in f['reused_references'] else lookup)[r['input']['path']];assert (p['bytes'],p['sha256'])==(r['input']['bytes'],r['input']['sha256'])
 for r in [f['N_FC']]+[v['file'] for v in f['reused_references'].values()]:assert reuse[r['path']]['sha256']==r['sha256']
T.mkdir(exist_ok=False);name='NCP_reference550_o1g2ql_transport_v1.tar.gz';archive=T/name
with archive.open('xb') as raw:
 with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=6) as gz:
  with tarfile.open(fileobj=gz,mode='w|',format=tarfile.USTAR_FORMAT) as tf:
   for r in rows:
    p=exact(r,'local');s=p.stat();info=tarfile.TarInfo(r['member']);info.size=r['bytes'];info.mode=0o644;info.uid=info.gid=0;info.uname=info.gname='';info.mtime=0
    with p.open('rb') as src:tf.addfile(info,src)
    assert (s.st_size,s.st_mtime_ns)==(p.stat().st_size,p.stat().st_mtime_ns)
expected={r['member']:r for r in rows};verified=[];seen=set()
with tarfile.open(archive,'r|gz') as tf:
 for m in tf:
  assert m.isfile() and m.name in expected and m.name not in seen;seen.add(m.name);r=expected[m.name];assert m.size==r['bytes']
  h=hashlib.sha256();n=0
  with tf.extractfile(m) as fp:
   for b in iter(lambda:fp.read(8388608),b''):h.update(b);n+=len(b)
  assert n==r['bytes'] and h.hexdigest()==r['sha256'];verified.append(dict(member=m.name,bytes=n,sha256=h.hexdigest()))
assert len(seen)==554 and seen==set(expected)
ar=rec(archive);cs=T/(name+'.sha256');sz=T/(name+'.size');members=T/(name+'.members.json');unpacked=sum(r['bytes'] for r in rows)
with cs.open('x',encoding='ascii',newline='\n') as f:f.write(ar['sha256']+'  '+name+'\n')
with sz.open('x',encoding='ascii',newline='\n') as f:f.write(str(ar['bytes'])+'\n')
save(members,dict(schema='NCP-reference550-exact554-members-v1',request_sha256=QH,archive_name=name,archive_bytes=ar['bytes'],archive_sha256=ar['sha256'],regular_members=554,directory_members=0,link_members=0,new_input_members=550,unpacked_bytes=unpacked,members=verified))
remote='/home/jovyan/'+name
mapping=dict(schema='NCP-reference550-exact554-exclusive-install-v1',status='LOCAL_TRANSPORT_FROZEN_UPLOAD_INSTALL_EXECUTION_SEPARATE',request_sha256=QH,identity=q['identity'],resources=q['resources'],
 upload=dict(path=remote,bytes=ar['bytes'],sha256=ar['sha256']),upload_checksum_path=remote+'.sha256',upload_size_path=remote+'.size',upload_members=dict(path=remote+'.members.json',bytes=members.stat().st_size,sha256=digest(members)),
 new_install_root=str(root),directories_to_create=idx['directories'],files=[{k:r[k] for k in ('member','target','bytes','sha256')} for r in rows],reused_assets=idx['reused_assets'],reused_asset_count=115,
 paths_must_remain_absent=[q['authorization_path'],q['output']],minimum_free_before_install_bytes=q['staged_storage']['required_staged_start_free_bytes']+unpacked,
 pre_write_conditions=['exact hostname,uid,Python and GPU UUID/name/driver/memory identity; preserve original idle/freeGPU guards','uploaded archive and all3 sidecars exact size/hash;exact554 regular-member inventory with550 input members; no links,extra paths,duplicates or traversal','fresh hash verification of all115 reused assets; no symlink application paths/ancestors','root,inputs550 and all554 targets absent, parent real/writable; authorization/output absent','disk must preserve complete18.75GiB staged peak plus unpacked bytes before installation; host RAM and original resource/deadline guards unchanged'],
 install_policy=dict(files=554,new_directories=2,file_mode='0644',separate_authorization_required=True,overwrite=False,automatic_retry=False,automatic_rollback=False,stop_on_any_error=True,leave_partial_state_for_readonly_audit=True,numerical_imports=False,run_tests=False,run_reference_materialization=False,run_CUDA=False,run_training=False,create_authorization=False,modify_environment=False),
 execution_separate_authorization_required=True,post_installation='Separate formal readonly554-file/two-directory freeze audit required; immediate readback is not a substitute.',counts_if_later_authorized=q['counts'],scientific_calls_if_later_authorized=q['scientific_calls'],staged_storage=q['staged_storage'],
 evidence=dict(request=rec(qp),P3=rec(F/'P3_reference550_final_request_freeze_receipt_v1.json'),source_index=rec(F/'future_payload_sources_v1.json')))
mp=T/'NCP_reference550_o1g2ql_install_mapping_v1.json';save(mp,mapping)
assert int(sz.read_text())==ar['bytes'] and cs.read_text().strip()==ar['sha256']+'  '+name and json.loads(members.read_bytes())['members']==verified and digest(qp)==QH
save(T/'transport_freeze_receipt_v1.json',dict(status='PASS_LOCAL_EXACT554_TRANSPORT_AND_MAPPING',request=rec(qp),archive=ar,checksum=rec(cs),sizefile=rec(sz),members=rec(members),mapping=rec(mp),payload_files=554,new_inputs=550,new_directories=2,reused_asset_count=115,unpacked_bytes=unpacked,all_sources_rechecked=True,all_members_independently_rehashed=True,full_manifest_closure_verified=True,request_unchanged=True,server_operations=0,uploaded=False,installed=False,real_reference_materializations=0,training_steps=0))
print(json.dumps(dict(status='PASS',archive=ar,mapping=rec(mp),payload_files=554,new_directories=2,request_sha256=QH),ensure_ascii=False))
