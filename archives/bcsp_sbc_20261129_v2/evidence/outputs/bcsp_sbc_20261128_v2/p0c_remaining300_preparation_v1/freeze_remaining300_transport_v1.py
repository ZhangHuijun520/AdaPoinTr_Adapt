"""Local-only minimal303 archive, byte verification and exact no-overwrite mapping."""
from pathlib import Path,PurePosixPath
import ast,gzip,hashlib,io,json,tarfile
HERE=Path(__file__).resolve().parent
OUT=HERE/'transport_mt93wz_v1'
REQUEST_SHA='ca4191b6b92910377b489bcc86f117fa7c5d8a972e8af1ce7c0e9ef46fac0ff7'
def h(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=h(b))
def save(p,v):
    with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
    for r in load(HERE/'request_preparation_evidence_sha256_index_v1.json')['files']:
        assert rec(Path(r['path']))==r
    request=HERE/'SBC_P0c_remaining300_execution_request_mt93wz_v1.json'
    assert rec(request)['sha256']==REQUEST_SHA;q=load(request)
    sources=load(HERE/'minimal_payload_sources_v1.json')
    assert sources['request_sha256']==REQUEST_SHA and len(sources['files'])==303
    review=load(HERE/'local_implementation_and_request_review_v1.json')
    assert review['CPU_checks']=='6/6' and review['readonly_server_asset_matches']==373
    root=PurePosixPath(q['install_root']);assert root.is_absolute() and '..' not in root.parts
    records=[];raws={};local={}
    for r in sources['files']:
        p=Path(r['local']['path']);assert rec(p)==r['local']
        target=PurePosixPath(r['target']);assert target.is_absolute() and '..' not in target.parts
        member=target.relative_to(root).as_posix()
        assert member not in raws and not PurePosixPath(member).is_absolute()
        b=p.read_bytes()
        if p.suffix=='.py':ast.parse(b,filename=str(p))
        raws[member]=b;local[member]=r['local']
        records.append(dict(member=member,target=str(target),bytes=len(b),sha256=h(b)))
    expected={PurePosixPath(q['bindings'][k]['path']).relative_to(root).as_posix() for k in ('worker','capture')}
    expected|={PurePosixPath(c['labels']['path']).relative_to(root).as_posix() for c in q['cases']}
    expected.add(PurePosixPath(q['control_paths'][0]).relative_to(root).as_posix())
    assert set(raws)==expected and len(records)==len({r['target'] for r in records})==303
    assert sum(m.startswith('labels/') for m in raws)==300
    assert h(raws[request.name])==REQUEST_SHA
    reused_path=HERE/'server_readonly_mt93wz_v1/reused_assets_to_bind_v1.json'
    assert rec(reused_path)==sources['reused_assets_manifest']
    reused=load(reused_path);assert len(reused)==373
    assert not set(reused)&{r['target'] for r in records}
    for r in [q['checkpoint'],q['pilot']['completion'],*q['pilot']['caches'],*[c['point'] for c in q['cases']]]:
        assert reused[r['path']]=={k:r[k] for k in ('bytes','sha256')}
    OUT.mkdir(exist_ok=False)
    name='SBC_P0c_remaining300_mt93wz_transport_v1.tar.gz';tarpath=OUT/name
    with tarpath.open('xb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as gz:
        with tarfile.open(fileobj=gz,mode='w',format=tarfile.USTAR_FORMAT) as tar:
            for member in sorted(raws):
                info=tarfile.TarInfo(member);info.size=len(raws[member]);info.mode=0o644;info.uid=info.gid=info.mtime=0
                tar.addfile(info,io.BytesIO(raws[member]))
    archive=rec(tarpath);verified=0
    with tarfile.open(tarpath,'r:gz') as tar:
        members=tar.getmembers();assert len(members)==303 and {m.name for m in members}==set(raws)
        for m in members:
            assert m.isfile() and not m.issym() and not m.islnk()
            b=tar.extractfile(m).read();assert b==raws[m.name];verified+=1
    assert verified==303
    (OUT/(name+'.sha256')).open('x',encoding='ascii',newline='\n').write(archive['sha256']+'  '+name+'\n')
    (OUT/(name+'.size')).open('x',encoding='ascii',newline='\n').write(str(archive['bytes'])+'\n')
    mapping=dict(schema='bcsp-sbc-p0c-remaining300-no-overwrite-install-map-v1',
        status='AWAITING_READONLY_UPLOAD_VERIFICATION_AND_SEPARATE_INSTALL_AUTHORIZATION',
        request_sha256=REQUEST_SHA,identity=q['identity'],resources=q['resources'],
        upload=dict(path='/home/jovyan/'+name,bytes=archive['bytes'],sha256=archive['sha256']),
        upload_checksum_path='/home/jovyan/'+name+'.sha256',upload_size_path='/home/jovyan/'+name+'.size',
        new_install_root=str(root),directories_to_create=[str(root),str(root/'labels')],files=records,
        reused_assets=reused,reused_asset_count=373,
        parents_to_revalidate=[str(root.parent),str(PurePosixPath(q['output']).parent)],
        runtime_controls_must_be_absent=q['control_paths'][1:],output_must_be_absent=q['output'],
        preserved_pilot_completion=q['pilot']['completion'],preserved_pilot_caches=q['pilot']['caches'],
        install_policy=dict(exclusive_create=True,overwrite=False,symlinks=False,hardlinks=False,
            recursive_extract=False,run_imports_or_tests=False,run_collection=False,automatic_retry=False,
            cleanup_after_failure=False,remote_helper_files_outside_mapping=False,
            archive_member_count=303,archive_single_member_max_bytes=2097152,
            archive_total_payload_bytes=sum(map(len,raws.values())),
            prewrite_requirements=['Recheck exact hostname/uid/GPU identity, uploaded archive and both checksum files.',
                'Rehash all373 reused assets including300 inputs, frozen15 caches/completion, donor and dependencies.',
                'Check frozen GPU/disk/RSS limits and real writable parent directories; reject linked components.',
                'Both new directories, all303 file targets, runtime controls and output must be absent.',
                'Validate exact303 regular archive members and each size/SHA256 in memory before writing.',
                'Create only the2 mapped directories and303 files by exclusive operations; anomaly stops.',
                'Do not modify, copy, delete or rerun the frozen15 pilot caches or old failure evidence.']),
        execution=dict(authorized=False,separate_full_request_SHA256_authorization_required=True,counts=q['counts'],
            total_with_verified_pilot=q['total_with_verified_pilot']),
        scope='Two isolated source files,300 original ordered training-label packages and one final request only.',
        server_checks_performed_in_this_packaging_step=False)
    mapfile=OUT/'SBC_P0c_remaining300_mt93wz_install_mapping_v1.json';save(mapfile,mapping)
    save(OUT/'transport_freeze_receipt_v1.json',dict(status='LOCAL_MINIMAL303_TRANSPORT_AND_INSTALL_MAPPING_FROZEN',
        request=rec(request),archive=archive,mapping=rec(mapfile),archive_members_byte_verified=303,
        file_breakdown=dict(entry=1,observer=1,training_labels=300,request=1),new_directories=2,reused_assets=373,
        total_payload_bytes=sum(map(len,raws.values())),member_local_sources=local,
        request_and_runtime_source_bytes_unchanged=True,pilot_caches_or_checkpoint_or_inputs_repackaged=False,
        old_failure_artifacts_modified=False,upload_performed=False,server_operations=0,model_calls=0))
    save(OUT/'local_artifact_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
    print(json.dumps(dict(status='TRANSPORT303_FROZEN',archive_bytes=archive['bytes'],archive_sha256=archive['sha256'],
        payload_files=303,new_directories=2,reused_assets=373,request_sha256=REQUEST_SHA,server_operations=0)))
if __name__=='__main__':main()
