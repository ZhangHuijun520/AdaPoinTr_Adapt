"""Bind tested P1 sources to completed read-only readiness; no remote action."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
    with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
    q=load(HERE/'local_candidate_v1.json');cpu=load(HERE/'CPU_validation_v3/receipt_v1.json');launch=load(HERE/'CPU_launch_contract_v1/receipt_v1.json')
    ready=load(HERE/'server_readonly_mt93wz_v1/readiness_receipt_v1.json')
    assert cpu['status']=='ARTIFICIAL_CPU_CONTRACT_PASS_NOT_CUDA_OR_SCIENCE_PASS' and len(cpu['checks'])==7 and all(r['status']=='PASS' for r in cpu['checks'])
    assert launch['status']=='CPU_SHORT_ENTRY_AND_LAUNCH_CONTRACT_PASS' and len(launch['checks'])==4
    for n,h in cpu['source_sha256'].items():assert rec(HERE/n)['sha256']==h
    for r in launch['sources']:assert rec(Path(r['path']))==r
    assert ready['status']=='READONLY_P1_READINESS_PASS' and ready['identity']==q['identity'] and ready['reused_assets_hashed']==len(q['reused_assets'])==215
    observed=[]
    for p in sorted((HERE/'server_readonly_mt93wz_v1').glob('asset_hash_batch_*.json')):observed.extend(load(p))
    assert [{k:r[k] for k in ('path','bytes','sha256')} for r in observed]==q['reused_assets']
    assert all(r['actual_sha256']==r['sha256'] for r in observed)
    sources=load(HERE/'minimal_future_payload_sources_v1.json')
    for k,r in sources.items():
        fresh=rec(Path(r['path']));sources[k]=fresh;q['bindings'][k].update(bytes=fresh['bytes'],sha256=fresh['sha256'])
    q['parent']['environment']['CUDA_VISIBLE_DEVICES']=q['identity']['gpu_uuid']
    envroots=dict(TMPDIR='TMPDIR',XDG_CACHE_HOME='XDG_CACHE_HOME',MPLCONFIGDIR='MPLCONFIGDIR',TRITON_CACHE_DIR='TRITON_CACHE_DIR',HF_HOME='HF_HOME')
    for k,n in envroots.items():q['parent']['environment'][k]=q['output']+'/'+n
    q.update(status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False)
    prep=load(HERE/'SBC_P1_calibration_preparation_request_v1.json')
    q['protocol']={k:prep[k] for k in ('loss_contract','calibration','resource_and_timing')}
    q['protocol']['nonbyte_Q_training_sample_geometry_gate']=dict(distance_mm_abs_max=1e-4,coverage_pp_abs_max=1e-4,far20_pp_abs_max=1e-4,
        thresholds_mm=[1,2,3],reference='same frozen training GT and E/J labels; never official performance')
    q['evidence'].update(CPU=rec(HERE/'CPU_validation_v3/receipt_v1.json'),CPU_short_launch=rec(HERE/'CPU_launch_contract_v1/receipt_v1.json'),
        current_readiness=rec(HERE/'server_readonly_mt93wz_v1/readiness_receipt_v1.json'),preparation_lock=rec(HERE/'SBC_P1_calibration_preparation_request_v1.json'))
    review=dict(status='P3_LOCAL_IMPLEMENTATION_REVIEW_PASS_PENDING_REAL_CUDA',
        scope='Dedicated P1 short entry, counted graph, frozen calibration/timing and current device binding only',
        source_bindings={k:v for k,v in q['bindings'].items()},CPU=q['evidence']['CPU'],CPU_short_launch=q['evidence']['CPU_short_launch'],
        current_readiness=q['evidence']['current_readiness'],
        checks=dict(actual_native_FC_shape_and_442976_boundary=True,actual_original_get_loss_numeric_and_gradient_checked=True,
            actual_FC_complete_artificial_schedule_checked=True,exact20_full35_extraFC23_autograd28_backward0step=True,
            original_Q_constant_retained=True,FC_and_P_gradients_same_autograd_call=True,duplicate_dense_pairwise_references_released=True,
            coefficient_formula_and_five_batches_unchanged=True,arm_specific_actual_auxiliary_timing=True,
            full_state_buffer_mode_RNG_and_grad_flag_restoration=True,no_optimizer_instantiation=True,
            authorization_and_real_launcher_path_checked=True,old_GPU_environment_not_reused=True,
            all215_reused_files_freshly_hashed=True,all_new_targets_absent=True,resources_unchanged=True),
        disclosures=['CPU complete scheduler uses artificial diagonal support distances for bounded memory; actual original Chamfer/get_loss equivalence is independently tested on small tensors.',
            'CPU execution does not construct the real full model, load a checkpoint, initialize CUDA or establish scientific efficacy.',
            'First CPU version failed an artificial point-count fixture; failure retained. Fixture corrected in v2; v3 adds GPU-selector and exact trainable-boundary regression.',
            'Twenty calibration autograd calls plus three same-graph numeric/repeat calls are explicitly budgeted as23; no additional FC forward is used for these three.',
            'Lambda remains unknown until the separately authorized real CUDA calibration.',
            'Readiness is a snapshot; installation and execution must each revalidate their applicable conditions.'],
        remote_writes=0,GPU_execution=0,training_started=False)
    save('P3_implementation_review_v1.json',review);q['evidence']['P3']=rec(HERE/'P3_implementation_review_v1.json')
    q['execution_policy']=dict(separate_install_authorization=True,separate_exact_request_execution_authorization=True,
        foreground_worker=True,maximum_attempts=1,automatic_retry=False,resume=False,stop_on_failure=True,
        controls_must_be_new=True,output_must_be_absent=True,training=False,development=False,BNCal=False)
    filename='SBC_P1_calibration_execution_request_mt93wz_v1.json';save(filename,q);request=rec(HERE/filename)
    save('final_future_payload_sources_v1.json',dict(sources=sources,request=request,server_install_files_total=7))
    save('final_request_freeze_receipt_v1.json',dict(status='FINAL_REQUEST_FROZEN_AWAITING_SEPARATE_AUTHORIZATION',request=request,
        counts=q['counts'],unique_training_cases=52,calibration_cases=40,calibration_batches=5,
        reused_assets_verified=215,CPU_checks=11,P3=rec(HERE/'P3_implementation_review_v1.json'),readiness=q['evidence']['current_readiness'],
        lambda_values=q['lambda_values'],remote_installations=0,real_GPU_calls=0,optimizer_steps=0,training_authorized=False))
    paths=[HERE/filename,HERE/'P3_implementation_review_v1.json',HERE/'final_request_freeze_receipt_v1.json',HERE/'final_future_payload_sources_v1.json']
    paths += [Path(r['path']) for r in sources.values()]
    paths += [HERE/'CPU_validation_v3/receipt_v1.json',HERE/'CPU_launch_contract_v1/receipt_v1.json',HERE/'server_readonly_mt93wz_v1/readiness_receipt_v1.json']
    save('final_evidence_sha256_index_v1.json',dict(files=[rec(p) for p in paths]))
    print(json.dumps(dict(status='FROZEN_NOT_EXECUTED',request_sha256=request['sha256'],bytes=request['bytes'],CPU_checks=11,reused_assets=215)))
if __name__=='__main__':main()
