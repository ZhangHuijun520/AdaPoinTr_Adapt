"""Freeze the eight regular files for the pending NCP R_D request locally."""
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile

BASE = Path(__file__).resolve().parents[1] / 'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_d_preparation_v1'
DEST = BASE/'transport_o1g2ql_v1'
STEM = 'NCP_R_D_FC780_o1g2ql'
REQUEST_SHA = 'f1a35c12accf368d115eba685ca7866f389e6bf720ae76c07ed2728f5f62ffad'
KEYS = {'worker','constructor','contract','order','initial','initial_rng','C_cleanup_receipt'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def record(path):
    data = path.read_bytes()
    return dict(path=str(path), bytes=len(data), sha256=digest(data))


def exact(rec):
    path = Path(rec['path'])
    assert path.is_absolute() and path.is_file() and path.resolve(strict=True)==path
    a=path.stat()
    data=path.read_bytes()
    b=path.stat()
    assert (a.st_size,a.st_mtime_ns,a.st_ino)==(b.st_size,b.st_mtime_ns,b.st_ino)
    assert (len(data),digest(data))==(rec['bytes'],rec['sha256']), path
    return data


def write(path, value):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(value,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')


def main():
    freeze=record(BASE/'R_D_pending_request_freeze_receipt_v1.json')
    frozen=json.loads(exact(freeze))
    assert frozen['status']=='FROZEN_R_D_PENDING_INSTALLATION_AND_SEPARATE_EXECUTION_AUTHORIZATION'
    req=frozen['request']
    raw=exact(req)
    assert req['sha256']==REQUEST_SHA
    q=json.loads(raw)
    assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized']
    assert (q['arm'],q['fold'],q['counts']['optimizer_step'])==('R','D',780)
    assert q['transport_not_yet_frozen'] and frozen['server_writes']==0
    assert q['evidence']['D_CPU']==frozen['CPU'] and q['evidence']['D_P3']==frozen['P3']
    cpu=json.loads(exact(frozen['CPU']))
    p3=json.loads(exact(frozen['P3']))
    assert cpu['status']=='PASS_TARGETED_D_ENTRY_CPU_CONTRACT' and len(cpu['checks'])==14
    assert p3['status']=='PASS_R_D_PREPARATION_ORIGINAL_CONTRACT' and not p3['training_authorized']
    assert cpu['payload']==frozen['new_payload'] and set(cpu['payload'])==KEYS
    assert p3['worker']==q['bindings']['worker']
    ready=json.loads(exact(q['evidence']['server_resource']))
    root=PurePosixPath(q['install_root'])
    assert root.is_absolute() and '..' not in root.parts
    assert ready['status']=='PASS_D_TARGETS_SAME_GPU_RESOURCES' and ready==frozen['fresh_target_readonly']
    assert ready['missing_targets']==[str(root),q['output']] and ready['remote_writes']==0
    assert q['identity']['hostname']=='shu-common-25721452-notebook-o1g2ql-0'
    assert q['control_paths'][0]==str(root/Path(req['path']).name)
    assert q['checkpoint_readback_paths']==[q['output']+'/'+item for item in ('initial-FC-state.pth','ckpt-last.pth')]

    members={}
    def add(binding, data):
        target=PurePosixPath(binding['path'])
        assert target.parent==root and target.name not in members
        assert (len(data),digest(data))==(binding['bytes'],binding['sha256'])
        members[target.name]=(binding,data)
    for key,row in cpu['payload'].items():
        binding=row['remote']
        assert binding==q['bindings'][key]
        source=Path(row['local'])
        assert source.parent==BASE/'payload_v1' and source.name==PurePosixPath(binding['path']).name
        add(binding,exact(dict(binding,path=str(source))))
    add(dict(req,path=q['control_paths'][0]),raw)
    assert len(members)==8
    reuse={r['path']:r for r in q['reused_assets']}
    assert len(reuse)==len(q['reused_assets'])==frozen['reused_assets']==1314
    targets={r['path'] for r,_ in members.values()}
    assert targets.isdisjoint(reuse)
    assert root not in {PurePosixPath(p).parent for p in reuse}
    for key,r in q['bindings'].items():
        if key not in KEYS:
            assert reuse[r['path']]==r,key
    for r in [q['checkpoint'],q['chamfer'],q['raw_reference_index'],*q['parent']['provider'],*q['dependency_metadata']]:
        assert reuse[r['path']]=={k:r[k] for k in ('path','bytes','sha256')},r['path']

    DEST.mkdir()
    archive=DEST/(STEM+'_transport_v1.tar.gz')
    with archive.open('xb') as f, gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        with tarfile.open(fileobj=g,mode='w|',format=tarfile.USTAR_FORMAT) as tar:
            for name,(r,data) in sorted(members.items()):
                entry=tarfile.TarInfo(name)
                entry.size=r['bytes']
                entry.mode=0o644
                tar.addfile(entry,io.BytesIO(data))
    files=[]
    with tarfile.open(archive,'r:gz') as tar:
        for entry,name in zip(tar,sorted(members),strict=True):
            assert entry.name==name and entry.isfile() and not entry.pax_headers and entry.mode==0o644
            r,data=members[name]
            observed=tar.extractfile(entry).read()
            assert entry.size==len(observed)==len(data) and digest(observed)==r['sha256'] and observed==data
            files.append(dict(member=name,target=r['path'],bytes=entry.size,sha256=r['sha256']))
    unpacked=sum(r['bytes'] for r in files)
    ar=record(archive)
    checksums=archive.with_name(archive.name+'.sha256')
    size=archive.with_name(archive.name+'.size')
    listing=archive.with_name(archive.name+'.members.json')
    with checksums.open('x',encoding='ascii',newline='\n') as f:
        f.write(ar['sha256']+'  '+archive.name+'\n')
    with size.open('x',encoding='ascii',newline='\n') as f:
        f.write(str(ar['bytes'])+'\n')
    member_manifest=dict(schema='NCP-R-D-FC780-exact8-members-v1',request_sha256=REQUEST_SHA,archive_name=archive.name,
        archive_bytes=ar['bytes'],archive_sha256=ar['sha256'],regular_members=8,directory_members=0,link_members=0,
        unpacked_bytes=unpacked,members=[{k:r[k] for k in ('member','bytes','sha256')} for r in files])
    write(listing,member_manifest)
    uploads=[dict(r,path='/home/jovyan/'+Path(r['path']).name)
             for r in (ar,record(checksums),record(size),record(listing))]
    group_free=q['readiness']['required_group_free_bytes']
    mapping=dict(schema='NCP-R-D-FC780-exact8-exclusive-install-v1',
        status='LOCAL_TRANSPORT_FROZEN_INSTALL_EXECUTION_SEPARATE',
        request_sha256=REQUEST_SHA,identity=q['identity'],resources=q['resources'],
        C_cleanup_receipt=q['bindings']['C_cleanup_receipt'],upload=uploads[0],upload_files=uploads,
        upload_checksum_path=uploads[1]['path'],upload_size_path=uploads[2]['path'],upload_members=uploads[3],
        existing_install_root=None,new_install_root=str(root),directories_to_create=[str(root)],
        required_existing_writable_parents=[str(root.parent),str(PurePosixPath(q['output']).parent)],
        files=files,reused_assets=q['reused_assets'],reused_asset_count=len(reuse),
        expected_root_members_after_install=sorted(members),
        paths_must_remain_absent=[str(root),*sorted(targets),*q['control_paths'][1:],q['output']],
        frozen_group_budget=q['bindings']['group_budget'],deadline_Beijing='2026-12-02 23:59',
        minimum_free_before_install_bytes=group_free+unpacked,
        pre_write_conditions=[
            'Revalidate SHA256, sizes and exact eight regular members of four uploaded files.',
            'Recheck the same container, GPU UUID, idle GPU, Python identity, storage and frozen schedule.',
            'Rehash all 1314 reused assets and verify canonical, writable parents and every absent target.',
        ],
        install_policy=dict(files=8,new_directories=1,file_mode='0644',directory_mode='0755',
            separate_authorization_required=True,overwrite=False,automatic_retry=False,automatic_rollback=False,
            stop_on_any_error=True,leave_partial_state_for_readonly_audit=True,run_tests=False,
            run_CUDA=False,run_training=False,create_authorization=False,create_runtime=False),
        execution_separate_authorization_required=True,
        post_installation='Independent read-only audit of the new directory and eight files.',
        training_counts_if_later_authorized=q['counts'],checkpoint_readback_paths=q['checkpoint_readback_paths'],
        evidence=dict(request=req,CPU=frozen['CPU'],P3=frozen['P3'],source_freeze=freeze,
                     readiness=q['evidence']['server_resource']))
    target=DEST/(STEM+'_install_mapping_v1.json')
    write(target,mapping)
    assert json.loads(target.read_bytes())==mapping and json.loads(listing.read_bytes())==member_manifest
    assert checksums.read_text().split()==[ar['sha256'],archive.name] and int(size.read_text())==ar['bytes']
    assert exact(req)==raw and record(archive)==ar
    receipt=dict(status='PASS_LOCAL_EXACT8_R_D_TRANSPORT_AND_MAPPING',request=req,archive=ar,
        checksum=record(checksums),sizefile=record(size),members=record(listing),mapping=record(target),
        payload_files=8,new_directories=1,reused_asset_count=len(reuse),unpacked_bytes=unpacked,
        server_operations=0,uploaded=False,installed=False,training_steps=0)
    write(DEST/'transport_freeze_receipt_v1.json',receipt)
    print(json.dumps(receipt))


if __name__=='__main__':
    main()
