"""Freeze P1 batches and static call ledger, not a GPU executable or authorization."""
from pathlib import Path
from collections import Counter
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'outputs/bcsp_sbc_20261128_v2'
OUT=BASE/'p1_calibration_preparation_v1'
def load(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def canonical_sha(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def save(name,v):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
    fullbase=BASE/'p0c_remaining300_preparation_v1'
    auditroot=fullbase/'post_collection_freeze_audit_v1'
    audit=load(auditroot/'formal_post_collection_freeze_receipt_v1.json')
    assert audit['status']=='FORMAL_READONLY_FULL315_COLLECTION_FREEZE_AUDIT_PASS'
    fullq=load(fullbase/'SBC_P0c_remaining300_execution_request_mt93wz_v1.json')
    full=load(auditroot/'downloaded/completion.json')
    assert full['request_sha256']=='ca4191b6b92910377b489bcc86f117fa7c5d8a972e8af1ce7c0e9ef46fac0ff7'
    assert full['counts']['full_forward']==300 and full['counts']['cache_FC_replay']==0
    assert full['total_with_pilot']==dict(full_forward=315,native_FC_calls=315,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0)
    pilotbase=BASE/'p0b_pilot15_preparation_v1/constructor_request_v2'
    pilotq=load(pilotbase/'SBC_P0b_pilot15_execution_request_mt93wz_v2.json')
    history=ROOT/'outputs/bcsp_ejtc_20261127_v2/p1_cuda_preparation_v1/local_preparation_v1.json'
    assert rec(history)['sha256']=='4025ee15e39232d1d52887c7a7f350797370e1ed7af6b04e30a61072fb7749df'
    # Batches existed before SBC and are reused verbatim, including within-batch order.
    batches=load(history)['batches'];ids=sum(batches,[])
    assert len(batches)==5 and all(len(b)==8 for b in batches) and len(ids)==len(set(ids))==40
    original={c['case_id']:c for c in load(BASE/'p0a_readonly_v1/D315_label_point_identity_readonly_v1.json')['files']}
    assert len({original[c]['source_id'] for c in ids})==40
    assert set(Counter(c.split('__')[2] for c in ids).values())=={8}
    assert set(ids)<=set(fullq['canonical_case_ids_315'])
    allq={c['case_id']:c for c in pilotq['cases']+fullq['cases']}
    records={c['case_id']:c for c in full['cases_full315']}
    assert set(records)==set(original)
    pilotids=set(fullq['pilot']['case_ids'])
    case_bindings=[]
    for cid in ids:
        qr=allq[cid];r=records[cid];local=original[cid]
        local_cache=(pilotbase/'post_collection_freeze_audit_v2/downloaded' if cid in pilotids else auditroot/'downloaded')/r['cache_file']
        assert rec(local_cache)['sha256']==r['cache_sha256']
        for k in ('point','labels'):assert rec(Path(local[k]['path']))==local[k]
        cache_root=pilotq['output'] if cid in pilotids else fullq['output']
        case_bindings.append(dict(case_id=cid,source_id=qr['source_id'],point=qr['point'],labels=qr['labels'],
            cache=dict(rec(local_cache),path=cache_root+'/'+r['cache_file']),
            target_sha256=qr['target_sha256'],labels_array_sha256=qr['labels_array_sha256'],
            partial_sha256=qr['partial_sha256'],center=qr['center'],scale=qr['scale'],
            local_point=local['point'],local_label=local['labels'],
            prior_frozen_joint_support=bool(r['metrics']['support_pass'] and r['metrics']['TV'] is not None and r['metrics']['TV']>=.1)))
    assert sum(c['prior_frozen_joint_support'] for c in case_bindings)>=32
    OUT.mkdir(exist_ok=False)
    focal=batches[0][:2]
    pilot15=fullq['pilot']['case_ids'];replay_batches=[pilot15[:8],pilot15[8:]+[pilot15[-1]]]
    assert list(map(len,replay_batches))==[8,8]
    batch_lock=dict(status='P1_BATCHES_FROZEN_NO_SELECTION_BY_SBC_METRICS',selection='Verbatim historical EJTC40 list and five mixed batch8 orders; no new filtering.',
        source=rec(history),batch_count=5,batch_size=8,case_count=40,source_count=40,
        type_counts=dict(Counter(c.split('__')[2] for c in ids)),batches=batches,batch_sha256=[canonical_sha(b) for b in batches],
        all_batches_sha256=canonical_sha(batches),fixed_two_training_inputs=focal,
        fixed_two_selection='First two IDs in historical first calibration batch, no score-based selection.',
        B8_replay_batches=replay_batches,B8_replay_padding='Second batch repeats the fifteenth pilot case only for replay equivalence, never calibration/training.',
        cases=case_bindings,joint_support_in_prior_full315=sum(c['prior_frozen_joint_support'] for c in case_bindings),
        calibration_joint_minimum=32)
    save('P1_fixed40_batches_v1.json',batch_lock)
    fullcalls=[]
    for cid in focal:
        for repeat in range(5):fullcalls.append(dict(call=len(fullcalls)+1,phase='native_repeat',case_id=cid,repeat=repeat+1,grad_enabled=False))
    for arm in ('N','R','H','B','S'):
        for cid in focal:fullcalls.append(dict(call=len(fullcalls)+1,phase='initial_state_load_path',arm=arm,case_id=cid,grad_enabled=False))
    fccalls=[]
    for i,b in enumerate(replay_batches):fccalls.append(dict(call=len(fccalls)+1,phase='B8_replay_equivalence',batch=b,padding=(i==1),grad_enabled=False))
    for i,b in enumerate(batches):fccalls.append(dict(call=len(fccalls)+1,phase='calibration',batch_index=i,batch=b,grad_enabled=True,
        objectives=['L0','W','U','V'],autograd_grad_calls=7 if i==0 else 4))
    for arm in ('R','H','B','S'):
        for i in range(7):fccalls.append(dict(call=len(fccalls)+1,phase='arm_resource_timing',arm=arm,batch=batches[0],
            warmup=i<2,measured=i>=2,backward_calls=1,optimizer_step=0))
    assert len(fullcalls)==20 and len(fccalls)==35
    assert sum(c.get('autograd_grad_calls',0) for c in fccalls)==23 and sum(c.get('backward_calls',0) for c in fccalls)==28
    ledger=dict(status='STATIC_P1_CALL_LEDGER_LOCK_NO_GPU_EXECUTION',
        original_limits=dict(full_forward_total_max=335,extra_FC_forward_total_max=50),
        already_consumed=dict(full_forward=315,native_FC_calls=315,extra_FC_forward=15,loss=0,autograd_grad=0,backward=0,optimizer_step=0),
        this_P1_request_max=dict(full_forward=20,native_FC_calls_inside_full=20,extra_FC_forward=35,
            total_FC_calls=55,autograd_grad=23,backward=28,optimizer_step=0),
        cumulative_max=dict(full_forward=335,native_FC_calls=335,extra_FC_forward=50,total_FC_calls=385,
            autograd_grad=23,backward=28,optimizer_step=0),
        full_forward_schedule=fullcalls,extra_FC_schedule=fccalls,
        static_amendment=dict(original_calibration_autograd_calls=20,numerical_reference_and_repeat_autograd_calls=3,
            total=23,scope='Accounting clarification before any new GPU execution; no additional full/FC forward or optimizer step.',
            original_plan_rule='Section6.3 requires a unique statically revised ledger before GPU calls if the real graph needs additional accounting.',
            additional_calls=['Unmodified original L0 on first batch prediction; reference FC+P gradients.',
                'Repeat unmodified original L0 on same prediction; record original-path repeat noise.',
                'Repeat reused-distance L0 on same prediction; record bridge-path repeat noise.'],
            sharing='Reuse first calibration FC prediction graph. Collect FC parameter and P gradients in one autograd.grad tuple per scalar objective.',
            memory_rule='Free each objective-specific dense-distance graph before constructing the next numeric reference. Preserve only required FC graph; never overlap duplicate full pairwise matrices for auxiliaries.'),
        no_dynamic_budget_extension=True,no_automatic_retry=True)
    save('P1_remaining_call_ledger_v1.json',ledger)
    numeric=dict(loss='L0=CD_L1(Q,G)+CD_L1(P,G); retain frozen-Q constant numerically and in calibration denominator',
        loss_abs_max=1e-6,gradient_max_abs=1e-6,gradient_relative_L2_max=1e-4,
        repeat_noise_cannot_expand_bounds=True,CPU_phi_abs_max=1e-10,CPU_finite_difference_grad_max=1e-5,
        Q_priority='byte equality; if repeat nondeterminism observed, apply pre-frozen numeric geometry contract and report decisions',
        cache_native_max_abs='<=max(1e-6 normalized,2*native_repeat_error), with1e-5 hard upper bound',
        no_sqrt_epsilon_or_backend_change=True,no_FP64_substitution_for_frozen_FP32_training_path=True)
    calibration=dict(loss_core=rec(BASE/'p1_isolated_cpu_v1/bcsp_sbc_loss_v1.py'),
        H='mean_b[(TopCeil10percent_E(d)+TopCeil10percent_J(d))/2]',
        B='mean_b mean_all_G smoothstep_1_to3mm(s_D*d)',S='mean_b[(mean_E_phi+mean_J_phi)/2]',
        lambda_H='min(0.10,0.20/max(W/L0),0.25/max(norm(grad_FC W)/norm(grad_FC L0)))',
        lambda_band='min(0.10,0.20/max over U,V of A/L0,0.25/max over U,V of norm(grad_FC A)/norm(grad_FC L0))',
        denominator_min_exclusive=1e-12,max_weighted_loss_ratio=.20,max_weighted_FC_grad_ratio=.25,
        minimum_weighted_FC_grad_ratio=.02,minimum_effective_batches=4,batches=5,max_weighted_P_grad_ratio=.50,
        fixed_ratio_numerical_tolerance=1e-6,zero_maximum_ratio_ceiling='positive infinity; effectiveness gates still required',
        FC_and_P_gradients_in_same_call=True,grad_cosines_and_per_parameter_coverage_recorded=True,
        lambda_H_value=None,lambda_band_value=None,freeze_decimal_binary64_JSON_and_effective_FP32_values=True)
    budget=dict(resources_from_prior=fullq['resources'],training_batch_size=8,AMP=False,TF32=False,
        trainable_only='decode_head,442976 parameters',whole_eval=True,frozen_upstream_buffers=True,
        timed_arms=['R','H','B','S'],warmups_per_arm=2,measured_per_arm=5,timing_batch=batches[0],
        forward_loss_backward_only=True,optimizer_steps=0,
        P50_ratio_max_vs_R=1.25,peak_extra_bytes_vs_R_max=512*1024**2,
        absolute_torch_peak_bytes_max=20*1024**3,minimum_free_reserve_bytes=1024**3,
        numeric_peak_and_resource_logging_required=True,
        deployment_inference_timing_not_part_of_P1=True)
    request=dict(schema='bcsp-sbc-p1-calibration-preparation-scope-v1',
        status='NOT_EXECUTABLE_AWAITING_DEDICATED_ENTRY_CPU_VALIDATION_AND_CURRENT_DEVICE_BINDING',
        execution_authorized=False,training_authorized=False,
        fixed_batches=rec(OUT/'P1_fixed40_batches_v1.json'),remaining_ledger=rec(OUT/'P1_remaining_call_ledger_v1.json'),
        full315_freeze_audit=rec(auditroot/'formal_post_collection_freeze_receipt_v1.json'),
        previous_complete_request_sha256=full['request_sha256'],mother=fullq['checkpoint'],
        construction=fullq['bindings']['constructor'],native_loader=fullq['bindings']['native'],
        loss_contract=numeric,calibration=calibration,resource_and_timing=budget,
        historical_identity_for_revalidation_only=fullq['identity'],
        worker=None,launcher=None,final_request_sha256=None,
        holds=['Dedicated P1 graph/numeric/calibration/timing entry has not been implemented or verified.',
            'Actual source/read bindings and current device/targets must be verified after implementation.',
            'Three additional numeric autograd calls explicitly disclosed; final executable ledger must bind exactly23, not silently assume20.',
            'No lambda, gradient or GPU-resource pass inferred from P0 support.'],
        boundary=dict(GPU_execution=False,training=False,development=False,BNCal=False,retry=False,resume=False,
            parameter_updates=False,band_or_lambda_formula_search=False,case_reselection=False),
        future_output_rule='Use new isolated P1 install/control/output paths; preserve all P0 and failure evidence.')
    save('SBC_P1_calibration_preparation_request_v1.json',request)
    save('P1_preparation_receipt_v1.json',dict(status='P1_FIXED_BATCHES_AND_REMAINING_LEDGER_FROZEN_NOT_AN_EXECUTABLE_GPU_REQUEST',
        preparation_request=rec(OUT/'SBC_P1_calibration_preparation_request_v1.json'),case_count=40,source_count=40,
        five_types_eight_each=True,historical_batches_unchanged=True,selection_by_geometry_scores=False,
        calibration_batch_count=5,batch_size=8,calibration_prior_joint_support=40,
        reserved_full_forward=20,reserved_extra_FC_forward=35,reserved_autograd_grad=23,reserved_backward=28,optimizer_steps=0,
        additional_numeric_grad_calls_disclosed=3,full335_and_extraFC50_caps_unchanged=True,
        source_or_model_modified=False,server_operations=0,GPU_calls=0,lambda_H=None,lambda_band=None,
        next='Implement one isolated P1 short entry and targeted CPU contracts, then read-only bind current server assets/device before a final hash-authorizable request.'))
    save('evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
    print(json.dumps(dict(status='P1_BATCHES_LEDGER_AND_PREPARATION_REQUEST_FROZEN',cases=40,sources=40,
        P1_full_forward=20,P1_extra_FC_forward=35,calibration_grad_calls=20,numeric_reference_grad_calls=3,
        backward=28,optimizer_step=0,executable_request=False,server_operations=0)))
if __name__=='__main__':main()
