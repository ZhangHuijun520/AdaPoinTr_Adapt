"""Local-only five-file SBC S_D FC780 archive and exact no-overwrite mapping."""
from pathlib import Path,PurePosixPath
import ast,gzip,hashlib,io,json,tarfile
HERE=Path(__file__).resolve().parent
OUT=HERE/'transport_mt93wz_v1'
REQUEST_SHA='dad6ae3344756914c4f7ceaa70b3fbec1ed4f63e3454dd75285cbe2532359aad'
def digest(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=digest(b))
def save(p,v):
    with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
    for r in load(HERE/'S_D_request_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
    sources=load(HERE/'S_D_final_payload_sources_v1.json');request=Path(sources['request']['path'])
    assert rec(request)==sources['request'] and sources['request']['sha256']==REQUEST_SHA
    q=load(request);assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized'] and not q.get('training_authorized',False)
    root=PurePosixPath(q['install_root']);assert root.is_absolute() and '..' not in root.parts
    ready=load(HERE/'server_readonly_mt93wz_v1/readiness_receipt_v1.json')
    assert ready['status']=='READONLY_S_D_FC780_READINESS_PASS' and ready['reused_assets_hashed']==1060 and ready['identity']==q['identity']
    review=load(HERE/'P3_S_D_preparation_review_v1.json');assert review['status']=='S_D_MINIMAL_ENTRY_CPU_PAIRING_AND_READINESS_REVIEW_PASS' and all(review['checks'].values())
    raw={};files=[];local={}
    pairs=[(r,q['bindings'][k]['path']) for k,r in sources['sources'].items()]+[(sources['request'],q['control_paths'][0])]
    assert len(pairs)==5
    for source,target in pairs:
        p=Path(source['path']);assert rec(p)==source
        t=PurePosixPath(target);member=t.relative_to(root).as_posix()
        assert len(PurePosixPath(member).parts)==1 and member not in raw and '..' not in PurePosixPath(member).parts
        b=p.read_bytes()
        if p.suffix=='.py':ast.parse(b,filename=str(p))
        raw[member]=b;local[member]=source;files.append(dict(member=member,target=str(t),bytes=len(b),sha256=digest(b)))
    assert digest(raw[request.name])==REQUEST_SHA
    expected={PurePosixPath(q['bindings'][k]['path']).name for k in ('worker','R_credential','H_credential','B_credential')}|{request.name}
    assert set(raw)==expected and len({r['target'] for r in files})==5
    reused={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in q['reused_assets']}
    assert len(reused)==1060 and not set(reused)&{r['target'] for r in files}
    OUT.mkdir(exist_ok=False);name='SBC_S_D_FC780_mt93wz_transport_v1.tar.gz';archivepath=OUT/name
    with archivepath.open('xb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as gz:
        with tarfile.open(fileobj=gz,mode='w',format=tarfile.USTAR_FORMAT) as tar:
            for member in sorted(raw):
                info=tarfile.TarInfo(member);info.size=len(raw[member]);info.mode=0o644;info.uid=info.gid=info.mtime=0
                tar.addfile(info,io.BytesIO(raw[member]))
    with tarfile.open(archivepath,'r:gz') as tar:
        members=tar.getmembers();assert len(members)==5 and {m.name for m in members}==expected
        for m in members:assert m.isfile() and not m.issym() and not m.islnk() and tar.extractfile(m).read()==raw[m.name]
    archive=rec(archivepath)
    with (OUT/(name+'.sha256')).open('x',encoding='ascii',newline='\n') as f:f.write(archive['sha256']+'  '+name+'\n')
    with (OUT/(name+'.size')).open('x',encoding='ascii',newline='\n') as f:f.write(str(archive['bytes'])+'\n')
    mapping=dict(schema='bcsp-sbc-S-D-FC780-no-overwrite-install-map-v1',status='AWAITING_READONLY_UPLOAD_VERIFICATION_AND_SEPARATE_INSTALL_AUTHORIZATION',
        request_sha256=REQUEST_SHA,identity=q['identity'],resources=q['resources'],upload=dict(archive,path='/home/jovyan/'+name),
        upload_checksum_path='/home/jovyan/'+name+'.sha256',upload_size_path='/home/jovyan/'+name+'.size',
        new_install_root=str(root),directories_to_create=[str(root)],files=files,reused_assets=reused,reused_asset_count=1060,
        parents_to_revalidate=[str(root.parent),str(PurePosixPath(q['output']).parent)],
        runtime_controls_must_be_absent=q['control_paths'][1:],output_must_be_absent=q['output'],
        install_policy=dict(exclusive_create=True,overwrite=False,symlinks=False,hardlinks=False,recursive_extract=False,
            run_imports_or_tests=False,run_CUDA=False,run_training=False,automatic_retry=False,cleanup_after_failure=False,
            remote_helper_files_outside_mapping=False,archive_member_count=5,archive_single_member_max_bytes=max(map(len,raw.values())),
            archive_total_payload_bytes=sum(map(len,raw.values())),
            prewrite_requirements=['Recheck exact hostname, uid, GPU UUID/driver and per-arm resource thresholds; check whole-matrix storage and deadline feasibility from frozen group budget.',
                'Verify uploaded archive, checksum and size files; reject linked or nonregular upload files.',
                'Freshly hash all1060 frozen reused assets, including donor, actual sources, dependencies, caches, inputs and labels.',
                'Verify real writable parent directories; new install root, all5 targets, runtime controls and output must be absent.',
                'Validate exact5 regular archive members, names, sizes and SHA256 before any write.',
                'Create only the mapped directory and5 files using exclusive operations; anomaly stops without retry or cleanup.',
                'Do not import modules, run CPU/GPU tests, execute launcher, collect data or train during installation.']),
        execution=dict(authorized=False,separate_full_request_SHA256_authorization_required=True,counts=q['counts'],training_authorized=False,execution_kind='S_D_FC780_training'),
        scope='S_D entry, byte-identical R_D/H_D/B_D pairing freeze credentials and pending S_D request only; shared FC core/adapter/contracts remain reused; no raw point/label/cache or checkpoint repackaging.',
        whole_matrix_budget=q['shared_matrix']['group_budget'],historical_readiness=q['evidence']['current_readiness'],server_checks_performed_in_this_packaging_step=False)
    mapfile=OUT/'SBC_S_D_FC780_mt93wz_install_mapping_v1.json';save(mapfile,mapping)
    save(OUT/'transport_freeze_receipt_v1.json',dict(status='LOCAL_MINIMAL5_TRANSPORT_AND_INSTALL_MAPPING_FROZEN',
        request=rec(request),archive=archive,mapping=rec(mapfile),archive_members_byte_verified=5,new_directories=1,reused_assets=1060,
        total_payload_bytes=sum(map(len,raw.values())),member_local_sources=local,request_and_source_bytes_unchanged=True,
        checkpoint_caches_inputs_labels_repackaged=False,upload_performed=False,server_operations=0,GPU_calls=0))
    save(OUT/'local_artifact_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
    print(json.dumps(dict(status='TRANSPORT5_FROZEN',archive_bytes=archive['bytes'],archive_sha256=archive['sha256'],payload_files=5,new_directories=1,reused_assets=1060,request_sha256=REQUEST_SHA,server_operations=0)))
if __name__=='__main__':main()
