"""Freeze the exact remaining300 request after local CPU and read-only readiness."""
from pathlib import Path
import ast,hashlib,json
HERE=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(name,v):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
    q=load(HERE/'local_request_draft_v1.json')
    cpu=load(HERE/'CPU_validation_v1/receipt_v1.json')
    assert len(cpu['checks'])==6 and all(c['status']=='PASS' for c in cpu['checks']) and not cpu['CUDA_initialized']
    ready_path=HERE/'server_readonly_mt93wz_v1/remaining300_server_readiness_receipt_v1.json';ready=load(ready_path)
    assert ready['status']=='READONLY_REMAINING300_READINESS_PASS' and ready['reused_assets_hashed']==373
    assert ready['identity']==q['identity'] and ready['resources']==q['resources']
    assert ready['all303_new_file_targets_absent'] and ready['new_install_and_output_roots_absent']
    sources=[HERE/'sbc_remaining300_entry_v1.py',HERE/'bcsp_sbc_fc_capture_v3.py',HERE/'verify_remaining300_cpu_v1.py']
    for p in sources:ast.parse(p.read_bytes(),filename=str(p))
    worker,observer=sources[:2]
    for key,p in (('worker',worker),('capture',observer)):
        r=rec(p);assert r['bytes']==q['bindings'][key]['bytes'] and r['sha256']==q['bindings'][key]['sha256']
    # Exact source-level budget and gate identities, independent of fixture execution.
    s=worker.read_text()
    assert 'verify_replay=False' in s and "counts['full_forward']<300" in s
    assert "sample(peak)" in s and 'torch_peak_allocated_bytes=peak' in s
    assert 'joint>=252' in s and '>=50' in s and 'v>=45' in s
    tree=ast.parse(s)
    assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('backward','step') for n in ast.walk(tree))
    old=load(HERE.parent/'p0b_pilot15_preparation_v1/constructor_request_v2/SBC_P0b_pilot15_execution_request_mt93wz_v2.json')
    assert q['parent']==old['parent'] and q['checkpoint']==old['checkpoint'] and q['resources']==old['resources'] and q['identity']==old['identity']
    assert len(q['cases'])==300 and len(q['pilot']['caches'])==15
    assert not set(q['pilot']['case_ids'])&{r['case_id'] for r in q['cases']}
    q['status']='AWAITING_EXPLICIT_USER_AUTHORIZATION';q['execution_authorized']=False
    q['evidence']['server_readiness']=rec(ready_path)
    q['evidence']['readiness_assets_manifest']=rec(HERE/'server_readonly_mt93wz_v1/reused_assets_to_bind_v1.json')
    q['evidence']['new300_data_labels']=rec(HERE/'new300_local_source_manifest_v1.json')
    q['numerical_contract_notes']={
      'distance_backend':'unchanged original FP32 cdist**2/min/sqrt; same physical1–3mm band and original statistics',
      'pilot_disclosure':'Prior15 had FP64 independent geometric count differences of1 E row in7 cases; gates unchanged. Preserve raw FP32 contract and do not silently change backend or thresholds.',
      'peak_recording':'Persist actual PyTorch peak numeric values before/after each new case and in completion; preserve20GiB guard.',
      'reuse':'Hash-check old15 caches/completion before and after; do not re-forward or overwrite them.'}
    name='SBC_P0c_remaining300_execution_request_mt93wz_v1.json'
    save(name,q);request=rec(HERE/name);assert request['bytes']<=2097152
    labels=load(HERE/'new300_local_source_manifest_v1.json')['cases']
    newfiles=[dict(local=rec(worker),target=q['bindings']['worker']['path']),
              dict(local=rec(observer),target=q['bindings']['capture']['path'])]
    for local,row in zip(labels,q['cases']):
        assert local['case_id']==row['case_id'];r=local['labels']
        assert rec(Path(r['path']))==r and r['sha256']==row['labels']['sha256']
        newfiles.append(dict(local=r,target=row['labels']['path']))
    newfiles.append(dict(local=request,target=q['control_paths'][0]))
    assert len(newfiles)==303 and len({r['target'] for r in newfiles})==303
    save('minimal_payload_sources_v1.json',dict(status='SOURCE_LIST_ONLY_NOT_TRANSPORT',request_sha256=request['sha256'],
        files=newfiles,new_directories=[q['install_root'],q['install_root']+'/labels'],
        reused_assets_manifest=rec(HERE/'server_readonly_mt93wz_v1/reused_assets_to_bind_v1.json'),
        reused_asset_count=373,checkpoint_or_input_repackaging=False,pilot_cache_copying=False))
    save('local_implementation_and_request_review_v1.json',dict(status='LOCAL_CPU_AND_READINESS_PASS_REQUEST_FROZEN_NOT_EXECUTED',
        review_type='Bounded local review, not independent peer review',
        request=request,source_bindings=[rec(p) for p in sources],CPU_checks='6/6',
        readonly_server_asset_matches=373,new_file_targets_absent=303,
        old15_reused=True,new_full_forwards=300,new_native_FC_calls=300,new_extra_FC_replays=0,
        total_with_pilot=q['total_with_verified_pilot'],
        scientific_formula_gate_resource_mother_and_constructor_unchanged=True,
        new_artifacts='worker and observer isolated additions; request and300 labels to new install root; fresh controls/output',
        no_new_parameter_or_loss=True,peak_numeric_logging_added=True,
        whole315_gate='same-case E/J row/fraction/parent support plusTV>=0.10; joint>=252, >=50 sources with>=3/5, each type>=45/63',
        CPU_limit='Artificial CPU complete300 dispatch and real FC observer count check; not300 real forwards or scientific support.',
        server_writes=0,real_new_model_forwards=0,GPU_calls=0,training_authorized=False,
        next='Freeze minimal transport and no-overwrite mapping; installation/execution separately authorized.'))
    save('request_preparation_evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(HERE.iterdir()) if p.is_file()],self_included=False))
    print(json.dumps(dict(status='REMAINING300_REQUEST_FROZEN_AWAITING_AUTHORIZATION',request_sha256=request['sha256'],request_bytes=request['bytes'],
        new_full_forward=300,new_extra_FC_replay=0,reused15=True,new_install_files=303,server_writes=0)))
if __name__=='__main__':main()
