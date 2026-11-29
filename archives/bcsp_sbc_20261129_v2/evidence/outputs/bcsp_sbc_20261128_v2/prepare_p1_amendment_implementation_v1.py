"""Local isolated calibration amendment, frozen data and explicit consumed budget."""
from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).resolve().parent;OLD=BASE/'p1_calibration_preparation_v1';OUT=BASE/'p1_calibration_amendment_v1'
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(p):return json.loads(p.read_bytes())
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 OUT.mkdir();source=BASE/'p1_isolated_cpu_v1/bcsp_sbc_loss_v1.py';assert rec(source)['sha256']=='31260f15cfa03e1936c6b2ae4135d0ac88a5d30dd64fa8bb8d265f97386d662e'
 text=source.read_text(encoding='utf-8');old='ceiling(0.25, max(v[1] for a in arms for v in ratios[a])))';new='ceiling(0.25, max(v[1] for a in arms for v in ratios[a])),\n                   ceiling(0.50, max(v[2] for a in arms for v in ratios[a])))'
 assert text.count(old)==1;text=text.replace(old,new);ast.parse(text)
 (OUT/'bcsp_sbc_loss_pcap_v2.py').write_text(text,encoding='utf-8',newline='\n')
 before=ast.parse(source.read_bytes());after=ast.parse(text)
 assert [ast.dump(n) for n in before.body if not isinstance(n,ast.FunctionDef) or n.name!='freeze_lambdas']==[ast.dump(n) for n in after.body if not isinstance(n,ast.FunctionDef) or n.name!='freeze_lambdas']
 audit=OLD/'post_CUDA_failure_freeze_audit_v2';cal=audit/'frozen_five_calibration_batches_v1.json';assert rec(cal)['sha256']=='de1dd51ea56f7133726002f32baaa131a879e1265dd04071577a1734edbbf719'
 save('adopted_protocol_amendment_v1.json',dict(status='USER_ACCEPTED_ONE_TIME_POST_FAILURE_PROTOCOL_AMENDMENT_IMPLEMENTATION_ONLY',
   date_Asia_Shanghai='2026-11-28',user_authorization='明确接受这一次协议变更；限定实施公式与证据保存适配、CPU回归及新调用预算。',
   old_request_sha256='84a5e35eeb6a2b9f6bd747b224a5c714306650c0ee3e781ce36e7bef63d3707c',old_result='FAILED_STOP_NO_RETRY_NOT_ADMITTED_UNCHANGED',
   original_loss_source=rec(source),new_loss_source=rec(OUT/'bcsp_sbc_loss_pcap_v2.py'),frozen_calibration=rec(cal),
   original_stop_rule_explicitly_overridden_once=True,post_failure_adaptation_disclosed=True,
   formula='For H separately and B/S jointly: min(.10,.20/max loss ratio,.25/max FC gradient ratio,.50/max P gradient ratio)',
   unchanged=['loss/distance definitions','H Top10percent','B/S common lambda','band1to3mm','E/J equal regional weighting','mother and FC boundary','training cases/order','all numeric/resource/scientific protection thresholds'],
   no_weight_search=True,one_time_only=True,server_operations_authorized=False,CUDA_execution_authorized=False,training_authorized=False))
 old=load(OLD/'P1_remaining_call_ledger_v1.json');actual=load(audit/'formal_failure_freeze_receipt_v1.json')['actual_counts']
 consumed={k:old['already_consumed'].get(k,0)+actual.get(k,0) for k in actual}
 assert consumed==dict(full_forward=335,native_FC_calls=335,extra_FC_forward=22,autograd_grad=23,backward=0,optimizer_step=0)
 schedule=[]
 for a in ('R','H','B','S'):
  for i in range(7):schedule.append(dict(call=len(schedule)+1,arm=a,repeat=i,phase='warmup' if i<2 else 'measurement',
    full_forward=0,extra_FC_forward=1,autograd_grad=(4 if a=='R' else 3) if i==0 else 0,backward=1,optimizer_step=0))
 delta=dict(full_forward=0,native_FC_calls=0,extra_FC_forward=28,autograd_grad=13,backward=28,optimizer_step=0)
 assert sum(r['autograd_grad'] for r in schedule)==13
 save('P1_amendment_call_budget_v1.json',dict(status='IMPLEMENTATION_BUDGET_LOCK_NOT_EXECUTION_AUTHORIZATION',consumed=consumed,new_call_limits=delta,
   new_cumulative_limits={k:consumed[k]+delta[k] for k in delta},total_FC_cumulative_limit=385,
   explicit_budget_change=dict(autograd_grad_cumulative_old=23,autograd_grad_additional=13,autograd_grad_cumulative_new=36),
   schedule=schedule,
   first_R_warmup='Four autograd calls on one FC graph: bridge L0, original L0 reference, original repeat, bridge repeat; sequential downstream distance graphs released; one backward uses last bridge loss.',
   first_H_B_S_warmup='Three autograd calls on one FC graph: L0, actually weighted auxiliary, full weighted loss; then one backward. Compare actual gradient vector sum, frozen gradient norms and protected ratios.',
   loss_evaluation_limits=dict(L0_total=31,original_L0_reference=2,bridge_L0=29,H_auxiliary=7,B_auxiliary=7,S_auxiliary=7),
   no_duplicate_five_batch_calibration=True,no_new_native_identity_forward=True,first_batch_fixed=load(OLD/'P1_fixed40_batches_v1.json')['batches'][0],
   measurement='Each arm exactly2 warmup+5 measured, fixed first batch8; validation only in first warmup, not measured samples',
   retry=False,resume=False,optimizer_updates=0,execution_authorized=False))
 save('frozen_calibration_reuse_v1.json',dict(source=rec(cal),records=load(cal)['records'],formal_failure_audit=rec(audit/'formal_failure_freeze_receipt_v1.json'),
   reuse_classification='Same mother/inputs cached initial-state calibration; post-failure scalar rule amendment, not independent repeat',
   historical_native_identity_detail='Old inline native checks reached scalar gate, but their detailed record was not persisted; this amendment does not fabricate it or consume new full forwards.'))
 save('implementation_baseline_source_index_v1.json',dict(files=[rec(p) for p in [source,OLD/'sbc_p1_core_v1.py',OLD/'sbc_p1_entry_v1.py',OLD/'SBC_P1_calibration_execution_request_mt93wz_v1.json',cal]],original_sources_unchanged=True))
 print(json.dumps(dict(status='ISOLATED_LOSS_AND_BUDGET_CREATED',new_limits=delta,cumulative_autograd=36)))
if __name__=='__main__':main()
