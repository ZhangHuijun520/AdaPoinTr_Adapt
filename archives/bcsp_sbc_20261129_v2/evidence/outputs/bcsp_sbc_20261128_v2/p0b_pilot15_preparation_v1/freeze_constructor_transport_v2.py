"""Local-only two-file supplement: unchanged frozen adapter and v2 request."""
from pathlib import Path,PurePosixPath
import ast,gzip,hashlib,io,json,tarfile
HERE=Path(__file__).resolve().parent
PREP=HERE/'constructor_request_v2'
OUT=PREP/'transport_mt93wz_v2'
REQ_SHA='c785139a4cde429ecabfcd9287e5f616127a8ed70ef2d47cb1908c12e2c61892'
def h(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=h(b))
def save(p,obj):
    with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
    for r in load(PREP/'evidence_sha256_index_v2.json')['files']:
        assert rec(Path(r['path']))==r
    src=load(PREP/'minimal_new_payload_sources_v2.json')
    qfile=PREP/'SBC_P0b_pilot15_execution_request_mt93wz_v2.json';assert rec(qfile)['sha256']==REQ_SHA
    q=load(qfile);root=PurePosixPath(q['install_root'])
    assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and q['execution_authorized'] is False
    assert src['request_sha256']==REQ_SHA and len(src['files'])==2
    cpu=load(HERE/'constructor_cpu_regression_v1/CPU_receipt_v1.json')
    assert len(cpu['checks'])==7 and all(r['status']=='PASS' for r in cpu['checks']) and not cpu['CUDA_initialized']
    files=[];raws={};locals={}
    for s in src['files']:
        p=Path(s['local']['path']);assert rec(p)==s['local']
        target=PurePosixPath(s['target']);member=target.relative_to(root).as_posix()
        assert target.is_absolute() and '..' not in target.parts and len(PurePosixPath(member).parts)==1
        b=p.read_bytes();assert member not in raws
        if p.suffix=='.py':ast.parse(b,filename=str(p))
        raws[member]=b;locals[member]=rec(p)
        files.append(dict(member=member,target=str(target),bytes=len(b),sha256=h(b)))
    assert set(raws)=={'sbc_constructor_adapter_v1.py',qfile.name}
    assert files[0]['target']==q['bindings']['prefix']['path'] and files[1]['target']==q['control_paths'][0]
    previous_mapping=load(HERE/'transport_mt93wz_v1/SBC_P0b_pilot15_mt93wz_install_mapping_v1.json')
    assert h((HERE/'transport_mt93wz_v1/SBC_P0b_pilot15_mt93wz_install_mapping_v1.json').read_bytes())=='3f7451cec988f9bcae933ea522ba3c8d0b24f8fb693f6004b47a429e2f2c71c2'
    reused=dict(previous_mapping['reused_assets'])
    def add(r):
        path=r['path'];v={k:r[k] for k in ('bytes','sha256')}
        assert path not in reused or reused[path]==v
        assert path not in {x['target'] for x in files};reused[path]=v
    for key,r in q['bindings'].items():
        if key!='prefix':add(r)
    for row in q['cases']:add(row['labels'])
    assert len(reused)==88
    # Freeze-only: target absence and server freshness remain separate read-only checks.
    OUT.mkdir(exist_ok=False)
    name='SBC_P0b_constructor_request_mt93wz_supplement_v2.tar.gz';tarpath=OUT/name
    with tarpath.open('xb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as gz:
        with tarfile.open(fileobj=gz,mode='w',format=tarfile.USTAR_FORMAT) as tar:
            for member in sorted(raws):
                info=tarfile.TarInfo(member);info.size=len(raws[member]);info.mode=0o644;info.uid=info.gid=info.mtime=0
                tar.addfile(info,io.BytesIO(raws[member]))
    archive=rec(tarpath)
    with tarfile.open(tarpath,'r:gz') as tar:
        members=tar.getmembers();assert len(members)==2 and {m.name for m in members}==set(raws)
        for member in members:
            assert member.isfile() and not member.issym() and not member.islnk()
            b=tar.extractfile(member).read();assert b==raws[member.name]
    (OUT/(name+'.sha256')).open('x',encoding='ascii',newline='\n').write(archive['sha256']+'  '+name+'\n')
    (OUT/(name+'.size')).open('x',encoding='ascii',newline='\n').write(str(archive['bytes'])+'\n')
    mapping=dict(schema='bcsp-sbc-p0b-constructor-supplement-install-mapping-v2',
        status='AWAITING_READONLY_UPLOAD_VERIFICATION_AND_SEPARATE_INSTALL_AUTHORIZATION',
        request_sha256=REQ_SHA,identity=q['identity'],resources=q['resources'],
        upload=dict(path='/home/jovyan/'+name,bytes=archive['bytes'],sha256=archive['sha256']),
        upload_checksum_path='/home/jovyan/'+name+'.sha256',upload_size_path='/home/jovyan/'+name+'.size',
        new_install_root=str(root),directories_to_create=[str(root)],files=files,
        reused_assets=reused,reused_asset_count=88,
        parents_to_revalidate=[str(root.parent),str(PurePosixPath(q['output']).parent)],
        output_must_be_absent=q['output'],runtime_controls_must_be_absent=q['control_paths'][1:],
        preserve_existing_failure_paths=[previous_mapping['new_install_root'],previous_mapping['output_must_be_absent']],
        install_policy=dict(exclusive_create=True,overwrite=False,symlinks=False,hardlinks=False,
            remote_helpers_or_scripts_outside_mapping=False,recursive_extract=False,run_imports_or_tests=False,
            run_diagnostic=False,automatic_retry=False,cleanup_after_failure=False,
            prewrite_requirements=['Verify exact current hostname/uid/GPU binding, uploaded archive and both checksum files.',
                'Hash all88 reused assets and verify request resource thresholds.',
                'Resolve real parent directories, reject symlink components and check write/search permissions.',
                'New installation directory, both targets, both controls and new output must all be absent.',
                'Verify exactly2 regular archive members and their complete bytes before writing.',
                'Create only1 mapped directory and2 mapped files with exclusive operations; anomaly stops.']),
        execution=dict(authorized=False,separate_full_request_hash_authorization_required=True,counts=q['counts']),
        scope='Install constructor adapter and request only; reuse existing worker, statistics,FC,native loader,15 labels and all mother assets.',
        server_checks_performed_in_packaging_step=False)
    mapfile=OUT/'SBC_P0b_constructor_request_mt93wz_install_mapping_v2.json';save(mapfile,mapping)
    save(OUT/'transport_freeze_receipt_v2.json',dict(status='LOCAL_TWO_FILE_SUPPLEMENT_AND_NO_OVERWRITE_MAP_FROZEN',
        request=rec(qfile),adapter=locals['sbc_constructor_adapter_v1.py'],archive=archive,mapping=rec(mapfile),
        archive_member_count=2,archive_member_bytes_verified=2,payload_bytes=sum(map(len,raws.values())),
        directories_to_create=1,reused_assets=88,
        request_and_adapter_bytes_unchanged=True,authorization_or_runtime_packaged=False,
        checkpoint_or_data_repackaged=False,old_failure_artifacts_modified=False,
        upload_performed=False,server_operations=0,model_calls=0))
    save(OUT/'local_artifact_sha256_index_v2.json',dict(files=[rec(p) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
    print(json.dumps(dict(status='TWO_FILE_SUPPLEMENT_FROZEN',archive_bytes=archive['bytes'],archive_sha256=archive['sha256'],
        files=2,new_directories=1,reused_assets=88,request_sha256=REQ_SHA,server_operations=0)))
if __name__=='__main__':main()
