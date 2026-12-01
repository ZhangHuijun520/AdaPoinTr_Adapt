"""Local transport freeze for the four frozen D-fold Native525 files."""
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile

from prepare_ncp_d_native525_v1 import O, REQUEST, ENTRY, SCOPE, MATRIX

STEM = 'NCP_NRSKT_D_native525_o1g2ql'
REQUEST_HASH = '09dc894592b2fd1762cfbb9cae251e4c7ca0057a3537029bc5f5957feebc0d2e'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def record(path):
    raw = path.read_bytes()
    return dict(path=str(path), bytes=len(raw), sha256=digest(raw))


def exact(binding, key='path'):
    p = Path(binding[key])
    assert p.is_absolute() and p.is_file() and not any(x.is_symlink() for x in (p,*p.parents))
    raw = p.read_bytes()
    assert (len(raw),digest(raw))==(binding['bytes'],binding['sha256'])
    return raw


def save(path,obj):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')


def main():
    pending=O/'pending_request_v1'
    p3_path=pending/'P3_NCP_D_Native525_receipt_v1.json'
    idx_path=pending/'future_payload_sources_v1.json'
    p3=json.loads(p3_path.read_bytes())
    idx=json.loads(idx_path.read_bytes())
    request=exact(p3['request'])
    q=json.loads(request)
    assert p3['status']=='PASS_NCP_D_NATIVE525_P3_REQUEST_FROZEN' and digest(request)==REQUEST_HASH
    assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and q['execution_authorized'] is False
    assert q['arms']==list('NRSKT') and q['counts']['forward']==525
    assert all(v==0 for k,v in q['counts'].items() if k!='forward')
    assert not idx['installation_authorized'] and not idx['prediction_authorized']
    cpu=json.loads(exact(p3['CPU']))
    assert len(cpu['checks'])==6 and all(c['status']=='PASS' for c in cpu['checks'])
    assert not cpu['CUDA_initialized'] and cpu['real_model_forwards']==cpu['parameter_updates']==0
    for r in [*cpu['sources'], *q['evidence']['readiness'], *q['evidence']['training_audits'].values()]:
        exact(r)
    ready=json.loads(exact(p3['readiness']))
    assert ready['budget_pass'] and ready['targets_absent']
    root=PurePosixPath(q['install_root'])
    assert root.is_absolute() and '..' not in root.parts and idx['new_directories']==[str(root)]
    assert idx['paths_must_remain_absent']==[str(root),q['output'],*q['control_paths']]
    expected={n:q['bindings'][k] for n,k in [(ENTRY,'worker'),(SCOPE,'scope'),(MATRIX,'matrix')]}
    expected[REQUEST]=dict(p3['request'],path=q['control_paths'][0])
    assert len(idx['files'])==idx['files_count']==len(expected)==4
    payload={}
    for r in idx['files']:
        remote=PurePosixPath(r['remote'])
        assert remote.parent==root and remote.name in expected and remote.name not in payload
        assert Path(r['local']).name==remote.name
        assert expected[remote.name]==dict(path=r['remote'],bytes=r['bytes'],sha256=r['sha256'])
        payload[remote.name]=exact(r,'local')
    assert payload[REQUEST]==request
    scope=json.loads(payload[SCOPE]);matrix=json.loads(payload[MATRIX])
    assert q['fold']==scope['fold']=='D'
    assert matrix['status']=='NCP_FOLD_D_RS_KT_TRAINING_FREEZE_PASS'
    assert scope['donor_seed']==2026112102 and not matrix['prediction_authorized']
    assert scope['arms']==q['arms'] and scope['counts']==q['counts'] and len(scope['schedule'])==525
    assert len(scope['case_ids'])==105 and len(set(scope['case_ids']))==105 and set(matrix['arms'])==set('RSKT')
    assert all(matrix['arms'][a]['audit']==q['evidence']['training_audits'][a] for a in 'RSKT')
    reused={r['path']:r for r in q['reused_assets']}
    assert idx['reused_assets']==q['reused_assets'] and len(reused)==p3['reused_files']==176
    for r in [*(x['input'] for x in scope['inputs']),*scope['checkpoints'].values()]:
        assert r==reused[r['path']]
    assert set(r['path'] for r in expected.values()).isdisjoint(reused)
    absent=list(dict.fromkeys([*idx['paths_must_remain_absent'],*(r['path'] for r in expected.values())]))

    dest=O/'transport_o1g2ql_v1'
    dest.mkdir(exist_ok=False)
    archive=dest/(STEM+'_transport_v1.tar.gz')
    with archive.open('xb') as fd:
        with gzip.GzipFile(filename='',fileobj=fd,mode='wb',mtime=0) as gz:
            with tarfile.open(fileobj=gz,mode='w|',format=tarfile.USTAR_FORMAT) as tar:
                for name,raw in sorted(payload.items()):
                    info=tarfile.TarInfo(name)
                    info.size=len(raw)
                    info.mode=0o644
                    tar.addfile(info,io.BytesIO(raw))
    files=[]
    with tarfile.open(archive,'r:gz') as tar:
        members=tar.getmembers()
        assert [m.name for m in members]==sorted(expected)
        for m in members:
            assert m.isreg() and not m.pax_headers and m.mode==0o644
            binding=expected[m.name]
            raw=tar.extractfile(m).read()
            assert raw==payload[m.name] and (m.size,digest(raw))==(binding['bytes'],binding['sha256'])
            files.append(dict(member=m.name,target=binding['path'],bytes=m.size,sha256=binding['sha256']))
    ar=record(archive)
    checksum=archive.with_name(archive.name+'.sha256')
    size=archive.with_name(archive.name+'.size')
    invpath=archive.with_name(archive.name+'.members.json')
    for p,value in [(checksum,ar['sha256']+'  '+archive.name),(size,str(ar['bytes']))]:
        with p.open('x',encoding='ascii',newline='\n') as f:
            f.write(value+'\n')
    inventory=dict(request_sha256=REQUEST_HASH,archive_name=archive.name,archive_bytes=ar['bytes'],
                   archive_sha256=ar['sha256'],regular_members=4,directory_members=0,link_members=0,
                   members=[{k:r[k] for k in ('member','bytes','sha256')} for r in files])
    save(invpath,inventory)
    uploads=[dict(r,path='/home/jovyan/'+Path(r['path']).name)
             for r in (ar,record(checksum),record(size),record(invpath))]
    mpath=dest/(STEM+'_install_mapping_v1.json')
    mapping=dict(schema='NCP-D-Native525-exclusive-install-v1',
        status='LOCAL_TRANSPORT_FROZEN_INSTALL_AND_PREDICTION_SEPARATE',request_sha256=REQUEST_HASH,
        upload=uploads[0],upload_files=uploads,upload_checksum_path=uploads[1]['path'],
        upload_size_path=uploads[2]['path'],upload_members=uploads[3],identity=q['identity'],
        resources=q['resources'],install_root=str(root),directories_to_create=[str(root)],files=files,
        reused_assets=q['reused_assets'],reused_asset_count=176,
        expected_root_members_after_install=sorted(payload),paths_must_remain_absent=absent,
        minimum_free_before_install_bytes=20132659200+sum(r['bytes'] for r in files),
        whole_matrix_remaining_seconds=72000,deadline_UTC='2026-12-02T15:59:00+00:00',
        pre_write_conditions=['Verify all four uploads and all four archive member hashes.',
                              'Rehash 176 reused assets and recheck device, resources and frozen deadline.',
                              'Check the bound parent paths and absence of every new path.'],
        install_policy=dict(files=4,new_directories=1,file_mode='0644',directory_mode='0755',
            separate_authorization_required=True,overwrite=False,automatic_retry=False,
            automatic_rollback=False,stop_on_any_error=True,run_tests=False,run_CUDA=False,
            run_training=False,run_prediction=False,create_authorization=False,create_runtime=False),
        execution_separate_authorization_required=True,prediction_counts_if_later_authorized=q['counts'],
        post_installation='Independent read-only freeze audit of the four installed files.',
        evidence=dict(request=p3['request'],P3=record(p3_path),source_index=record(idx_path),CPU=p3['CPU']))
    save(mpath,mapping)
    assert json.loads(mpath.read_bytes())==mapping and json.loads(invpath.read_bytes())==inventory
    assert checksum.read_text().split()==[ar['sha256'],archive.name] and int(size.read_text())==ar['bytes']
    assert record(archive)==ar and exact(p3['request'])==request
    receipt=dict(status='PASS_LOCAL_NCP_D_NATIVE525_EXACT4_TRANSPORT',archive=ar,checksum=record(checksum),
        sizefile=record(size),members=record(invpath),mapping=record(mpath),request=p3['request'],
        payload_files=4,new_directories=1,reused_asset_count=176,server_operations=0,prediction_authorized=False)
    save(dest/'transport_freeze_receipt_v1.json',receipt)
    print(json.dumps(dict(archive=ar,mapping=record(mpath),payload_files=4,new_directories=1)))


if __name__=='__main__':
    main()
