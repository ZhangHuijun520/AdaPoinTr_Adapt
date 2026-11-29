"""Local-only deterministic eleven-member transport and no-overwrite mapping."""
from pathlib import Path, PurePosixPath
import gzip
import hashlib
import io
import json
import tarfile

D=Path(__file__).resolve().parent
F=D/'final_freeze_v1'
T=D/'transport_iu955s_v1'
REQUEST_SHA='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0'

def sha(raw): return hashlib.sha256(raw).hexdigest()
def load(p): return json.loads(p.read_bytes())
def record(p):
    b=p.read_bytes()
    return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def put(p,v):
    with p.open('x',encoding='utf-8') as f:
        json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')

def main():
    # Confirm the frozen evidence set before reading payload bytes.
    for r in load(F/'freeze_hash_index_v1.json')['files']:
        assert record(Path(r['path']))==r, r['path']
    proof=load(F/'P3_and_request_freeze_receipt_v1.json')
    qp=Path(proof['request']['path']); assert record(qp)==proof['request']
    assert proof['request']['sha256']==REQUEST_SHA
    q=load(qp); payload=load(F/'pending_payload_sources_v1.json')
    assert payload['count']==len(payload['files'])==11
    assert q['execution_authorized'] is False and q['counts']==dict(complete_forward=6,loss=0,backward=0,optimizer_step=0)
    root=PurePosixPath(q['install_root'])
    assert root.is_absolute() and '..' not in root.parts and root.parent==PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party')
    files=[]; blobs={}; sources=[]
    for row in payload['files']:
        local,remote=row['local'],row['remote']; p=Path(local['path'])
        assert record(p)==local
        assert (local['bytes'],local['sha256'])==(remote['bytes'],remote['sha256'])
        target=PurePosixPath(remote['path'])
        assert target.is_relative_to(root) and '..' not in target.parts
        member=str(target.relative_to(root))
        assert not PurePosixPath(member).is_absolute() and member not in blobs
        assert PurePosixPath(member).parent in (PurePosixPath('.'),PurePosixPath('raw'))
        b=p.read_bytes(); assert len(b)==local['bytes'] and sha(b)==local['sha256']
        blobs[member]=b
        files.append(dict(member=member,target=str(target),bytes=len(b),sha256=sha(b)))
        sources.append(dict(member=member,source=local))
    files.sort(key=lambda x:x['member']); sources.sort(key=lambda x:x['member'])
    assert len(files)==11 and sum(x['bytes'] for x in files)==payload['bytes']==1435665
    assert sum(x['member'].endswith('.py') for x in files)==6
    assert sum(x['member'].endswith('.nrrd') for x in files)==4
    assert sum(x['member'].endswith('.json') for x in files)==1
    # No remote operation is performed. New local directory/archive only.
    T.mkdir(exist_ok=False)
    name='LGCS_P0_first2_native6_iu955s_transport_v1.tar.gz'
    archive=T/name
    with archive.open('xb') as raw:
        with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as gz:
            with tarfile.open(fileobj=gz,mode='w',format=tarfile.USTAR_FORMAT) as tar:
                for row in files:
                    info=tarfile.TarInfo(row['member'])
                    info.size=row['bytes']; info.mode=0o644; info.uid=info.gid=0
                    info.uname=info.gname=''; info.mtime=0
                    tar.addfile(info,io.BytesIO(blobs[row['member']]))
    # Reopen the actual archive, require exactly the allowed regular files and bytes.
    with tarfile.open(archive,'r:gz') as tar:
        members=tar.getmembers()
        assert [x.name for x in members]==[x['member'] for x in files]
        assert len(members)==len({x.name for x in members})==11
        for member,row in zip(members,files):
            assert member.isfile() and not member.issym() and not member.islnk() and member.size==row['bytes']
            stream=tar.extractfile(member); assert stream is not None
            b=stream.read(); assert len(b)==row['bytes'] and sha(b)==row['sha256']
    ar=record(archive)
    (T/(name+'.sha256')).write_text(ar['sha256']+'  '+name+'\n',encoding='ascii')
    (T/(name+'.size')).write_text(str(ar['bytes'])+'\n',encoding='ascii')
    put(T/'transport_member_manifest_v1.json',dict(archive=ar,members=files,member_count=11,uncompressed_bytes=sum(x['bytes'] for x in files),all_members_reopened_and_hash_verified=True,archive_has_directory_entries=False))
    put(T/'local_payload_source_index_v1.json',dict(files=sources,request_sha256=REQUEST_SHA))
    mapping=dict(schema='lgcs-p0-first2-no-overwrite-install-v1',status='FROZEN_LOCAL_MAPPING_UPLOAD_INSTALL_EXECUTION_SEPARATELY_AUTHORIZED',request_sha256=REQUEST_SHA,identity=q['identity'],resources=q['resources'],upload=dict(path='/home/jovyan/'+name,bytes=ar['bytes'],sha256=ar['sha256']),upload_checksum_path='/home/jovyan/'+name+'.sha256',upload_size_path='/home/jovyan/'+name+'.size',new_install_root=str(root),directories_to_create=[str(root),str(root/'raw')],files=files,reused_assets=q['reused_assets'],reused_asset_count=57,counts=q['counts'],output=q['output'],launcher_evidence_root=q['launcher_evidence_root'],controls=q['controls'],deadline=q['deadline'],write_preconditions=dict(explicit_separate_installation_authorization=True,reverify_identity_and_GPU=True,reverify_resources=True,reverify_upload_archive_size_sha256_and_exact11_members=True,reverify_57_reused_assets=True,canonical_existing_parent_must_be_writable=True,reject_any_ancestor_symlink=True,all_11_file_targets_absent=True,both_directory_targets_absent=True,all_targets_strictly_within_new_install_root=True,create_files_exclusive=True,no_overwrite_or_merge=True,verify_all_preconditions_before_first_write=True,post_write_member_hash_readback=True),failure_policy=dict(stop_immediately=True,automatic_retry=False,overwrite=False,automatic_rollback_or_delete=False,preserve_partial_state_for_readonly_audit=True),installation_authorized=False,execution_authorized=False,installation_does_not_authorize_execution=True,no_tests_or_model_calls_during_install=True,formal_post_installation_audit_separately_authorized=True)
    mp=T/'LGCS_P0_first2_native6_iu955s_install_mapping_v1.json'; put(mp,mapping)
    put(T/'transport_freeze_receipt_v1.json',dict(status='LOCAL_TRANSPORT_AND_MAPPING_FROZEN_NOT_UPLOADED_OR_INSTALLED',request=proof['request'],request_unchanged=True,archive=ar,install_mapping=record(mp),file_count=11,directories_to_create_count=2,uncompressed_payload_bytes=1435665,composition=dict(python_files=6,D_G_volumes=4,request_files=1),all_archive_members_reopened_and_exact_hash_verified=True,reused_assets=57,server_connections=0,server_writes=0,installation_authorized=False,execution_authorized=False,real_forward=0,transport_builder=record(Path(__file__).resolve())))
    put(T/'freeze_hash_index_v1.json',dict(files=[record(p) for p in sorted(T.iterdir()) if p.is_file()],includes_self=False))
    # Last invariant: packaging has not changed request, payload sources or prior evidence.
    assert sha(qp.read_bytes())==REQUEST_SHA
    assert all(record(Path(x['source']['path']))==x['source'] for x in sources)
    print(json.dumps(dict(status='FROZEN_LOCAL_ONLY',archive_bytes=ar['bytes'],archive_sha256=ar['sha256'],members=11,new_directories=2,request_sha256=REQUEST_SHA,server_operations=0)))

if __name__=='__main__': main()
