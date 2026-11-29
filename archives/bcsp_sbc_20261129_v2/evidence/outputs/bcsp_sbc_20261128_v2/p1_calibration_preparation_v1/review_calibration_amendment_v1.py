"""Bounded local scalar-only protocol review. No implementation or execution changes."""
from pathlib import Path
import hashlib,json,math,struct
HERE=Path(__file__).resolve().parent;OUT=HERE/'calibration_amendment_review_v1'
def load(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
    with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def solve(arms,ratios):
    maxima={k:max(r[k] for a in arms for r in ratios[a]) for k in ('loss','FC','P')}
    caps={k:v/maxima[k] if maxima[k]>0 else math.inf for k,v in dict(loss=.2,FC=.25,P=.5).items()}
    upper=min(.1,*caps.values())
    # At least four of five FC ratios >=.02: second-smallest is the binding statistic.
    lower=max(.02/sorted(r['FC'] for r in ratios[a])[1] if sorted(r['FC'] for r in ratios[a])[1]>0 else math.inf for a in arms)
    report=[]
    for a in arms:
        w=[dict(batch_index=r['batch_index'],**{k:upper*r[k] for k in ('loss','FC','P')}) for r in ratios[a]]
        report.append(dict(arm=a,weighted=w,maximum={k:max(r[k] for r in w) for k in ('loss','FC','P')},
            effective_FC_batches=sum(r['FC']>=.02 for r in w),minimum_FC_ratio=min(r['FC'] for r in w)))
    return dict(arms=arms,max_unweighted=maxima,upper_bounds={k:v for k,v in caps.items() if math.isfinite(v)},
        maximum_feasible_lambda=upper,minimum_for_four_of_five_FC=lower,feasible=lower<=upper,arm_checks=report,
        effective_FP32_value=struct.unpack('f',struct.pack('f',upper))[0])
def main():
    auditdir=HERE/'post_CUDA_failure_freeze_audit_v2';index=load(auditdir/'final_evidence_sha256_index_v2.json')
    for r in index['files']:assert rec(Path(r['path']))==r
    qpath=HERE/'SBC_P1_calibration_execution_request_mt93wz_v1.json';q=load(qpath)
    assert rec(qpath)['sha256']=='84a5e35eeb6a2b9f6bd747b224a5c714306650c0ee3e781ce36e7bef63d3707c'
    audit=load(auditdir/'formal_failure_freeze_receipt_v1.json');assert audit['status']=='FORMAL_READONLY_FAILED_P1_FREEZE_AUDIT_PASS'
    cal=load(auditdir/'frozen_five_calibration_batches_v1.json')['records'];ratios={a:[] for a in ('H','B','S')}
    for i,r in enumerate(cal):
        assert all(math.isfinite(r[k]) and r[k]>1e-12 for k in ('L0','grad_L0_FC','grad_L0_P'))
        for a in ratios:
            ratios[a].append(dict(batch_index=i,loss=r[a]['value']/r['L0'],FC=r[a]['grad_FC']/r['grad_L0_FC'],P=r[a]['grad_P']/r['grad_L0_P']))
    h=solve(['H'],ratios);band=solve(['B','S'],ratios);assert h['feasible'] and band['feasible']
    for group in (h,band):
        assert all(r['effective_FC_batches']>=4 and r['maximum']['loss']<=.2+1e-12 and r['maximum']['FC']<=.25+1e-12 and r['maximum']['P']<=.5+1e-12 for r in group['arm_checks'])
    old=load(auditdir/'independent_calibration_ceiling_recalculation_v1.json')
    assert h['maximum_feasible_lambda']==old['lambda_H_candidate']
    OUT.mkdir();save('scalar_feasibility_review_v1.json',dict(status='SCALAR_FEASIBILITY_SUPPORTED_PROTOCOL_AMENDMENT_NOT_ADOPTED',
        old_request=rec(qpath),calibration=rec(auditdir/'frozen_five_calibration_batches_v1.json'),H=h,common_BS=band,
        old_band_candidate=old['lambda_band_candidate'],reduction_percent=100*(1-band['maximum_feasible_lambda']/old['lambda_band_candidate']),
        same_BS_coefficient=True,thresholds_changed=False,new_model_calls=0,new_training_updates=0,
        no_real_weighted_loss_gradient_or_timing_admission_inferred=True))
    ledger=load(HERE/'P1_remaining_call_ledger_v1.json');consumed={k:ledger['already_consumed'].get(k,0)+audit['actual_counts'].get(k,0) for k in ('full_forward','native_FC_calls','extra_FC_forward','autograd_grad','backward','optimizer_step')}
    assert consumed==dict(full_forward=335,native_FC_calls=335,extra_FC_forward=22,autograd_grad=23,backward=0,optimizer_step=0)
    save('call_budget_review_v1.json',dict(status='ACCOUNTING_ONLY_NO_NEW_EXECUTION_REQUEST',consumed=consumed,
        cumulative_FC_calls_consumed=357,remaining_under_existing_ceilings=dict(full_forward=0,extra_FC_forward=28,autograd_grad=0,backward=28,optimizer_step=0),
        continuation_design_candidate=dict(new_full_forward=0,new_extra_FC_forward=28,new_backward=28,new_optimizer_step=0,
            extra_autograd_budget='TBD; any new numeric or weighted gradient calls require explicit new ceiling; original23 already consumed',
            source='Existing frozen40 inputs/caches; four arms x(2 warmups+5 measurements).',
            restrictions=['No duplicate five-batch calibration forward pass.','No new full-model repeat/load-path forward pass.',
                'Do not count partial old run as fresh independent calibration.','If actual weighted checks cannot share warmup graphs, disclose extraFC request and cap revision before implementation.']),
        execution_authorized=False))
    sources=[qpath,HERE/'P1_remaining_call_ledger_v1.json',auditdir/'formal_failure_freeze_receipt_v1.json',auditdir/'frozen_five_calibration_batches_v1.json',auditdir/'independent_calibration_ceiling_recalculation_v1.json',
        HERE.parent.parent/'BCSP-SBC_阶段隔离分区带域覆盖监督_正式实验计划_2026-11-28_v2.md',HERE.parent/'p1_isolated_cpu_v1/bcsp_sbc_loss_v1.py',HERE/'sbc_p1_core_v1.py',HERE/'sbc_p1_entry_v1.py',Path(__file__)]
    save('source_identity_index_v1.json',dict(files=[rec(p) for p in sources],original_sources_modified=False))
    print(json.dumps(dict(status='REVIEW_SCALAR_AND_BUDGET_COMPLETE_NO_IMPLEMENTATION',lambda_H=h['maximum_feasible_lambda'],lambda_band=band['maximum_feasible_lambda'],BS_lower_bound=band['minimum_for_four_of_five_FC'],consumed=consumed)))
if __name__=='__main__':main()
