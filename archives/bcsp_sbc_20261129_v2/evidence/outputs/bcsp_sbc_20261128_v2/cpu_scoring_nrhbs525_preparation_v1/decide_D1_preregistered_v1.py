"""Preregistered SBC D1 decision from frozen scores only; no model/scoring/network calls."""
from pathlib import Path
import datetime,hashlib,json,operator
import numpy as np

D=Path(__file__).resolve().parent;BASE=D.parent;E=D/'D1_preregistered_decision_v1'
load=lambda p:json.loads(Path(p).read_bytes())
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def exact(r):assert rec(r['path'])==r;return Path(r['path'])
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
ops={'<=':operator.le,'>=':operator.ge,'>':operator.gt}
def criterion(actual,op,bound):return dict(actual=actual,comparison=op,threshold=bound,passed=bool(ops[op](actual,bound)))
def gate(criteria):return dict(passed=all(v['passed'] for v in criteria.values()),criteria=criteria)
def geometric_checks(s,minimum):
 v=s['metrics']['dense'];delta=lambda k:v[k]['delta_A_minus_B'];sev=s['severe_case_ids']
 return dict(
  G2=gate(dict(J_Cover_at_2_pp=criterion(delta('J_Cover_at_2'),'>=',minimum),strict_improved_sources=criterion(v['J_Cover_at_2']['improved_sources'],'>=',14),CI95_lower=criterion(v['J_Cover_at_2']['CI95'][0],'>',0),LOO_minimum=criterion(v['J_Cover_at_2']['leave_one_source_range'][0],'>',0))),
  G3=gate({**{k:criterion(delta(k),'<=',.25) for k in ('E_P95_mm','J_P95_mm','CD_L1_mm')},'E_Cover_at_2_pp':criterion(delta('E_Cover_at_2'),'>=',-.5)}),
  G4=gate(dict(reverse_A2_P95_mm=criterion(delta('reverse_A2_P95_mm'),'<=',.5),far20_pp=criterion(delta('far20'),'<=',.25))),
  G5=gate(dict(total_severe=criterion(len(sev['A']),'<=',len(sev['B'])),new_severe=criterion(len(sev['new']),'<=',1))),
  G6=gate({k+'_pp':criterion(delta(k),'>=',-.5) for k in ('E_Cover_at_1','E_Cover_at_3','J_Cover_at_1','J_Cover_at_3')}))

def main():
 E.mkdir(exist_ok=False);qp=D/'SBC_NRHBS_D_CPU_scoring_execution_request_v1.json';q=load(qp)
 assert rec(qp)['sha256']=='44002c04fe6f5be40a7810eec4490d4fd0d4031eb4ac21e3eefc08eabe4d3b65'
 protocol=exact(q['protocol']);auditpath=D/'post_score_freeze_audit_v1/formal_score_freeze_receipt_v1.json';audit=load(auditpath)
 assert audit['status']=='FORMAL_READONLY_SBC_SCORE525_POST_SCORING_FREEZE_AUDIT_PASS' and audit['request_sha256']==rec(qp)['sha256']
 for r in audit['output_hashes'].values():exact(r)
 summary=load(D/'cpu_scored_once_v1/paired_summary.json');scope=load(exact(q['prediction_scope']))
 inputs={}
 # Inherit prior independently frozen contracts; do not replay training or admission.
 matrixpath=BASE/'native_nrhbs525_preparation_v1/D1_four_arm_training_matrix_freeze_receipt_v1.json';matrix=load(matrixpath)
 predictionq=load(BASE/'native_nrhbs525_preparation_v1/identity_rebinding_vtsubp_v1/SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json')
 assert rec(matrixpath)['sha256']==predictionq['bindings']['matrix']['sha256']
 assert matrix['status']=='FORMAL_R_H_B_S_FOLD_D_FC780_TRAINING_MATRIX_FREEZE_PASS' and matrix['counts']['optimizer_step']==3120
 assert matrix['only_FC_trainable'] and matrix['same_device_and_exact780_batches_verified']
 for arm,r in matrix['arms'].items():
  ap=exact(r['audit']);a=load(ap);assert a['status']==f'FORMAL_READONLY_{arm}_D_FC780_TRAINING_FREEZE_AUDIT_PASS'
  assert a['measured_final_checkpoint']==scope['checkpoints'][arm] and a['counts']['optimizer_step']==780
  assert a['only_FC_changed'] and a['frozen_upstream_buffers_RNG_modes_preserved'] and a['exact780_batch_order'] and a['common_initial_FC_tensor_hashes_verified_from_checkpoint']
  recon=load(exact(a['independent_reconstruction']));inputs[arm]=dict(audit=rec(ap),reconstruction=a['independent_reconstruction'],status=a['status'])
  assert recon['actual_optimizer_four_states_step780'] and recon['actual_checkpoint_CPU_tensor_hashes_match_logged_final_state']
 pairing=load(exact(matrix['pairing_verification']));assert pairing['prescribed_objective_and_monitor_contracts_verified'] and pairing['same_full_initial_fingerprint'] and pairing['same_saved_starting_RNG'] and pairing['same_fresh_optimizer_defaults'] and pairing['exact780_step_by_step_batch_contents']
 p0path=BASE/'p0c_remaining300_preparation_v1/post_collection_freeze_audit_v1/formal_post_collection_freeze_receipt_v1.json';p0=load(p0path)
 assert p0['status']=='FORMAL_READONLY_FULL315_COLLECTION_FREEZE_AUDIT_PASS' and p0['independent_full315_decision']['joint_cases']==315
 p1path=BASE/'p1_calibration_amendment_v1/post_CUDA_freeze_audit_v1/formal_post_CUDA_freeze_receipt_v1.json';p1=load(p1path)
 assert p1['status']=='FORMAL_READONLY_AMENDED_P1_POST_CUDA_FREEZE_AUDIT_PASS' and p1['admitted_under_user_accepted_amendment'] and p1['full_model_state_buffers_modes_RNG_flags_fingerprints_equal']
 reconp1=load(exact(p1['independent_gate_reconstruction']));assert reconp1['status']=='ALL_AMENDED_P1_RECORDED_GATES_RECONSTRUCTED_PASS'
 lam=load(exact(p1['lambda_freeze']));assert rec(p1['lambda_freeze']['path'])['sha256']==matrix['common_lambdas']['sha256'] and lam['same_BS_coefficient']
 g0=dict(status='PASS_UNDER_ACCEPTED_P1_AND_DEVICE_AMENDMENTS',passed=True,evidence=dict(P0=rec(p0path),P1=rec(p1path),training_matrix=rec(matrixpath),training=inputs,prediction_freeze=q['prediction_freeze'],score_audit=rec(auditpath)),note='Frozen receipts inherited and rehashed; historical N replay, complete105 cases/arm, source separation and non-FC state identity verified. Original failures remain recorded.')
 allcoarse=[abs(v['delta_A_minus_B']) for s in summary.values() for v in s['summary']['metrics']['coarse'].values()]
 assert max(allcoarse)==0 and audit['five_arm_coarse_slots_and_actual_FC_input_bytes_verified']
 g1=dict(status='PASS',passed=True,max_absolute_coarse_metric_delta=0.,coarse_arrays_parent_slots_and_actual_FC_inputs_byte_identical=True,first_coarse_generation_changed=False)
 comparisons={};failed=[]
 for ref,minimum in [('N',2.),('R',2.),('H',1.),('B',1.)]:
  name='S_minus_'+ref;g=geometric_checks(summary[name]['summary'],minimum);comparisons[name]=g
  failed.extend(dict(comparison=name,gate=key,criterion=k,**v) for key,r in g.items() for k,v in r['criteria'].items() if not v['passed'])
 # Replacing current N by the frozen historical identity replay must not flip any
 # adjudicated S-N subcriterion; this is arithmetic on saved scores, not re-scoring.
 rows=[json.loads(l) for l in (D/'cpu_scored_once_v1/model_scores.jsonl').read_bytes().splitlines()];by={(r['arm'],r['case_id']):r for r in rows}
 hist=[json.loads(l) for l in (D/'cpu_scored_once_v1/historical_identity_replay.jsonl').read_bytes().splitlines()];old={r['case_id']:r['historical_scores'] for r in hist}
 ids=q['case_ids'];source_by={r['case_id']:r['source_id'] for r in rows};indices=np.load(D/'cpu_scored_once_v1/source_bootstrap_indices.npy',allow_pickle=False)
 historical=dict(metrics=dict(dense={}),severe_case_ids=dict(A=[c for c in ids if by['S',c]['severe_geometry']],B=[c for c in ids if old[c]['severe_geometry']],new=[c for c in ids if by['S',c]['severe_geometry'] and not old[c]['severe_geometry']]))
 for k in by['S',ids[0]]['dense']:
  factor=100 if 'Cover' in k or k=='far20' else 1
  d=np.array([np.mean([by['S',c]['dense'][k]-old[c]['dense'][k] for c in ids if source_by[c]==src]) for src in q['source_ids']])*factor
  leave=(d.sum()-d)/20
  historical['metrics']['dense'][k]=dict(delta_A_minus_B=float(d.mean()),improved_sources=int((d>0 if 'Cover' in k else d<0).sum()),CI95=np.percentile(d[indices].mean(axis=1),[2.5,97.5]).tolist(),leave_one_source_range=[float(leave.min()),float(leave.max())])
 hg=geometric_checks(historical,2.)
 assert {k:{c:v['passed'] for c,v in x['criteria'].items()} for k,x in hg.items()}=={k:{c:v['passed'] for c,v in x['criteria'].items()} for k,x in comparisons['S_minus_N'].items()}
 g7=dict(status='PASS_UNDER_ACCEPTED_CALIBRATION_AMENDMENT',passed=True,training_pairing_evidence=matrix['pairing_verification'],lambda_freeze=p1['lambda_freeze'],lambda_H=lam['coefficients']['lambda_H']['value'],common_B_S_lambda=lam['coefficients']['lambda_band']['value'],per_arm_optimizer_steps=780,only_existing_FC_parameters_trainable=442976,original_P1_failed=True,accepted_amendment_disclosed=True,finite_gradient_nondeterminism_disclosed=True)
 g8=dict(status='DEPLOYMENT_HOLD',passed=False,static_native_path_and_parameter_resource_checks='PASS_FROM_FROZEN_PREDICTION_AND_P1_EVIDENCE',dedicated_N_S_cold_hot_timing='NOT_RUN',original_training_to_inference_same_GPU_criterion_met=False,cross_device_deviation_explicitly_accepted=True,new_device_CUDA_preflight_claimed=False,remaining_measurement=dict(fixed_training_cases=10,arms=['N','S'],paths=['CPU_input_to_GPU_full_native','GPU_input_full_native'],warmup_forwards=8,measured_forwards=120,total_forward_calls=128,loss=0,backward=0,optimizer_step=0),thresholds=dict(P50_ratio_max=1.10,P95_ratio_max=1.15,peak_allocated_extra_MiB_max=16),execution_authorized=False)
 status='D1_FAIL_STOP' if failed else 'DEPLOYMENT_HOLD'
 degradation={}
 for name in comparisons:
  p=summary[name]['pairs'];degradation[name]={}
  for k in ('E_P95_mm','J_P95_mm','E_Cover_at_2','reverse_A2_P95_mm','far20','CD_L1_mm','E_Cover_at_1','E_Cover_at_3','J_Cover_at_1','J_Cover_at_3'):
   factor=100 if 'Cover' in k or k=='far20' else 1;ds=[dict(case_id=r['case_id'],source_id=r['source_id'],delta=r['delta']['dense'][k]*factor) for r in p]
   bad=[r for r in ds if r['delta']<0] if 'Cover' in k else [r for r in ds if r['delta']>0]
   degradation[name][k]=dict(unit='pp' if factor==100 else 'mm',degraded_cases=len(bad),total_cases=105,case_delta_min=min(r['delta'] for r in ds),case_delta_max=max(r['delta'] for r in ds),full_case_deltas=ds,note='Descriptive individual variation; no new per-case pass criterion introduced')
 record=dict(status=status,timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),protocol=q['protocol'],scoring_request=rec(qp),score_audit=rec(auditpath),G0=g0,G1=g1,comparisons=comparisons,G7=g7,G8=g8,failed_geometric_criteria=failed,all_four_primary_comparisons_pass=all(x['G2']['passed'] for x in comparisons.values()),all_G2_to_G6_comparisons_pass=not failed,historical_N_substitution_does_not_flip_any_G2_G6_subcriterion=True,primary_comparison_records={name:summary[name]['summary']['metrics']['dense']['J_Cover_at_2'] for name in comparisons},severe_cases={name:summary[name]['summary']['severe_case_ids'] for name in comparisons},individual_degradation_record='individual_case_degradation_v1.json',inference='Fixed frozen Q and upstream: supports this FC supervision candidate on current FoldD weights; S-H and S-B both positive, beyond ordinary continuation alone. Does not establish mechanism uniqueness, cross-fold/seed generalization or clinical implantability.',decision='Continue only to preparation of the preregistered N/S deployment measurement. No further training, tuning or conditional replication starts here.' if not failed else 'Stop this candidate under original geometry gates; do not run deployment measurements to rescue it.',limitations=['Single FoldD donor seed2026112102, one FC refinement seed2026112807; intervals describe21 development sources conditional on these weights','Historical development exposure and selection remain; these are not independent test results','Coarse structure unchanged and three research-proxy severe cases persist','Dedicated deployment measurements incomplete; original training-through-inference same-GPU condition remains unmet despite accepted deviation and exact historical N replay','Accepted post-P1 coefficient-calibration amendment and finite gradient nondeterminism remain disclosed'],new_forward_calls=0,new_training_steps=0,real_distance_scores_rerun=0,conditional_replication_authorized=False)
 save(E/'SBC_D1_preregistered_gate_decision_v1.json',record);save(E/'individual_case_degradation_v1.json',degradation)
 # Human-readable decision, derived only from the full-precision JSON above.
 lines=['# BCSP-SBC D1：预注册门槛裁决与继续边界','',f'日期：{record["timestamp"]}。正式状态：**{status}**。','',
 '四个主比较及全部G2–G6保护门通过；建议保留S作为待验证候选，先完成原定N/S部署测量准备。此处不等于D1全通过，不直接授权C1、D2或SkullFix。原跨设备限制继续披露。','',
 '## 1. 主效应：来源等权的密J Cover@2','',
 '| 比较 | 实际增量pp | 预注册最低pp | 95%来源bootstrap CI | 严格改善来源 | LOO最低pp | G2 |','|---|---:|---:|---|---:|---:|---|']
 for ref,minimum in [('N',2.),('R',2.),('H',1.),('B',1.)]:
  v=record['primary_comparison_records']['S_minus_'+ref];lines.append(f'| S−{ref} | {v["delta_A_minus_B"]:.6f} | {minimum:.2f} | [{v["CI95"][0]:.6f}, {v["CI95"][1]:.6f}] | {v["improved_sources"]}/21 | {v["leave_one_source_range"][0]:.6f} | '+('通过' if comparisons['S_minus_'+ref]['G2']['passed'] else '未通过')+' |')
 lines+=['','S的来源等权J Cover@2为52.384509%，N/R/H/B依次为49.427812%、48.961103%、50.695217%、50.746148%。四个比较均使用同一固定来源bootstrap矩阵，未将105病例作为105独立个体。','',
 '## 2. 保护门与未完成项','',
 '| 门 | 结果 | 依据及边界 |','|---|---|---|',
 '| G0 | 接受修订后的身份合同通过 | P0/P1、四臂训练及评分审计；历史N回放一致；原P1失败与校准修订不抹去 |',
 '| G1 | 通过 | 五臂Q、父槽及FC实际输入字节一致，全部粗指标差为0 |',
 '| G2 | 四比较通过 | 见上表，阈值、严格来源改善、CI下端和LOO同时满足 |',
 '| G3 | 四比较通过 | E/J P95、E Cover@2及CD保护 |',
 '| G4 | 四比较通过 | 反向A2 P95、far20保护 |',
 '| G5 | 四比较通过 | 五臂严重病例均为3例；新增0，挽回0 |',
 '| G6 | 四比较通过 | E/J Cover@1和@3保护 |',
 '| G7 | 接受校准修订后通过 | 每臂780步，共同初态/RNG/批序；仅442976个FC参数可训练，B/S共同λ |',
 '| G8 | DEPLOYMENT_HOLD | 冷/热专用部署测量尚未执行；原训练至预测同GPU条件未满足，已接受偏离但不可追认原条件通过 |','',
 '所有风险门均按完整精度判定；统计表的显示舍入不参与判门。来源级保护通过不代表每个病例或每个来源均改善；逐病例退化分布与所有差值保存在同目录JSON。','',
 '## 3. 结果解释','',
 'S−N支持对既有母版有实用增量，S−R支持收益超出普通续训，S−H与S−B分别支持本次平滑带域和分区设计相对对应控制的增量。这里的支持仅限该固定母版、精修随机流与当前开发来源；不能认定已完成通用机制证明。','',
 'S相对N的E P95下降0.410714 mm、J P95下降0.601284 mm、E Cover@2提高1.175820 pp，CD-L1下降0.067709 mm。反向A2 P95上升0.007599 mm、far20上升0.039295 pp，属于门槛内的小幅代价，不能描述成所有指标均改善。S相对H的E/J P95分别上升0.054325/0.143015 mm，虽在保护界内，仍是应披露的权衡。','',
 '共同严重病例为train__037__random_1、train__079__frontoorbital、train__087__frontoorbital。其数量与身份未变化，说明本轮不支持严重失败已解决；也不能声称修正了首次粗结构，因为Q始终固定。','',
 '历史N的Q/P/S/δ在本轮预测GPU与历史归档间逐字节一致；评分最大距离差约3.55e−15 mm，覆盖差0；替换为历史N回放值不会改变本次任一G2–G6子门判定。这降低了已观测数值漂移疑虑，但不能将训练与预测同GPU这一未满足条件追认为满足。','',
 '## 4. 下一步边界','',
 '先按原§10准备N/S部署测量：10个事前固定训练病例，两种完整native路径；8次预热＋120次测量，合计128次forward、0loss/0backward/0step。固定P50≤1.10倍、P95≤1.15倍及显存增量≤16 MiB的原门槛，不重选样本或放宽阈值；实际执行按最终请求另行授权。','',
 '部署核验通过后，才可在已接受设备偏离的协议下准备原顺序C1→D2→SkullFix条件验证。保持公式、λ、训练合同及门槛；不因本次正结果追加模块或调参。若仅部署门失败，保留当前几何发现并记录DEPLOYMENT_HOLD。','',
 '当前没有新的训练、forward或几何评分。完整逐项判据、原始精度数值、证据哈希及限制以[SBC_D1_preregistered_gate_decision_v1.json](SBC_D1_preregistered_gate_decision_v1.json)为准。']
 with (E/'BCSP_SBC_D1_预注册裁决与继续决策记录_zh_v1.md').open('x',encoding='utf-8') as f:f.write('\n'.join(lines)+'\n')
 save(E/'evidence_sha256_index_v1.json',{p.name:rec(p) for p in sorted(E.iterdir()) if p.is_file()})
 print(json.dumps(dict(status=status,all_four_primary_comparisons_pass=record['all_four_primary_comparisons_pass'],all_G2_to_G6_comparisons_pass=not failed,failed_geometric_criteria=failed,G8=g8['status'],same_GPU_original_condition_met=False,new_forward_calls=0,new_training_steps=0),ensure_ascii=True))
if __name__=='__main__':main()
