"""Verify both production checkpoint callbacks under the real audit hook, then freeze v6."""
import ast
import copy
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import random
import subprocess
import sys
import tempfile


BASE = Path(__file__).resolve().parents[1] / (
    'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
)
V5 = BASE / 'metadata_binding_revision_v5'
OUT = BASE / 'checkpoint_readback_revision_v6'
NAMES = ('initial-FC-state.pth', 'ckpt-last.pth')
OLD_HASH = '118f8a9c8406e09b6f17ce73913c11d88da85f89f45d21d5a919ade64ca22dbc'
MARKER = b" def walk(x):"
INSERT = b""" checkpoint_reads=[str(out/name) for name in ('initial-FC-state.pth','ckpt-last.pth')]
 need(q['checkpoint_readback_paths']==checkpoint_reads,'exact checkpoint readback paths')
 reads.update(checkpoint_reads)
"""


def record(path):
    raw = path.read_bytes()
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def write_json(path, obj):
    with path.open('x', encoding='utf-8') as handle:
        json.dump(obj, handle, indent=2, ensure_ascii=False, allow_nan=False)


def deny(call, kind):
    try:
        call()
    except ValueError as exc:
        assert kind in str(exc), str(exc)
    else:
        raise AssertionError('Expected refusal: ' + kind)


def run_child(source, project, site, variant):
    sys.path.insert(0, site)
    import numpy as np
    import torch
    from types import SimpleNamespace
    from unittest.mock import patch

    raw = source.read_bytes()
    scope = {'__name__': 'ncp_checkpoint_fixture', '__file__': str(source)}
    exec(compile(raw, str(source), 'exec'), scope)
    run = next(node for node in ast.parse(raw).body
               if isinstance(node, ast.FunctionDef) and node.name == 'run')
    helpers = [node for node in run.body if isinstance(node, ast.FunctionDef)
               and node.name in ('checkpoint', 'save_initial', 'save_final')]
    assert [node.name for node in helpers] == ['checkpoint', 'save_initial', 'save_final']
    out = project / 'output'
    paths = [out / name for name in NAMES]
    unauthorized = out / 'other.pth'
    unauthorized.write_bytes(b'unbound fixture')
    q = dict(parent=dict(project=str(project)), control_paths=[],
             checkpoint_readback_paths=list(map(str, paths)), checkpoint={},
             request_sha256_runtime='a'*64, bindings=dict(reference_index=dict(sha256='b'*64)))
    tensor = torch.tensor([1.0, 2.0])
    model = SimpleNamespace(state_dict=lambda: {'FC': tensor})
    optimizer = SimpleNamespace(state_dict=lambda: {'state': {}})
    events = []
    scope.update(q=q, out=out, torch=torch, np=np, fc=SimpleNamespace(FC_SHAPES={'FC'}),
                 emit=events.append)
    exec(compile(ast.Module(body=helpers, type_ignores=[]), str(source), 'exec'), scope)
    if variant == 'v6':
        for invalid in ([str(paths[0])], [*map(str, paths), str(unauthorized)]):
            deny(lambda: scope['project_file_guard'](
                dict(q, checkpoint_readback_paths=invalid), out), 'exact checkpoint readback paths')
    sys.addaudithook(scope['project_file_guard'](q, out))
    with patch.object(torch.cuda, 'get_rng_state_all', return_value=[]):
        if variant == 'v5':
            deny(lambda: scope['save_initial'](model, optimizer, {}), 'unbound project read')
            deny(lambda: scope['save_final'](model, optimizer, {}, {}), 'unbound project read')
            assert all(path.is_file() for path in paths) and not events
            print(json.dumps(dict(case='v5_both_post_save_reads_denied', passed=True)))
            return
        scope['save_initial'](model, optimizer, {})
        assert len(events) == 1 and events[0]['event'] == 'initial_checkpoint'
        final = scope['save_final'](model, optimizer, {'optimizer_step': 780}, {})
        for path, reported in zip(paths, [events[0]['record'], final]):
            actual = path.read_bytes()
            assert reported == dict(file=path.name, bytes=len(actual),
                                    sha256=hashlib.sha256(actual).hexdigest())
        try:
            scope['save_initial'](model, optimizer, {})
        except FileExistsError:
            pass
        else:
            raise AssertionError('duplicate checkpoint write succeeded')
        assert len(events) == 1 and record(paths[0])['sha256'] == events[0]['record']['sha256']
    deny(unauthorized.read_bytes, 'unbound project read')
    deny(lambda: unauthorized.write_bytes(b'no'), 'unbound training write')
    deny(lambda: (out/'failure.json').read_bytes(), 'unbound project read')
    assert not torch.cuda.is_initialized()
    print(json.dumps(dict(case='v6_real_save_read_hash_both', passed=True, checkpoints=2,
                          exact_path_validation=True, duplicate_write_denied=True,
                          unrelated_reads_writes_denied=True, CUDA_initialized=False)))


def main():
    old_path = V5/'pending_request_v5/NCP_R_C_FC780_execution_request_v5.json'
    assert record(old_path)['sha256'] == OLD_HASH
    old = json.loads(old_path.read_bytes())
    audit_dir = V5/'post_training_failure_checkpoint_audit_v5'
    audit_path = audit_dir/'formal_receipt_v5.json'
    audit = json.loads(audit_path.read_bytes())
    controls = json.loads((audit_dir/'controls_and_process_receipt.json').read_bytes())
    assert audit['status'] == 'PASS_FORMAL_V5_FAILURE_FREEZE_AND_BOTH_CHECKPOINT_IO_CONTRACT_REVIEW'
    assert audit['request_sha256'] == OLD_HASH and not any(audit['counts'].values())
    assert len(controls['installed']) == 11
    prior_worker = BASE/'source_only_revision_v3/ncp_R_C_training_entry_v3.py'
    raw = prior_worker.read_bytes()
    assert record(prior_worker)['sha256'] == old['bindings']['worker']['sha256']
    assert raw.count(MARKER) == 1
    insertion = INSERT.replace(b'\n', b'\r\n') if b'\r\n' in raw else INSERT
    revised = raw.replace(MARKER, insertion + MARKER)
    assert revised.replace(insertion, b'', 1) == raw
    ast.parse(revised)
    OUT.mkdir(exist_ok=False)
    worker = OUT/'ncp_R_C_training_entry_v6.py'
    worker.write_bytes(revised)

    import sysconfig
    site = sysconfig.get_path('purelib')
    results = []
    with tempfile.TemporaryDirectory(prefix='ncp_checkpoint_CPU_') as temp:
        for variant, source in [('v5', prior_worker), ('v6', worker)]:
            project = Path(temp).resolve()/variant
            (project/'output').mkdir(parents=True)
            env = dict(os.environ, CUDA_VISIBLE_DEVICES='')
            run = subprocess.run(
                [sys.executable, '-I', '-S', '-B', __file__, '--child',
                 str(source), str(project), site, variant],
                env=env, capture_output=True, text=True, timeout=60)
            (OUT/(variant+'_CPU_stdout.txt')).write_text(run.stdout, encoding='utf-8')
            (OUT/(variant+'_CPU_stderr.txt')).write_text(run.stderr, encoding='utf-8')
            assert run.returncode == 0, run.stderr
            results.append(json.loads(run.stdout))
    cpu = OUT/'CPU_checkpoint_readback_receipt_v6.json'
    write_json(cpu, dict(status='PASS', results=results, worker=record(worker),
                         guard='actual sys.addaudithook', serialization='actual CPU torch.save',
                         callback_scope='unchanged production nested functions extracted from AST',
                         simulated_fields=['CUDA RNG list', 'model/optimizer state', 'final step counts'],
                         GPU_calls=0, training_steps=0))

    q = copy.deepcopy(old)
    root = q['install_root']
    q['output'] = str(PurePosixPath(old['output']).with_name(
        'NCP_R_C_FC780_checkpointreadback_o1g2ql_20261130_v6'))
    q['checkpoint_readback_paths'] = [q['output']+'/'+name for name in NAMES]
    q['control_paths'] = [root+'/'+name for name in (
        'NCP_R_C_FC780_execution_request_v6.json',
        'R_C_authorization_once_v6.json', 'R_C_runtime_once_v6.json')]
    for key in ('TMPDIR', 'XDG_CACHE_HOME', 'MPLCONFIGDIR', 'TRITON_CACHE_DIR', 'HF_HOME'):
        q['parent']['environment'][key] = q['output']+'/'+key
    worker_record = dict(record(worker), path=root+'/'+worker.name)
    q['bindings']['worker'] = worker_record
    reuse = {rec['path']: rec for rec in old['reused_assets']}
    for item in controls['installed'] + audit['artifacts']:
        binding = {key:item[key] for key in ('path', 'bytes', 'sha256')}
        assert reuse.get(item['path'], binding) == binding
        reuse[item['path']] = binding
    q['reused_assets'] = list(reuse.values())
    assert len(reuse) == 1314 and worker_record['path'] not in reuse
    q['evidence'].update(v5_checkpoint_failure_audit=record(audit_path),
                         CPU_checkpoint_readback_v6=record(cpu))
    q['revision'] = dict(version=6, supersedes_request_sha256=OLD_HASH,
                         all_prior_requests_must_not_execute=True,
                         scope='Exact readback for the two new checkpoint paths only',
                         project_cache_permission_expansion=False)
    q['readiness'].update(status='LOCAL_CPU_PASS_PENDING_INSTALL_AND_EXECUTION_AUTHORIZATION',
                          reused_assets_to_rehash=len(reuse),
                          new_request_control_output_paths_require_fresh_absence_check=q['control_paths']+[q['output']],
                          new_worker_path_requires_absence_before_install=worker_record['path'])
    q['qualification'] = 'Both real checkpoint callbacks and SHA256 readback passed under the v6 guard in CPU subprocesses. Full model startup and training not executed.'
    unchanged = set(old) - {'output','control_paths','parent','bindings','reused_assets',
                            'evidence','revision','readiness','qualification'}
    assert all(q[key] == old[key] for key in unchanged)
    assert dict(q['bindings'], worker=old['bindings']['worker']) == old['bindings']
    assert dict(q['parent'], environment=old['parent']['environment']) == old['parent']
    assert not q['execution_authorized']
    pending = OUT/'pending_request_v6'
    pending.mkdir()
    request = pending/'NCP_R_C_FC780_execution_request_v6.json'
    write_json(request, q)
    assets = [dict(local=str(worker), remote=worker_record['path'], **{
        key:worker_record[key] for key in ('bytes','sha256')}),
        dict(local=str(request), remote=q['control_paths'][0], bytes=request.stat().st_size,
             sha256=record(request)['sha256'])]
    write_json(pending/'future_payload_sources_v6.json', dict(
        files=assets, files_count=2, new_directories=[], existing_install_root=root,
        reused_assets=q['reused_assets'], reused_asset_count=len(reuse),
        expected_existing_root_members=sorted(PurePosixPath(item['path']).name
                                              for item in controls['installed']),
        paths_must_remain_absent=[worker_record['path'], *q['control_paths'], q['output']],
        installation_authorized=False, training_authorized=False))
    receipt = dict(status='P3_PASS_CHECKPOINT_READBACK_REQUEST_FROZEN', request=record(request),
                   CPU=record(cpu), failure_audit=record(audit_path), worker=record(worker),
                   checkpoint_readback_paths=q['checkpoint_readback_paths'],
                   reused_assets=len(reuse), payload_files=2, server_operations=0)
    write_json(pending/'P3_R_C_checkpoint_readback_v6_receipt.json', receipt)
    print(json.dumps(receipt))


if __name__ == '__main__':
    if len(sys.argv) > 1:
        source, project, site, variant = sys.argv[2:]
        run_child(Path(source), Path(project), site, variant)
    else:
        main()
