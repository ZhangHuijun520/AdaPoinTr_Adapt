"""Freeze and read back the three-file T_D package locally."""
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile


BASE = Path(__file__).resolve().parents[1] / 'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1'
REV = BASE / 't_d_pair_preparation_v1'
PENDING = REV / 'pending_request_v1'
DEST = REV / 'transport_o1g2ql_v1'
REQUEST_HASH = 'ddfa792e63f65f800904c4ec40c05002d4791c4ca048d8cb7b6375a9036135d1'
STEM = 'NCP_T_D_FC780_o1g2ql'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def record(path):
    raw = path.read_bytes()
    return dict(path=str(path), bytes=len(raw), sha256=digest(raw))


def exact(binding):
    path = Path(binding['path'])
    assert path.is_absolute() and path.is_file() and not any(
        part.is_symlink() for part in (path, *path.parents))
    raw = path.read_bytes()
    assert (len(raw), digest(raw)) == (binding['bytes'], binding['sha256']), path
    return raw


def write_json(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')


def main():
    p3_path = PENDING / 'P3_T_D_receipt_v1.json'
    source_path = PENDING / 'future_payload_sources_v1.json'
    p3 = json.loads(p3_path.read_bytes())
    index = json.loads(source_path.read_bytes())
    assert p3['status'] == 'PASS_P3_T_D_PENDING_AUTHORIZATION'
    request_raw = exact(p3['request'])
    assert digest(request_raw) == REQUEST_HASH
    q = json.loads(request_raw)
    assert q['revision']['version'] == 1 and q['arm'] == 'T' and q['fold'] == 'D'
    assert not q['execution_authorized'] and q['counts']['optimizer_step'] == 780
    cpu = json.loads(exact(p3['CPU']))
    assert cpu['status'] == 'PASS' and cpu['checkpoint_readbacks'] == 2
    assert cpu['positive_keep_gradient'] and cpu['mismatched_reference_order_rejected']
    assert cpu['positive_band_gradient'] and cpu['exact_joint_objective']
    assert cpu['fold_D_EJ_masks_exact_2_3_mm']
    assert cpu['real_GPU_calls'] == cpu['real_training_steps'] == 0
    assert cpu['worker_sha256'] == q['bindings']['worker']['sha256']
    ready = json.loads(exact(p3['readiness']))
    assert ready['remote_writes'] == 0 and all(ready['checks'].values())
    pair_raw = exact(p3['K_D_freeze'])
    pair = json.loads(pair_raw)
    assert pair['status'] == 'PASS_FORMAL_NCP_K_D_POST_TRAINING_FREEZE'
    assert pair['request_sha256'] == q['revision']['paired_K_D_request_sha256']
    worker = record(REV / 'ncp_T_D_training_entry_v1.py')
    worker_raw = exact(worker)
    for key, item in [('K_D_freeze', p3['K_D_freeze']), ('worker', worker)]:
        assert (q['bindings'][key]['bytes'], q['bindings'][key]['sha256']) == (item['bytes'], item['sha256'])
    root = PurePosixPath(index['existing_install_root'])
    assert str(root) == q['install_root'] and root.is_absolute()
    assert index['files_count'] == len(index['files']) == 3 and not index['new_directories']
    frozen = {r['path']: (r, raw) for r, raw in (
        (p3['request'], request_raw), (worker, worker_raw), (p3['K_D_freeze'], pair_raw))}
    targets = {p3['request']['path']: q['control_paths'][0],
               worker['path']: q['bindings']['worker']['path'],
               p3['K_D_freeze']['path']: q['bindings']['K_D_freeze']['path']}
    members = {}
    for item in index['files']:
        binding, raw = frozen[item['local']]
        assert item['remote'] == targets[item['local']]
        assert (item['bytes'], item['sha256']) == (binding['bytes'], binding['sha256'])
        target = PurePosixPath(item['remote'])
        assert target.parent == root
        assert target.name not in members
        members[target.name] = (item, raw)
    reuse = {row['path']: row for row in q['reused_assets']}
    assert q['reused_assets'] == index['reused_assets']
    observed = json.loads(exact(p3['reused_asset_rehash']))
    assert observed['status']=='PASS_TD_REUSE_1346' and observed['remote_writes']==0 and observed['files']==1346
    assert observed['verified_index_sha256']==digest(json.dumps(
        sorted((r['path'],r['bytes'],r['sha256']) for r in q['reused_assets']),separators=(',',':')).encode())
    assert q['evidence']['T_D_reused_assets']==p3['reused_asset_rehash']
    assert len(reuse) == len(q['reused_assets']) == index['reused_asset_count'] == 1346
    prior = {}
    for arm in ('R_D', 'S_D'):
        key = arm+'_freeze'
        binding = q['bindings'][key]
        raw = exact(p3[key])
        assert binding == reuse[binding['path']] and binding['path'] not in targets.values()
        assert (len(raw), digest(raw)) == (binding['bytes'], binding['sha256'])
        prior_doc=json.loads(raw)
        assert prior_doc['status']=='PASS_FORMAL_NCP_'+arm+'_POST_TRAINING_FREEZE'
        assert prior_doc['request_sha256']==q['revision']['paired_'+arm+'_request_sha256']
        assert PurePosixPath(binding['path']).parent==root
        assert pair['results'][arm+'_pair']['prior_request_sha256'] == q['revision']['paired_'+arm+'_request_sha256']
        prior[arm] = binding
    assert set(targets.values()).isdisjoint(reuse)
    assert not index['installation_authorized'] and not index['training_authorized']
    expected_before = sorted(PurePosixPath(p).name for p in reuse
                             if PurePosixPath(p).parent == root)
    assert expected_before == index['expected_existing_root_members'] and len(expected_before) == 20
    assert index['paths_must_remain_absent'] == [
        q['bindings']['worker']['path'], q['bindings']['K_D_freeze']['path'], *q['control_paths'], q['output']]
    assert q['checkpoint_readback_paths'] == [
        q['output']+'/initial-FC-state.pth', q['output']+'/ckpt-last.pth']
    for row in [*q['bindings'].values(), *q['parent']['provider'], *q['dependency_metadata']]:
        member = PurePosixPath(row['path']).name
        expected = members[member][0] if row['path'] in targets.values() else reuse[row['path']]
        assert (row['bytes'], row['sha256']) == (expected['bytes'], expected['sha256']), row['path']

    DEST.mkdir(exist_ok=False)
    archive = DEST / (STEM + '_transport_v1.tar.gz')
    with archive.open('xb') as handle:
        with gzip.GzipFile(filename='', fileobj=handle, mode='wb', mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.USTAR_FORMAT) as tar:
                for name, (item, raw) in sorted(members.items()):
                    info = tarfile.TarInfo(name)
                    info.size = item['bytes']
                    info.mode = 0o644
                    tar.addfile(info, io.BytesIO(raw))
    files = []
    with tarfile.open(archive, 'r:gz') as tar:
        entries = tar.getmembers()
        assert len(entries) == 3 and sorted(entry.name for entry in entries) == sorted(members)
        for entry in entries:
            item, raw = members[entry.name]
            assert entry.isreg() and not entry.pax_headers and entry.mode == 0o644
            assert entry.size == item['bytes'] and tar.extractfile(entry).read() == raw
            files.append(dict(member=entry.name, target=item['remote'],
                              bytes=entry.size, sha256=item['sha256']))
    payload_bytes = sum(row['bytes'] for row in files)
    ar = record(archive)
    sidecars = {suffix: archive.with_name(archive.name+suffix)
                for suffix in ('.sha256', '.size', '.members.json')}
    with sidecars['.sha256'].open('x', encoding='ascii', newline='\n') as handle:
        handle.write(ar['sha256']+'  '+archive.name+'\n')
    with sidecars['.size'].open('x', encoding='ascii', newline='\n') as handle:
        handle.write(str(ar['bytes'])+'\n')
    inventory = dict(schema='NCP-T-D-FC780-exact3-members-v1',
                     request_sha256=REQUEST_HASH, archive_name=archive.name,
                     archive_bytes=ar['bytes'], archive_sha256=ar['sha256'],
                     regular_members=3, directory_members=0, link_members=0,
                     unpacked_bytes=payload_bytes,
                     members=[{k: r[k] for k in ('member', 'bytes', 'sha256')} for r in files])
    write_json(sidecars['.members.json'], inventory)
    upload_files = [dict(rec, path='/home/jovyan/'+Path(rec['path']).name)
                    for rec in [ar, *(record(p) for p in sidecars.values())]]
    mapping = dict(
        schema='NCP-T-D-FC780-exact3-exclusive-install-v1',
        status='LOCAL_TRANSPORT_FROZEN_INSTALL_EXECUTION_SEPARATE',
        request_sha256=REQUEST_HASH,
        paired_completed_K_D_request_sha256=pair['request_sha256'],
        paired_completed_R_D_request_sha256=q['revision']['paired_R_D_request_sha256'],
        reused_R_D_freeze=prior['R_D'], reused_S_D_freeze=prior['S_D'],
        paired_completed_S_D_request_sha256=q['revision']['paired_S_D_request_sha256'],
        identity=q['identity'], resources=q['resources'],
        upload=upload_files[0], upload_files=upload_files,
        upload_checksum_path=upload_files[1]['path'], upload_size_path=upload_files[2]['path'],
        upload_members=upload_files[3],
        existing_install_root=str(root), directories_to_create=[], files=files,
        reused_assets=q['reused_assets'], reused_asset_count=len(reuse),
        expected_existing_root_members=expected_before,
        expected_root_members_after_install=sorted(expected_before+list(members)),
        paths_must_remain_absent=index['paths_must_remain_absent'],
        minimum_free_before_install_bytes=q['readiness']['required_group_free_bytes']+payload_bytes,
        pre_write_conditions=[
            'Revalidate four uploaded files and exact three regular archive members by SHA256.',
            'Revalidate frozen Python and device identity, idle GPU and memory, disk and time budget.',
            'Rehash all 1346 reused assets and verify the exact 20-file installation root.',
            'Verify safe existing writable parents and absence of all three install targets and all T_D execution paths.',
        ],
        install_policy=dict(files=3, new_directories=0, file_mode='0644',
                            separate_authorization_required=True, overwrite=False,
                            automatic_retry=False, automatic_rollback=False, stop_on_any_error=True,
                            leave_partial_state_for_readonly_audit=True, run_tests=False,
                            run_CUDA=False, run_training=False, create_authorization=False,
                            create_runtime=False),
        execution_separate_authorization_required=True,
        post_installation='Independent read-only freeze audit of the exact 23-file root.',
        training_counts_if_later_authorized=q['counts'],
        checkpoint_readback_paths=q['checkpoint_readback_paths'],
        evidence=dict(request=p3['request'], worker=worker, CPU=p3['CPU'],
                      K_D_freeze=p3['K_D_freeze'], R_D_freeze=p3['R_D_freeze'], S_D_freeze=p3['S_D_freeze'], readiness=p3['readiness'], P3=record(p3_path),
                      source_index=record(source_path), reused_asset_rehash=p3['reused_asset_rehash']))
    mapping_path = DEST / (STEM + '_install_mapping_v1.json')
    write_json(mapping_path, mapping)
    assert json.loads(mapping_path.read_bytes()) == mapping
    assert json.loads(sidecars['.members.json'].read_bytes()) == inventory
    assert sidecars['.sha256'].read_text().split() == [ar['sha256'], archive.name]
    assert int(sidecars['.size'].read_text()) == ar['bytes']
    assert exact(p3['request']) == request_raw and exact(worker) == worker_raw and exact(p3['K_D_freeze']) == pair_raw
    receipt = dict(status='PASS_LOCAL_EXACT3_T_D_TRANSPORT_AND_MAPPING', archive=ar,
                   checksum=record(sidecars['.sha256']), sizefile=record(sidecars['.size']),
                   members=record(sidecars['.members.json']), mapping=record(mapping_path),
                   request=p3['request'], worker=worker, K_D_freeze=p3['K_D_freeze'], payload_files=3,
                   new_directories=0, reused_asset_count=len(reuse),
                   server_operations=0, uploaded=False, installed=False, training_steps=0)
    write_json(DEST/'transport_freeze_receipt_v1.json', receipt)
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
