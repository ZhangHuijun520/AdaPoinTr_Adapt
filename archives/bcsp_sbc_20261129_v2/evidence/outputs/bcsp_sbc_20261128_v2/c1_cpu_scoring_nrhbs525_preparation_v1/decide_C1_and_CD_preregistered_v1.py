"""C1 original-gate decision and C/D replication synthesis; frozen evidence only."""
from pathlib import Path
import ast,datetime,hashlib,json,operator
import numpy as np
D=Path(__file__).resolve().parent;BASE=D.parent;E=D/'C1_preregistered_decision_v1'
def load(p):return json.loads(Path(p).read_bytes())
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def exact(r):assert rec(r['path'])==r;return Path(r['path'])
def save(n,v):
 with (E/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
 E.mkdir();qp=D/'SBC_NRHBS_C_CPU_scoring_execution_request_v1.json';assert rec(qp)['sha256']=='f182fd382208951970ef784dc2cb49c9c80178c87bf2befb8b8f3541dc21b287';q=load(qp);protocol=exact(q['protocol'])
 ap=D/'post_score_freeze_audit_v1/formal_score_freeze_receipt_v1.json';audit=load(ap);assert audit['status']=='FORMAL_READONLY_SBC_SCORE525_POST_SCORING_FREEZE_AUDIT_PASS' and audit['request_sha256']==rec(qp)['sha256']
 for r in audit['output_hashes'].values():exact(r)
 for p in [D/'post_score_freeze_audit_v1/evidence_sha256_index_v1.json',BASE/'cpu_scoring_nrhbs525_preparation_v1/D1_preregistered_decision_v1/evidence_sha256_index_v1.json',BASE/'deployment_ns128_preparation_v1/deployment_decision_evidence_sha256_index_v1.json']:
  for r in load(p).values():exact(r)
 ds=BASE/'cpu_scoring_nrhbs525_preparation_v1';dp=ds/'D1_preregistered_decision_v1/SBC_D1_preregistered_gate_decision_v1.json';old=load(dp);deployp=BASE/'deployment_ns128_preparation_v1/deployment_gate_decision_v1.json';deploy=load(deployp)
 assert deploy['status']=='D1_PASS_CONDITIONAL_REPLICATION' and deploy['prior_G0_G7_decision']==rec(dp) and deploy['original_plan']==rec(protocol)
 # Execute only the exact original pure gate functions, without running the D decision main.
 source=ds/'decide_D1_preregistered_v1.py';tree=ast.parse(source.read_bytes());nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('criterion','gate','geometric_checks')];assert len(nodes)==3
 env=dict(ops={'<=':operator.le,'>=':operator.ge,'>':operator.gt});exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),'exec'),env);check=env['geometric_checks']
 summary=load(D/'cpu_scored_once_v1/paired_summary.json');dsummary=load(ds/'cpu_scored_once_v1/paired_summary.json');comparisons={};failed=[];table=[]
 for ref,minimum in [('N',2.),('R',2.),('H',1.),('B',1.)]:
  name='S_minus_'+ref;g=check(summary[name]['summary'],minimum);comparisons[name]=g;assert check(dsummary[name]['summary'],minimum)==old['comparisons'][name]
  failed += [dict(primary_comparison=name,gate=k,criterion=c,**v) for k,r in g.items() for c,v in r['criteria'].items() if not v['passed']]
  for fold,ss,gg in [('C',summary,g),('D',dsummary,old['comparisons'][name])]:
   v=ss[name]['summary'];m=v['metrics']['dense']['J_Cover_at_2'];sev=v['severe_case_ids']
   table.append(dict(fold=fold,comparison=name,J_Cover_at_2_pp=m['delta_A_minus_B'],CI95=m['CI95'],improved_sources=m['improved_sources'],LOO_minimum=m['leave_one_source_range'][0],gates={k:x['passed'] for k,x in gg.items()},severe_reference=len(sev['B']),severe_S=len(sev['A']),new=len(sev['new']),rescued=len(sev['rescued'])))
 matrixp=BASE/'c1_native_nrhbs525_preparation_v1/C1_four_arm_training_matrix_freeze_receipt_v1.json';matrix=load(matrixp);scope=load(exact(q['prediction_scope']));assert scope['training_matrix']==rec(matrixp)
 assert matrix['status']=='FORMAL_R_H_B_S_FOLD_C_FC780_TRAINING_MATRIX_FREEZE_PASS' and matrix['counts']['optimizer_step']==3120
 pairing=load(exact(matrix['pairing']));assert pairing['same_device'] and pairing['same_full_initial_fingerprint'] and pairing['same_saved_starting_RNG'] and pairing['exact780_step_by_step_batch_contents'] and pairing['prescribed_objective_and_monitor_contracts_verified']
 training={}
 for arm,r in matrix['arms'].items():
  a=load(exact(r['audit']));assert a['status']==f'FORMAL_READONLY_{arm}_C_FC780_TRAINING_FREEZE_AUDIT_PASS' and a['measured_final_checkpoint']==scope['checkpoints'][arm] and a['only_FC_changed'] and a['exact780_batch_order']
  rr=load(exact(a['independent_reconstruction']));assert rr['actual_optimizer_four_states_step780'] and rr['actual_checkpoint_CPU_tensor_hashes_match_logged_final_state'];training[arm]=r['audit']
 p0p=BASE/'c1_materialization_preparation_v1/remaining300_preparation_v1/post_collection_freeze_audit_v1/formal_post_collection_freeze_receipt_v1.json';p0=load(p0p);assert p0['status']=='FORMAL_READONLY_FULL315_COLLECTION_FREEZE_AUDIT_PASS' and p0['independent_full315_decision']['joint_cases']==315
 p1p=BASE/'p1_calibration_amendment_v1/post_CUDA_freeze_audit_v1/formal_post_CUDA_freeze_receipt_v1.json';p1=load(p1p);assert p1['admitted_under_user_accepted_amendment'];lam=load(exact(p1['lambda_freeze']))
 cq=load(BASE/'c1_s_c_preparation_v1/SBC_S_C_FC780_execution_request_vtsubp_v1.json');assert cq['bindings']['lambdas']['sha256']==p1['lambda_freeze']['sha256'] and lam['same_BS_coefficient']
 assert audit['historical_score_error_max_mm']==audit['historical_score_error_max_pp']==0 and all(v==0 for v in audit['historical_coordinate_max_abs_normalized'].values())
 assert max(abs(v['delta_A_minus_B']) for s in summary.values() for v in s['summary']['metrics']['coarse'].values())==0 and audit['five_arm_coarse_slots_and_actual_FC_input_bytes_verified']
 # Rebuild S-N using the saved historical-N replay; no distance recomputation.
 by={(r['arm'],r['case_id']):r for r in map(json.loads,(D/'cpu_scored_once_v1/model_scores.jsonl').read_text().splitlines())};history={r['case_id']:r['historical_scores'] for r in map(json.loads,(D/'cpu_scored_once_v1/historical_identity_replay.jsonl').read_text().splitlines())};ids=q['case_ids'];indices=np.load(D/'cpu_scored_once_v1/source_bootstrap_indices.npy',allow_pickle=False)
 hist=dict(metrics=dict(dense={}),severe_case_ids=dict(A=[c for c in ids if by['S',c]['severe_geometry']],B=[c for c in ids if history[c]['severe_geometry']],new=[c for c in ids if by['S',c]['severe_geometry'] and not history[c]['severe_geometry']]))
 for k in by['S',ids[0]]['dense']:
  factor=100 if 'Cover' in k or k=='far20' else 1;v=np.array([np.mean([by['S',c]['dense'][k]-history[c]['dense'][k] for c in ids if by['S',c]['source_id']==src]) for src in q['source_ids']])*factor;leave=(v.sum()-v)/20
  hist['metrics']['dense'][k]=dict(delta_A_minus_B=float(v.mean()),improved_sources=int((v>0 if 'Cover' in k else v<0).sum()),CI95=np.percentile(v[indices].mean(axis=1),[2.5,97.5]).tolist(),leave_one_source_range=[float(leave.min()),float(leave.max())])
 assert check(hist,2.)==comparisons['S_minus_N']
 assert failed
 record=dict(status='C1_FAIL_STOP',protocol=q['protocol'],scoring_request=rec(qp),score_audit=rec(ap),timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),original_pure_gate_source=rec(source),G0=dict(passed=True,status='PASS_UNDER_ACCEPTED_AMENDMENTS',training=training,cache315=rec(p0p),P1=rec(p1p)),G1=dict(passed=True,coarse_and_FC_input_byte_identical=True),comparisons=comparisons,failed_geometric_criteria=failed,G7=dict(passed=True,original_lambda_reused_without_recalibration=True,common_initial_RNG_order780_verified=True,lambda_H=lam['coefficients']['lambda_H']['value'],lambda_band=lam['coefficients']['lambda_band']['value']),G8=dict(status='NOT_RUN_C1_GEOMETRY_FAIL_NO_EXTRA_MEASUREMENT',passed=False,D1_measurement_remains_valid_for_D1_only=True),historical_N_substitution_gate_identity=True,all_G2_to_G6_pass=False,decision='Stop SBC candidate continuation under original conditional-replication rule; do not launch D2, SkullFix, C timing or parameter revisions to rescue C1. Preserve D1 positive evidence. Return paper-candidate work to frozen OASG+LQI.',limitations=['Historical development sources,not independent test data','C/D different mother weights,seeds and source splits;not isolated fold-causal effect or cross-seed variance','C/D train sources overlap42;do not pool them as independent trials','Historical mother-device difference and accepted P1 calibration amendment retained','C1 failure does not prove all partitioned supervision invalid'],new_forward_calls=0,training_steps=0,distance_scores=0)
 save('SBC_C1_preregistered_gate_decision_v1.json',record)
 synthesis=dict(status='SBC_CROSS_FOLD_REPLICATION_NOT_CONFIRMED_STOP',C1_decision=rec(E/'SBC_C1_preregistered_gate_decision_v1.json'),D1_geometry_decision=rec(dp),D1_deployment_decision=rec(deployp),comparisons=table,interpretation='S exceeds R/H/B in J coverage in both folds;C1 does not meet required S-N practical gain and violates J-P95 protection versus N. R continuation degrades C1 J coverage;beating R alone cannot establish utility. D1 success remains intact but does not establish cross-fold reproducibility.',next_allowed='Close SBC and prepare frozen OASG+LQI validation/paper baseline work separately;no automatic experiments',prohibited_follow_on=['D2 SBC training','SkullFix SBC transfer','C1 deployment rescue','lambda/bandwidth/epochs/donor scan'],no_pooling_as_independent=True)
 save('SBC_CD_cross_fold_replication_decision_v1.json',synthesis)
 lines=['# BCSP-SBC：C1预注册判定与C/D跨折复现裁决','','正式裁决：**C1_FAIL_STOP；跨折复现未确认，停止SBC候选的后续条件验证。**','','## 原规则与证据','','严格复用正式计划§9/§11和D1纯判门函数。C折评分冻结审计通过，525行模型、105行历史N回放、105病例/21来源完整。所有粗点和实际FC输入五臂字节一致；历史N坐标和评分误差为0。四臂共同初态/RNG/780批顺序、仅FC更新以及原λ复用已核验。未新增评分、forward或训练。','','## 两折并列结果','','增量均为S减参照；覆盖越高越好。CI为21来源等权bootstrap，不代表跨种子方差。','','| 折 | 比较 | J Cover@2增量pp | 95% CI | 改善来源 | G2 | G3 | G4 | G5 | G6 |','|---|---|---:|---|---:|---|---|---|---|---|']
 for r in table:lines.append('| '+r['fold']+' | '+r['comparison'].replace('_minus_','−')+' | '+f"{r['J_Cover_at_2_pp']:.6f}"+' | '+str([round(x,6) for x in r['CI95']])+' | '+str(r['improved_sources'])+'/21 | '+' | '.join('通过' if r['gates'][k] else '未通过' for k in ('G2','G3','G4','G5','G6'))+' |')
 lines += ['','## C1未通过的原子门槛','','| 比较 | 门 | 判据 | 实际值 | 原阈值 |','|---|---|---|---:|---|']
 for r in failed:lines.append(f"| {r['comparison']} | {r['gate']} | {r['criterion']} | {r['actual']:.12g} | {r['comparison'] if False else r.get('comparison_operator','')} |" if False else '| '+r['primary_comparison']+' | '+r['gate']+' | '+r['criterion']+' | '+str(r['actual'])+' | '+str(r['threshold'])+'（见完整JSON运算符） |')
 lines+=['','## 科研解释与边界','','D1的正结果保持原冻结结论，部署门在已接受设备偏离下已通过。C1仍显示S相对R/H/B的J覆盖增量；但是相对未精修N，实用增量未达标且J P95保护失败。C1 R−N的J覆盖下降说明普通续训控制存在退化，不能只凭S超过R宣布优于原生基座。','','两折所有五臂严重病例数量分别保持D=3、C=2，无新增亦无挽回，不能声称解决严重失效。粗结构固定，不能将本轮收益归因为粗点定位改善。','','按计划§11：任一条件阶段失败停止后续，不以另一折补救。因此不准备D2、SkullFix或C折部署测量，不扫描λ/带宽/轮数、不解冻LQI、不重选母版。下一步正式收束SBC，保留D1及相对训练控制的机制证据，另行准备OASG+LQI的论文验证工作。','','C/D对应不同母版、seed与来源划分，训练来源重叠42例；不能合并成独立试验，也不能从此隔离出“折”或“种子”的单一因果效应。保留已接受校准修订、有限梯度非确定性和历史母版跨设备限制。STOP只否定本轮冻结候选满足预注册晋级标准，不能外推为所有分区监督无效。','','## 可核验记录','','- `SBC_C1_preregistered_gate_decision_v1.json`：完整原子判据、实测值及证据哈希。','- `SBC_CD_cross_fold_replication_decision_v1.json`：两折并列表和停止边界。']
 with (E/'BCSP_SBC_C1与CD跨折复现_正式裁决记录_zh_v1.md').open('x',encoding='utf-8') as f:f.write('\n'.join(lines)+'\n')
 save('evidence_sha256_index_v1.json',{p.name:rec(p) for p in sorted(E.iterdir()) if p.is_file()})
 print(json.dumps(dict(status=record['status'],failed=failed,cross_fold=synthesis['status'],new_model_calls=0),ensure_ascii=False))
if __name__=='__main__':main()
