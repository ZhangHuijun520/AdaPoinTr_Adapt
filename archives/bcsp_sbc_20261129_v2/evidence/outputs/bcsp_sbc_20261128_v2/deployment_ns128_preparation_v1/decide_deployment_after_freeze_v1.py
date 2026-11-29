"""G8 decision after independent freeze only; no server/model/timing calls."""
from pathlib import Path
import datetime,hashlib,json

D=Path(__file__).resolve().parent;A=D/'post_measurement_freeze_audit_v1'
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(p):return json.loads(Path(p).read_bytes())
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
auditpath=A/'formal_post_measurement_freeze_receipt_v1.json';audit=load(auditpath)
assert audit['status']=='FORMAL_READONLY_DEPLOYMENT128_POST_MEASUREMENT_FREEZE_AUDIT_PASS' and audit['request_sha256']=='418eeb006b144d9fa25b1fd6d860f056982428c49c0304be3fe4d118491b7de7'
assert audit['new_forward_calls']==0 and audit['state_buffers_modes_requires_grad_combined_RNG_unchanged'] and audit['inventory_before_after_identical']
for n,r in load(A/'evidence_sha256_index_v1.json').items():assert rec(r['path'])==r
q=load(D/'SBC_NS_deployment128_execution_request_vtsubp_v1.json');assert rec(q['evidence']['original_plan']['path'])==q['evidence']['original_plan']
scope=load(D/'SBC_NS_deployment128_scope_v2.json');assert scope['thresholds']==dict(P50_ratio_max=1.10,P95_ratio_max=1.15,peak_allocated_extra_MiB_max=16)
reconstructionpath=A/'independent_timing_reconstruction_v1.json';r=load(reconstructionpath);gates={}
for path,v in r['groups'].items():
 n,s=v['N'],v['S'];x=s['P50_seconds']/n['P50_seconds'];y=s['P95_seconds']/n['P95_seconds'];m=s['peak_allocated_bytes']-n['peak_allocated_bytes']
 gates[path]=dict(P50=dict(actual_ratio=x,maximum=1.10,passed=x<=1.10),P95=dict(actual_ratio=y,maximum=1.15,passed=y<=1.15),peak_allocated=dict(extra_bytes=m,maximum_extra_bytes=16*1024**2,passed=m<=16*1024**2))
passed=all(c['passed'] for g in gates.values() for c in g.values());assert passed==r['all_preregistered_timing_thresholds_pass']
priorpath=D.parent/'cpu_scoring_nrhbs525_preparation_v1/D1_preregistered_decision_v1/SBC_D1_preregistered_gate_decision_v1.json';prior=load(priorpath)
assert prior['status']=='DEPLOYMENT_HOLD' and prior['all_G2_to_G6_comparisons_pass'] and not prior['failed_geometric_criteria'] and prior['G0']['passed'] and prior['G1']['passed'] and prior['G7']['passed']
decision=dict(status='D1_PASS_CONDITIONAL_REPLICATION' if passed else 'DEPLOYMENT_HOLD',status_scope='Under explicitly accepted P1 calibration and training/inference device amendments; not a claim that every original unamended condition was met',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),G8_deployment_measurement='PASS_UNDER_ACCEPTED_DEVICE_DEVIATION' if passed else 'FAIL_DEPLOYMENT_HOLD',audit=rec(auditpath),independent_reconstruction=rec(reconstructionpath),prior_G0_G7_decision=rec(priorpath),original_plan=q['evidence']['original_plan'],groups=r['groups'],thresholds_and_results=gates,all_deployment_numeric_thresholds_pass=passed,observed_counts=audit['counts'],state_RNG_and_repeated_output_hash_identity_verified=True,original_training_to_inference_same_GPU_criterion_met=False,cross_device_deviation_retained=True,untouched_prior_record=True,geometric_conclusion_unchanged=True,interpretation='Within this fixed workload, S meets the preregistered overhead limits on both complete-native paths, with zero extra peak allocated memory. This supports bounded deployment overhead, not a new acceleration or hardware-generalization claim.',next_step='Prepare original C1 cross-fold replication: first verify frozen C donor seed2026112101, FoldC train labels/caches and same lambda/four-arm FC780 contract. No formula, threshold or hyperparameter changes; training separately authorized.' if passed else 'Keep geometry findings and DEPLOYMENT_HOLD; no extra timing samples or repeated runs to seek a pass.',limitations=['Original training-to-inference sameGPU rule remains unmet and is not retroactively markedPASS','All timing refers to current RTX4090D/driver550.107.02,10 fixed training cases, batch1 and FP32;30 measured samples per path/arm','Cold means model already loaded, CPU-input transfer included; not process startup, model load or full clinical workflow time','Model residency switches/load and validation excluded and separately saved; single model onGPU at a time','SMI maxima are sampled occupancy maxima, not instantaneous hardware peak guarantees','No cross-fold, second-seed or independent-source replication completed by this measurement; no clinical efficacy claim'],new_forward_calls=0,new_training_steps=0,extra_timing_runs=0,replication_execution_authorized=False)
save(D/'deployment_gate_decision_v1.json',decision)
lines=['# BCSP-SBC：N／S部署门裁决','',f'日期：{decision["timestamp"]}。状态：**{decision["status"]}**。','',
 '正式只读测量后冻结审计通过后，按原P50≤1.10倍、P95≤1.15倍和peak allocated增量≤16 MiB判定。两种路径全部满足，G8部署测量门在已接受设备偏离的协议下通过；原训练至预测同GPU条件仍未满足。','',
 '| 路径 | N P50 ms | S P50 ms | S/N P50 | N P95 ms | S P95 ms | S/N P95 | peak allocated增量 |','|---|---:|---:|---:|---:|---:|---:|---:|']
for path,v in r['groups'].items():
 n,s=v['N'],v['S'];a=gates[path];lines.append(f'| {path} | {n["P50_seconds"]*1000:.3f} | {s["P50_seconds"]*1000:.3f} | {a["P50"]["actual_ratio"]:.6f} | {n["P95_seconds"]*1000:.3f} | {s["P95_seconds"]*1000:.3f} | {a["P95"]["actual_ratio"]:.6f} | {a["peak_allocated"]["extra_bytes"]/1024**2:.3f} MiB |')
lines+=['','128次完整forward＝8次预热＋120次测量，0loss、0backward、0optimizer step、0额外FC回放。每路径每臂使用所有30条测量，不挑选快样本；12个固定交替块，GPU一次仅驻留一个模型。原始记录的P50/P95、allocated/reserved及采样SMI已由独立审计重算一致；完整模型状态、buffer、模式、requires_grad和组合RNG前后一致，重复输出哈希也一致。','',
 '冷路径计入CPU输入到GPU的传输，热路径在计时前传输输入；两者均计入完整Native前向及结束同步。模型装载和CPU/GPU驻留切换、结果校验、SMI查询位于计时外，并单独记录。因此本结果不代表进程冷启动或完整临床工作流时延。不同路径分块运行，冷热绝对时延差可受系统波动影响，不据此作传输成本或加速因果推断。','',
 '本结果支持S未超过事前限定的额外部署开销，不主张S具有加速创新。两臂peak allocated均为241177600字节；采样SMI最大值716 MiB。SMI是采样占用，不能称捕获真实瞬时峰值。','',
 '结合已冻结的G0/G1/G7及全部G2–G6通过，本轮可进入 **D1_PASS_CONDITIONAL_REPLICATION**，其适用范围是已接受的校准和设备修订；此前DEPLOYMENT_HOLD记录保留，不覆盖。当前几何收益仍只限单个FoldD母版与精修种子；并未完成论文候选的全面复现。','',
 '下一步仅准备原定C1跨折复现：先核对C折母版seed2026112101、FoldC训练标签／缓存及四臂共同λ、初态和780步合同。保持公式、阈值、训练条件；训练仍需单独授权。C1之后才按原顺序进入D2和SkullFix。不得因本轮通过另加模块或重新调参。','',
 '本次裁决没有新增forward、计时或训练，也没有撤销原跨设备限制。完整数值与证据见[deployment_gate_decision_v1.json](deployment_gate_decision_v1.json)。']
with (D/'部署门裁决与下一阶段边界_zh_v1.md').open('x',encoding='utf-8') as f:f.write('\n'.join(lines)+'\n')
save(D/'deployment_decision_evidence_sha256_index_v1.json',{p.name:rec(p) for p in (D/'deployment_gate_decision_v1.json',D/'部署门裁决与下一阶段边界_zh_v1.md',Path(__file__))})
print(json.dumps(dict(status=decision['status'],G8=decision['G8_deployment_measurement'],threshold_results=gates,original_same_GPU_rule_met=False,new_forward_calls=0,replication_authorized=False)))
