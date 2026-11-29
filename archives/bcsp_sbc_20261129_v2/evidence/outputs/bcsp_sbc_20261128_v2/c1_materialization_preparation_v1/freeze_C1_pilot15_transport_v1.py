"""Local immutable19-member transport and exact no-overwrite mapping. No remote calls."""
from pathlib import Path,PurePosixPath
import datetime,hashlib,json,tarfile
D=Path(__file__).resolve().parent;T=D/'transport_vtsubp_v1'
H='08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375'
def load(p):return json.loads(Path(p).read_bytes())
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def exact(r):assert rec(r['path'])==r;return Path(r['path'])
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
qp=D/'SBC_C1_pilot15_execution_request_vtsubp_v1.json';q=load(qp);assert rec(qp)['sha256']==H
fr=load(D/'C1_pilot15_final_request_freeze_receipt_v1.json');assert fr['status']=='C1_PILOT15_FINAL_PENDING_EXECUTION_REQUEST_FROZEN' and fr['request']==rec(qp)
for r in load(D/'C1_pilot15_final_request_evidence_sha256_index_v1.json').values():exact(r)
sources=load(D/'C1_pilot15_payload_sources_v1.json');scope=load(exact(sources['sources']['scope']))
assert len(q['cases'])==len(sources['labels'])==15 and q['counts']==dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0)
assert q['cases']==scope['cases'] and len(q['reused_assets'])==75
root=PurePosixPath(q['install_root']);payload=[]
for k in ('worker','prefix','scope'):
 local=exact(sources['sources'][k]);remote=q['bindings'][k]
 assert (local.stat().st_size,rec(local)['sha256'])==(remote['bytes'],remote['sha256'])
 target=PurePosixPath(remote['path']);assert target.parent==root
 payload.append(dict(local=rec(local),member=target.name,target=str(target)))
for label,row in zip(sources['labels'],q['cases']):
 local=exact(label);target=PurePosixPath(row['labels']['path']);assert target.parent==root/'labels' and target.name==local.name
 assert (label['bytes'],label['sha256'])==(row['labels']['bytes'],row['labels']['sha256'])
 payload.append(dict(local=label,member='labels/'+target.name,target=str(target)))
assert PurePosixPath(q['control_paths'][0])==root/qp.name
payload.append(dict(local=rec(qp),member=qp.name,target=q['control_paths'][0]))
assert len(payload)==len({r['member'] for r in payload})==len({r['target'] for r in payload})==19
T.mkdir(exist_ok=False);archive=T/'SBC_C1_pilot15_vtsubp_transport_v1.tar.gz'
with archive.open('xb') as f,tarfile.open(fileobj=f,mode='w:gz') as tar:
 for row in payload:tar.add(row['local']['path'],arcname=row['member'],recursive=False)
with tarfile.open(archive,'r:gz') as tar:
 members=tar.getmembers();assert [m.name for m in members]==[r['member'] for r in payload]
 for member,row in zip(members,payload):
  p=PurePosixPath(member.name);assert member.isfile() and not member.issym() and not member.islnk() and not p.is_absolute() and '..' not in p.parts
  b=tar.extractfile(member).read();assert len(b)==row['local']['bytes'] and hashlib.sha256(b).hexdigest()==row['local']['sha256'] and b==Path(row['local']['path']).read_bytes()
ar=rec(archive)
with Path(str(archive)+'.sha256').open('x',encoding='ascii') as f:f.write(ar['sha256']+'  '+archive.name+'\n')
with Path(str(archive)+'.size').open('x',encoding='ascii') as f:f.write(str(ar['bytes'])+'\n')
mapping=dict(schema='bcsp-sbc-C1-pilot15-no-overwrite-install-v1',status='FROZEN_LOCAL_MAPPING_UPLOAD_INSTALL_EXECUTION_SEPARATELY_AUTHORIZED',request_sha256=H,identity=q['identity'],resources=q['resources'],upload=dict(path='/home/jovyan/'+archive.name,bytes=ar['bytes'],sha256=ar['sha256']),upload_checksum_path='/home/jovyan/'+archive.name+'.sha256',upload_size_path='/home/jovyan/'+archive.name+'.size',new_install_root=str(root),directories_to_create=[str(root),str(root/'labels')],files=[dict(member=r['member'],target=r['target'],bytes=r['local']['bytes'],sha256=r['local']['sha256']) for r in payload],reused_assets=q['reused_assets'],reused_asset_count=75,parents_to_revalidate=[str(root.parent),str(PurePosixPath(q['output']).parent)],runtime_controls_must_be_absent=q['control_paths'][1:],output_must_be_absent=q['output'],payload_caps=dict(members=19,total_uncompressed_bytes=sum(r['local']['bytes'] for r in payload),max_member_bytes=max(r['local']['bytes'] for r in payload)),install_policy=dict(no_overwrite=True,no_symlinks=True,exclusive_create=True,file_mode='0644',directory_mode='0755',new_root_only=True,no_environment_install=True,no_model_import=True,no_tests_or_collection=True,fail_stop_no_retry=True,prewrite_revalidate_all_assets_resources_parents_targets=True),future_execution_counts=q['counts'],installation_authorized=False,execution_authorized=False,remaining300_authorized=False,training_authorized=False,readiness_evidence=fr['readiness'],device_provenance='CurrentC1pilot target isvtsubp/4090D/550.107.02; historicalCdonor training device differs; no original device-continuity condition retroactively markedPASS')
mp=T/'SBC_C1_pilot15_vtsubp_install_mapping_v1.json';save(mp,mapping)
save(T/'local_payload_sources_v1.json',dict(files=payload,server_writes=0))
receipt=dict(status='C1_PILOT15_MINIMAL_TRANSPORT_AND_EXACT_NO_OVERWRITE_MAPPING_FROZEN',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),request=rec(qp),request_sha256=H,archive=ar,mapping=rec(mp),members_verified=19,new_files=19,new_directories=2,reused_assets=75,total_uncompressed_bytes=mapping['payload_caps']['total_uncompressed_bytes'],counts=q['counts'],current_readiness=fr['readiness'],upload_performed=False,installation_authorized=False,execution_authorized=False,server_writes=0,model_calls=0)
save(T/'transport_freeze_receipt_v1.json',receipt)
save(T/'local_artifact_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(T.iterdir()) if p.is_file()],self_included=False))
for r in load(T/'local_artifact_sha256_index_v1.json')['files']:exact(r)
print(json.dumps(receipt,ensure_ascii=True))
if False:pass
