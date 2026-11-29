"""Freeze implemented amendment/CPU/P3 evidence only. No server or execution request."""
from pathlib import Path
import ast,hashlib,json,math,struct
HERE=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 cpu=load(HERE/'CPU_validation_v2/receipt_v1.json');entry=load(HERE/'CPU_failure_entry_v3/receipt_v1.json')
 assert cpu['status']=='CPU_AMENDED_P1_CONTRACT_PASS_NOT_CUDA_OR_SCIENCE_PASS' and len(cpu['checks'])==9 and all(r['status']=='PASS' for r in cpu['checks'])
 assert entry['status']=='CPU_ACTUAL_ENTRY_FAILURE_PERSISTENCE_PASS' and len(entry['checks'])==5
 for n,h in cpu['source_sha256'].items():assert rec(HERE/n)['sha256']==h
 assert rec(Path(entry['source']['path']))==entry['source'] and rec(Path(entry['test_source']['path']))==entry['test_source']
 for r in load(HERE/'implementation_baseline_source_index_v1.json')['files']:assert rec(Path(r['path']))==r
 p=HERE/'bcsp_sbc_loss_pcap_v2.py';tree=ast.parse(p.read_bytes());env={'math':math}
 exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('require','freeze_lambdas')],type_ignores=[]),str(p),'exec'),env)
 cal=load(HERE/'frozen_calibration_reuse_v1.json');result=env['freeze_lambdas'](cal['records'])
 encoding={k:dict(decimal=v,binary64_hex=struct.pack('>d',v).hex(),float_hex=v.hex(),effective_FP32=struct.unpack('>f',struct.pack('>f',v))[0],effective_FP32_big_endian_hex=struct.pack('>f',v).hex()) for k,v in result.items() if k in ('lambda_H','lambda_band')}
 save('P1_validation_lambda_candidate_encoding_v1.json',dict(status='FROZEN_SCALAR_COEFFICIENTS_FOR_FUTURE_P1_VALIDATION_ONLY',
  coefficients=encoding,source=rec(HERE/'frozen_calibration_reuse_v1.json'),loss=rec(p),common_BS=True,
  computed_without_new_forward=True,CUDA_admission_pass=False,training_lambda_admitted=False,no_search=True))
 budget=load(HERE/'P1_amendment_call_budget_v1.json')
 sources=[HERE/n for n in ('bcsp_sbc_loss_pcap_v2.py','sbc_p1_continuation_core_v1.py','sbc_p1_continuation_entry_v1.py')]
 save('P3_implementation_review_v1.json',dict(status='P3_ISOLATED_IMPLEMENTATION_AND_CPU_REVIEW_PASS_AWAITING_DEVICE_READINESS',
  acceptance=rec(HERE/'adopted_protocol_amendment_v1.json'),sources=[rec(p) for p in sources],CPU=rec(HERE/'CPU_validation_v2/receipt_v1.json'),
  CPU_entry_failure=rec(HERE/'CPU_failure_entry_v3/receipt_v1.json'),budget=rec(HERE/'P1_amendment_call_budget_v1.json'),
  checks=dict(unique_analytic_Pcap_for_H_and_common_BS=True,loss_and_band_definitions_AST_unchanged=True,
   frozen_five_batch_calibration_reused_without_forward=True,original_get_loss_exact_CPU_values_gradients=True,
   actual_original_FC442976_used_in_artificial_graph=True,exact_new28_FC13_grad28_backward0step=True,
   full_forward_count_zero=True,gradient_checks_share_first_warmup_graphs=True,first_R_numeric_reference_graphs_sequentially_released=True,
   formal_measurements_exclude_validation_warmups=True,separate_H_B_S_auxiliary_calls_verified=True,
   candidate_numeric_weighted_and_resource_gate_events_persist_before_verdict=True,
   failure_core_records_phase_counts_trace_and_terminal_state=True,real_entry_failure_json_path_tested=True,
   failed_numeric_and_runtime_CPU_restore_flags_head_grad_and_fingerprint=True,
   resource_failure_records_last_stage_and_marks_missing_terminal_fingerprint_if_unavailable=True,
   original_sources_and_failed_request_unchanged=True,no_optimizer_or_full_model_capture=True),
  disclosures=['This is a user-accepted post-failure protocol amendment, not original preregistration compliance or a correction of past results.',
   'CPU full scheduler uses artificial diagonal support distances and a native FC class extracted from frozen source; real original Chamfer/get_loss is separately exercised on small CPU tensors.',
   'Actual full-model/Mamba/CUDA construction and current device/resources have not been checked in this implementation turn.',
   'Old detailed native repeat and numeric records were not persisted before failure; no retroactive reconstruction or independent-repeat claim.',
   'The fixed five historical gradient norms calibrate all batches; fresh weighted graph checks only use the fixed first batch in warmup.',
   'Scalar-only lambda FP32 encoding checks do not prove real weighted CUDA gradients, resource timing or scientific benefit.',
   'The first outer-entry artificial test stopped at runtime identity because the fixture omitted CUDA_VISIBLE_DEVICES; fixed only the fixture and retained v1 evidence.',
   'A subsequent logging revision added phase to each call event; final CPU v2 and outer-entry v3 bind the final source bytes.'],
  server_operations=0,CUDA_operations=0,real_checkpoint_loads=0,new_execution_request_created=False))
 save('implementation_completion_receipt_v1.json',dict(status='AMENDMENT_IMPLEMENTATION_CPU_AND_NEW_BUDGET_FROZEN',
  CPU_core_checks=9,CPU_entry_checks=5,source_files=[rec(p) for p in sources],P3=rec(HERE/'P3_implementation_review_v1.json'),
  adopted_protocol=rec(HERE/'adopted_protocol_amendment_v1.json'),new_call_limits=budget['new_call_limits'],new_cumulative_limits=budget['new_cumulative_limits'],
  lambda_candidate=rec(HERE/'P1_validation_lambda_candidate_encoding_v1.json'),old_failure_unchanged=True,
  model_calls_in_this_turn='Artificial CPU fixture FC calls only; zero real-case/full-model/CUDA calls',server_operations=0,
  installation_or_CUDA_execution_authorized=False,training_authorized=False,final_execution_request_created=False))
 files=[p for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
 save('implementation_evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(files)],self_included=False))
 print(json.dumps(dict(status='IMPLEMENTATION_FROZEN_NO_SERVER_NO_CUDA',CPU_checks=14,new_limits=budget['new_call_limits'],cumulative_autograd=36)))
if __name__=='__main__':main()
