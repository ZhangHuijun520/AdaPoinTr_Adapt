"""Local four-file Native525 archive and exact no-overwrite install mapping."""
from pathlib import Path,PurePosixPath
import ast,gzip,hashlib,io,json,tarfile
HERE=Path(__file__).resolve().parent;OUT=HERE/'transport_vtsubp_v1'
REQUEST_SHA='a5ab68cf24717d981ccd411273f31ee47ada448632cbf4c9774398088d8a67c4'
def digest(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=digest(b))
def save(p,v):
 with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
 for r in load(HERE/'C1_Native525_request_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 sources=load(HERE/'C1_Native525_final_payload_sources_v1.json');request=Path(sources['request']['path']);assert rec(request)==sources['request'] and sources['request']['sha256']==REQUEST_SHA
 q=load(request);assert q['schema']=='bcsp-sbc-C-native525-v1' and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized']
 assert q['arms']==['N','R','H','B','S'] and q['counts']['forward']==525 and all(v==0 for k,v in q['counts'].items() if k!='forward')
 root=PurePosixPath(q['install_root']);assert root.is_absolute() and '..' not in root.parts
 ready=load(HERE/'server_readonly_vtsubp_v2/readiness_receipt_v1.json');assert ready['status']=='NATIVE525_168_FROZEN_FILES_AND_FINAL_TARGETS_READONLY_PASS' and ready['identity']==q['identity'] and ready['reused_files_hashed']==168
 review=load(HERE/'C1_Native525_P3_review_v1.json');assert review['status']=='C1_NATIVE525_ENTRY_CPU_FROZEN_MATRIX_AND_READINESS_REVIEW_PASS' and all(review['checks'].values())
 assert set(sources['sources'])=={'worker','scope','matrix'}
 raw={};files=[];local={}
 pairs=[(r,q['bindings'][k]['path']) for k,r in sources['sources'].items()]+[(sources['request'],q['control_paths'][0])];assert len(pairs)==4
 for source,target in pairs:
  p=Path(source['path']);assert rec(p)==source;t=PurePosixPath(target);member=t.relative_to(root).as_posix()
  assert len(PurePosixPath(member).parts)==1 and member not in raw and '..' not in PurePosixPath(member).parts
  b=p.read_bytes()
  if p.suffix=='.py':ast.parse(b,filename=str(p))
  raw[member]=b;local[member]=source;files.append(dict(member=member,target=str(t),bytes=len(b),sha256=digest(b)))
 expected={PurePosixPath(q['bindings'][k]['path']).name for k in ('worker','scope','matrix')}|{request.name}
 assert set(raw)==expected and len({r['target'] for r in files})==4 and digest(raw[request.name])==REQUEST_SHA
 reused={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in q['reused_assets']};assert len(reused)==168 and not set(reused)&{r['target'] for r in files}
 scope=json.loads(raw[PurePosixPath(q['bindings']['scope']['path']).name]);matrix=json.loads(raw[PurePosixPath(q['bindings']['matrix']['path']).name])
 assert len(scope['inputs'])==105 and len(scope['schedule'])==525 and matrix['status']=='FORMAL_R_H_B_S_FOLD_C_FC780_TRAINING_MATRIX_FREEZE_PASS'
 assert set(matrix['arms'])=={'R','H','B','S'} and matrix['counts']['optimizer_step']==3120
 for arm in ('R','H','B','S'):assert matrix['arms'][arm]['checkpoint']==scope['checkpoints'][arm]
 OUT.mkdir(exist_ok=False);name='SBC_NRHBS_C_native525_vtsubp_transport_v1.tar.gz';archivepath=OUT/name
 with archivepath.open('xb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as gz:
  with tarfile.open(fileobj=gz,mode='w',format=tarfile.USTAR_FORMAT) as tar:
   for member in sorted(raw):
    info=tarfile.TarInfo(member);info.size=len(raw[member]);info.mode=0o644;info.uid=info.gid=info.mtime=0;tar.addfile(info,io.BytesIO(raw[member]))
 with tarfile.open(archivepath,'r:gz') as tar:
  members=tar.getmembers();assert len(members)==4 and {m.name for m in members}==expected
  for m in members:assert m.isfile() and not m.issym() and not m.islnk() and tar.extractfile(m).read()==raw[m.name]
 archive=rec(archivepath)
 with (OUT/(name+'.sha256')).open('x',encoding='ascii',newline='\n') as f:f.write(archive['sha256']+'  '+name+'\n')
 with (OUT/(name+'.size')).open('x',encoding='ascii',newline='\n') as f:f.write(str(archive['bytes'])+'\n')
 mapping=dict(schema='bcsp-sbc-native525-no-overwrite-install-map-v1',status='AWAITING_READONLY_UPLOAD_VERIFICATION_AND_SEPARATE_INSTALL_AUTHORIZATION',
  request_sha256=REQUEST_SHA,identity=q['identity'],resources=q['resources'],upload=dict(archive,path='/home/jovyan/'+name),upload_checksum_path='/home/jovyan/'+name+'.sha256',upload_size_path='/home/jovyan/'+name+'.size',
  new_install_root=str(root),directories_to_create=[str(root)],files=files,reused_assets=reused,reused_asset_count=168,
  parents_to_revalidate=[str(root.parent),str(PurePosixPath(q['output']).parent)],runtime_controls_must_be_absent=q['control_paths'][1:],output_must_be_absent=q['output'],
  install_policy=dict(exclusive_create=True,overwrite=False,symlinks=False,hardlinks=False,recursive_extract=False,run_imports_or_tests=False,run_CUDA=False,run_training=False,run_prediction=False,
   automatic_retry=False,cleanup_after_failure=False,remote_helper_files_outside_mapping=False,archive_member_count=4,archive_single_member_max_bytes=max(map(len,raw.values())),archive_total_payload_bytes=sum(map(len,raw.values())),
   prewrite_requirements=['Recheck exact hostname,uid,GPU UUID/driver and resource thresholds;retain frozen whole-matrix storage/deadline guards.',
    'Verify uploaded archive and two checksum/size files;reject linked/nonregular uploads.',
    'Freshly hash all168 reused model/source/dependency/checkpoint/input assets;do not add training cache or labels.',
    'Verify real writable parents;new install root,all4targets,runtime controls and prediction output must be absent.',
    'Validate exact4regular archive members,names,sizes,SHA256 and frozen request before any write.',
    'Create only1mapped directory and4files with exclusive operations;anomaly stops without retry or cleanup.',
    'Do not import model modules,run tests,execute launcher,collect features,predict,score or train during installation.']),
  execution=dict(authorized=False,separate_full_request_SHA256_authorization_required=True,counts=q['counts'],training_authorized=False,prediction_authorized=False,execution_kind='N_R_H_B_S_FOLD_C_NATIVE525'),
  scope='Dedicated Native525 entry,frozen105case prediction scope,consolidated R/H/B/S training-matrix freeze credential,and pending prediction request;no checkpoint,point cloud,GT,labels or cache repackaging.',
  whole_matrix_budget=q['group_budget'],historical_readiness=q['evidence']['current_readiness'],server_checks_performed_in_this_packaging_step=False)
 mapfile=OUT/'SBC_NRHBS_C_native525_vtsubp_install_mapping_v1.json';save(mapfile,mapping)
 save(OUT/'transport_freeze_receipt_v1.json',dict(status='LOCAL_MINIMAL4_NATIVE525_TRANSPORT_AND_INSTALL_MAPPING_FROZEN',request=rec(request),archive=archive,mapping=rec(mapfile),
  archive_members_byte_verified=4,new_directories=1,reused_assets=168,total_payload_bytes=sum(map(len,raw.values())),member_local_sources=local,request_and_source_bytes_unchanged=True,
  checkpoints_points_labels_caches_repackaged=False,upload_performed=False,server_operations=0,GPU_calls=0,prediction_started=False))
 save(OUT/'local_artifact_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
 print(json.dumps(dict(status='NATIVE525_TRANSPORT4_FROZEN',archive_bytes=archive['bytes'],archive_sha256=archive['sha256'],payload_files=4,new_directories=1,reused_assets=168,request_sha256=REQUEST_SHA,server_operations=0)))
if __name__=='__main__':main()
