"""Freeze and read back the two-file supplemental v6 package locally."""
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile


BASE = Path(__file__).resolve().parents[1] / (
    'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
)
REV = BASE / 'checkpoint_readback_revision_v6'
PENDING = REV / 'pending_request_v6'
DEST = REV / 'transport_o1g2ql_v6'
REQUEST_HASH = 'd529bcf0df883896f815b36c15c155832b9df736079906212b017c18d531dafc'
STEM = 'NCP_R_C_FC780_checkpointreadback_o1g2ql'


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
    p3_path = PENDING / 'P3_R_C_checkpoint_readback_v6_receipt.json'
    source_path = PENDING / 'future_payload_sources_v6.json'
    p3 = json.loads(p3_path.read_bytes())
    index = json.loads(source_path.read_bytes())
    assert p3['status'] == 'P3_PASS_CHECKPOINT_READBACK_REQUEST_FROZEN'
    request_raw = exact(p3['request'])
    worker_raw = exact(p3['worker'])
    assert digest(request_raw) == REQUEST_HASH
    cpu = json.loads(exact(p3['CPU']))
    assert cpu['status'] == 'PASS' and all(row['passed'] for row in cpu['results'])
    assert len(cpu['results']) == 2 and cpu['GPU_calls'] == cpu['training_steps'] == 0
    assert cpu['worker'] == p3['worker']
    failure = json.loads(exact(p3['failure_audit']))
    assert [failure['request_sha256'], failure['request_reusable']] == [
        '118f8a9c8406e09b6f17ce73913c11d88da85f89f45d21d5a919ade64ca22dbc', False]
    q = json.loads(request_raw)
    assert q['revision']['version'] == 6 and not q['execution_authorized']
    root = PurePosixPath(index['existing_install_root'])
    assert str(root) == q['install_root'] and root.is_absolute()
    assert index['files_count'] == len(index['files']) == 2 and not index['new_directories']
    frozen = {p3[k]['path']: (p3[k], raw) for k, raw in (
        ('request', request_raw), ('worker', worker_raw))}
    targets = {p3['request']['path']: q['control_paths'][0],
               p3['worker']['path']: q['bindings']['worker']['path']}
    members = {}
    for item in index['files']:
        binding, raw = frozen[item['local']]
        assert item['remote'] == targets[item['local']]
        assert (item['bytes'], item['sha256']) == (binding['bytes'], binding['sha256'])
        target = PurePosixPath(item['remote'])
        assert target.parent == root and target.name == Path(item['local']).name
        assert target.name not in members
        members[target.name] = (item, raw)
    reuse = {row['path']: row for row in q['reused_assets']}
    assert q['reused_assets'] == index['reused_assets']
    assert len(reuse) == len(q['reused_assets']) == index['reused_asset_count'] == 1314
    assert set(targets.values()).isdisjoint(reuse)
    expected_before = sorted(PurePosixPath(p).name for p in reuse
                             if PurePosixPath(p).parent == root)
    assert expected_before == index['expected_existing_root_members'] and len(expected_before) == 11
    assert index['paths_must_remain_absent'] == [
        q['bindings']['worker']['path'], *q['control_paths'], q['output']]
    assert q['checkpoint_readback_paths'] == [
        q['output']+'/initial-FC-state.pth', q['output']+'/ckpt-last.pth']
    assert q['checkpoint_readback_paths'] == p3['checkpoint_readback_paths']
    for row in [*q['bindings'].values(), *q['parent']['provider'], *q['dependency_metadata']]:
        expected = (q['bindings']['worker'] if row['path'] == targets[p3['worker']['path']]
                    else reuse[row['path']])
        assert (row['bytes'], row['sha256']) == (expected['bytes'], expected['sha256']), row['path']

    DEST.mkdir(exist_ok=False)
    archive = DEST / (STEM + '_transport_v6.tar.gz')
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
        assert len(entries) == 2 and sorted(entry.name for entry in entries) == sorted(members)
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
    inventory = dict(schema='NCP-R-C-checkpointreadback-exact2-members-v6',
                     request_sha256=REQUEST_HASH, archive_name=archive.name,
                     archive_bytes=ar['bytes'], archive_sha256=ar['sha256'],
                     regular_members=2, directory_members=0, link_members=0,
                     unpacked_bytes=payload_bytes,
                     members=[{k: r[k] for k in ('member', 'bytes', 'sha256')} for r in files])
    write_json(sidecars['.members.json'], inventory)
    upload_files = [dict(rec, path='/home/jovyan/'+Path(rec['path']).name)
                    for rec in [ar, *(record(p) for p in sidecars.values())]]
    mapping = dict(
        schema='NCP-R-C-checkpointreadback-exact2-exclusive-install-v6',
        status='LOCAL_TRANSPORT_FROZEN_INSTALL_EXECUTION_SEPARATE',
        request_sha256=REQUEST_HASH,
        superseded_consumed_v5_request_sha256=q['revision']['supersedes_request_sha256'],
        all_prior_requests_must_not_execute=True,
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
            'Revalidate four uploaded files and exact two regular archive members by SHA256.',
            'Revalidate frozen Python and device identity, idle GPU and memory, disk and time budget.',
            'Rehash all 1314 reused assets and verify the exact 11-file installation root.',
            'Verify safe existing writable parents and absence of both install targets and all v6 execution paths.',
        ],
        install_policy=dict(files=2, new_directories=0, file_mode='0644',
                            separate_authorization_required=True, overwrite=False,
                            automatic_retry=False, automatic_rollback=False, stop_on_any_error=True,
                            leave_partial_state_for_readonly_audit=True, run_tests=False,
                            run_CUDA=False, run_training=False, create_authorization=False,
                            create_runtime=False),
        execution_separate_authorization_required=True,
        post_installation='Independent read-only freeze audit of the exact 13-file root.',
        training_counts_if_later_authorized=q['counts'],
        checkpoint_readback_paths=q['checkpoint_readback_paths'],
        evidence=dict(request=p3['request'], worker=p3['worker'], CPU=p3['CPU'],
                      failure_audit=p3['failure_audit'], P3=record(p3_path),
                      source_index=record(source_path)))
    mapping_path = DEST / (STEM + '_install_mapping_v6.json')
    write_json(mapping_path, mapping)
    assert json.loads(mapping_path.read_bytes()) == mapping
    assert json.loads(sidecars['.members.json'].read_bytes()) == inventory
    assert sidecars['.sha256'].read_text().split() == [ar['sha256'], archive.name]
    assert int(sidecars['.size'].read_text()) == ar['bytes']
    assert exact(p3['request']) == request_raw and exact(p3['worker']) == worker_raw
    receipt = dict(status='PASS_LOCAL_EXACT2_V6_TRANSPORT_AND_MAPPING', archive=ar,
                   checksum=record(sidecars['.sha256']), sizefile=record(sidecars['.size']),
                   members=record(sidecars['.members.json']), mapping=record(mapping_path),
                   request=p3['request'], worker=p3['worker'], payload_files=2,
                   new_directories=0, reused_asset_count=len(reuse),
                   server_operations=0, uploaded=False, installed=False, training_steps=0)
    write_json(DEST/'transport_freeze_receipt_v6.json', receipt)
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
