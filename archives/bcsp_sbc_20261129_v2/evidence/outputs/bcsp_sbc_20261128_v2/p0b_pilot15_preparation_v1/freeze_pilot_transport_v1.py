"""Local-only minimal archive and exact no-overwrite map for the frozen pilot."""
import ast,gzip,hashlib,io,json,tarfile
from pathlib import Path,PurePosixPath

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=HERE/'transport_mt93wz_v1'
REQUEST_SHA='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f'
def load(p):return json.loads(p.read_bytes())
def h(raw):return hashlib.sha256(raw).hexdigest()
def save(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(value,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def record(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=h(b))
def main():
    request=HERE/'SBC_P0b_pilot15_execution_request_mt93wz_v1.json'
    assert h(request.read_bytes())==REQUEST_SHA
    q=load(request);src=load(HERE/'pilot_local_payload_sources_v1.json')
    review=load(HERE/'pilot_final_request_freeze_receipt_v1.json')
    assert review['request']['sha256']==REQUEST_SHA and review['CPU_checks']=='8/8'
    install=PurePosixPath(q['install_root']);assert install.is_absolute() and '..' not in install.parts
    files=[];raws={};sources={}
    def add(local,rec):
        local=Path(local);data=local.read_bytes();target=PurePosixPath(rec['path'])
        assert len(data)==rec['bytes'] and h(data)==rec['sha256']
        member=target.relative_to(install).as_posix()
        assert not member.startswith('/') and '..' not in PurePosixPath(member).parts
        assert member not in raws and str(target) not in {r['target'] for r in files}
        if member.endswith('.py'):ast.parse(data,filename=str(local))
        files.append(dict(member=member,target=str(target),bytes=len(data),sha256=h(data)))
        raws[member]=data;sources[member]=record(local)
    for key,rec in q['bindings'].items():add(src['implementation'][key]['path'],rec)
    labels={Path(r['path']).name:r for r in src['labels']}
    for case in q['cases']:
        rec=case['labels'];add(labels[PurePosixPath(rec['path']).name]['path'],rec)
    add(request,dict(path=q['control_paths'][0],bytes=request.stat().st_size,sha256=REQUEST_SHA))
    assert len(files)==21 and len({r['target'] for r in files})==21
    assert set(raws)=={PurePosixPath(r['path']).relative_to(install).as_posix() for r in q['bindings'].values()}|{
        'labels/'+PurePosixPath(r['labels']['path']).name for r in q['cases']}|{request.name}
    reused={}
    def reuse(rec):
        val={k:rec[k] for k in ('bytes','sha256')};p=rec['path']
        assert p not in {r['target'] for r in files}
        assert p not in reused or reused[p]==val
        reused[p]=val
    parent=q['parent']
    for rec in parent['dependencies']+parent['provider']+list(parent['implementation'].values()):reuse(rec)
    for key in ('p2_support','parent_scope','static_config'):reuse(parent[key])
    reuse(q['checkpoint'])
    for row in q['cases']:reuse(row['point'])
    # Exact eighteen project sources and base YAML consumed by the frozen native loader.
    scopefile=ROOT/'deliverables/cranial_bcsp_fullmamba_20261112_v1/public_payload/support_sources/metadata/frozen_scope_v3.json'
    assert h(scopefile.read_bytes())==parent['parent_scope']['sha256']
    scope=load(scopefile)['bindings'];root=PurePosixPath(parent['model_root'])
    for rec in scope['candidate']:
        reuse(dict(rec,path=str(root/rec['relative_target'])))
    for rec in scope['isolated_model_project_sources']:
        reuse(dict(rec,path=str(root/rec['relative_path'])))
    reuse(dict(scope['base_config'],path=str(root/'base_model.yaml')))
    old=load(ROOT/'outputs/bcsp_ejtc_20261127_v2/d1_t_d_preparation_v1/transport_h7vvrr_v1/EJTC_T_D_h7vvrr_install_mapping_v1.json')
    reuse(dict(old['reused_assets'][q['identity']['python_realpath']],path=q['identity']['python_realpath']))
    OUT.mkdir(exist_ok=False)
    name='SBC_P0b_pilot15_mt93wz_transport_v1.tar.gz';archive=OUT/name
    with archive.open('xb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as gz:
        with tarfile.open(fileobj=gz,mode='w',format=tarfile.USTAR_FORMAT) as tar:
            for member in sorted(raws):
                t=tarfile.TarInfo(member);t.size=len(raws[member]);t.mode=0o644;t.mtime=0;t.uid=t.gid=0
                tar.addfile(t,io.BytesIO(raws[member]))
    archive_rec=record(archive)
    with tarfile.open(archive,'r:gz') as tar:
        members=tar.getmembers();assert len(members)==21
        assert {m.name for m in members}==set(raws)
        for m in members:
            assert m.isfile() and not m.issym() and not m.islnk()
            b=tar.extractfile(m).read();assert b==raws[m.name]
    (OUT/(name+'.sha256')).open('x',encoding='ascii',newline='\n').write(archive_rec['sha256']+'  '+name+'\n')
    (OUT/(name+'.size')).open('x',encoding='ascii',newline='\n').write(str(archive_rec['bytes'])+'\n')
    mapping=dict(schema='bcsp-sbc-p0b-install-mapping-v1',
        status='AWAITING_UPLOAD_READONLY_VERIFICATION_AND_SEPARATE_INSTALL_AUTHORIZATION',
        identity=q['identity'],request_sha256=REQUEST_SHA,
        upload=dict(path='/home/jovyan/'+name,bytes=archive_rec['bytes'],sha256=archive_rec['sha256']),
        upload_checksum_path='/home/jovyan/'+name+'.sha256',upload_size_path='/home/jovyan/'+name+'.size',
        new_install_root=str(install),directories_to_create=[str(install),str(install/'labels')],
        files=files,reused_assets=reused,
        output_must_be_absent=q['output'],runtime_controls_must_be_absent=q['control_paths'][1:],
        parents_to_revalidate=[str(install.parent),str(PurePosixPath(q['output']).parent)],
        install_policy=dict(exclusive_create=True,overwrite=False,symlinks=False,hardlinks=False,
          run_imports_or_tests=False,run_prediction=False,recursive_extract=False,
          requirements_before_any_write=['Recheck exact hostname/uid and upload bytes/SHA256.',
            'Rehash ALL reused assets and check resources against the frozen request.',
            'Resolve parent directories, reject symlink path components and verify writable real parents.',
            'Both new directories, all21 file targets, both runtime controls and output must be absent.',
            'Verify complete exact archive member list, regular types and bytes before writing.',
            'Create only the2 mapped directories and21 mapped files; any anomaly stops, no retry or cleanup.']),
        execution=dict(separate_full_request_SHA256_authorization_required=True,authorized=False,
            counts=q['counts']),server_checks_performed_in_this_packaging_step=False)
    mapfile=OUT/'SBC_P0b_pilot15_mt93wz_install_mapping_v1.json';save(mapfile,mapping)
    save(OUT/'transport_freeze_receipt_v1.json',dict(status='LOCAL_MINIMAL_TRANSPORT_AND_NO_OVERWRITE_MAPPING_FROZEN',
        request=record(request),archive=archive_rec,mapping=record(mapfile),payload_file_count=21,
        file_breakdown=dict(implementation_sources=5,training_label_packages=15,request=1),
        directories_to_create=2,reused_asset_count=len(reused),total_payload_bytes=sum(map(len,raws.values())),
        archive_members_byte_verified=21,request_bytes_unchanged=True,
        member_local_sources=sources,upload_performed=False,server_writes=0,model_calls=0,
        packaged_checkpoint=False,packaged_existing_inputs=False,authorization_or_runtime_material_included=False))
    save(OUT/'local_artifact_sha256_index_v1.json',dict(files=[record(p) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
    print(json.dumps(dict(status='TRANSPORT_FROZEN',files=21,dirs=2,reused=len(reused),archive_bytes=archive_rec['bytes'],
        archive_sha256=archive_rec['sha256'],request_sha256=REQUEST_SHA)))
if __name__=='__main__':main()
