from pathlib import Path
import json,hashlib,ast,time,datetime
R=Path(__file__).resolve().parent.parent;T=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1';O=T/'r_c_final_preparation_v1';F=O/'pending_request_v1'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,x):
 with p.open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False,allow_nan=False)
q=json.loads((O/'R_C_candidate_request_v1.json').read_bytes());cpu=json.loads((O/'CPU_final_receipt_v4.json').read_bytes());ready=json.loads((O/'group_readonly_v1/whole_group_readiness_receipt_v1.json').read_bytes());assert cpu['status']=='PASS' and cpu['tests']==15 and ready['status']=='PASS_READONLY_WHOLE_GROUP_TRAINING_PREPARATION'
assert time.time()+72000<=1796227140 and ready['resources']['free_bytes']>=20132659200 and ready['local_free_bytes']>=38654705664
payload=json.loads((O/'candidate_payload_sources_v1.json').read_bytes())['files']
for r in payload:
 p=Path(r['local']);v=rec(p);r.update(bytes=v['bytes'],sha256=v['sha256'])
 for k,b in q['bindings'].items():
  if b['path']==r['remote']:b.update(bytes=r['bytes'],sha256=r['sha256'])
 if p.suffix=='.py':ast.parse(p.read_bytes())
# All restored legacy auxiliary source bytes must equal the historical immutable bindings.
old=json.loads((R/'outputs/bcsp_sbc_20261128_v2/c1_training_preparation_v1/SBC_R_C_FC780_execution_request_vtsubp_v1.json').read_bytes())
for k in ('native','constructor','capture','adapter','loss','launcher'):
 assert (q['bindings'][k]['bytes'],q['bindings'][k]['sha256'])==(old['bindings'][k]['bytes'],old['bindings'][k]['sha256'])
# Final artifacts are exactly the sources tested; no late production edits.
for name in ('ncp_R_C_training_entry_v1.py','ncp_training_data_v1.py'):
 assert (O/name).read_bytes()==(O/'payload_v1'/name).read_bytes()
# Preserve finite model source reads, both mothers and all630 reference/input hashes.
q['reused_assets']=ready['reused_assets'];assert len({r['path'] for r in q['reused_assets']})==len(q['reused_assets'])
q['readiness']=dict(status='PASS_READONLY_PREPARATION_REVALIDATION_REQUIRED_BEFORE_INSTALL_AND_EXECUTION',evidence=rec(O/'group_readonly_v1/whole_group_readiness_receipt_v1.json'),server_epoch=ready['resources']['epoch'],free_bytes=ready['resources']['free_bytes'],required_staged_bytes=20132659200,local_free_bytes=ready['local_free_bytes'],same_GPU_reservation_previously_explicitly_confirmed=True,current_idle_snapshot_is_not_future_availability_guarantee=True,all_new_targets_absent=True)
q['evidence']=dict(CPU=rec(O/'CPU_final_receipt_v4.json'),CPU_script=rec(O/'verify_final_training_CPU_v1.py'),reference630=rec(T/'reference550_materialization_preparation_v1/post_materialization_freeze_audit_v1/formal_materialization_freeze_receipt_v1.json'),CUDA_weighted_graph=rec(T.parent/'p1_cuda_preparation_v1/weighted_graph_preparation_v1/post_CUDA_freeze_audit_v1/formal_weighted_CUDA_freeze_audit_receipt_v1.json'),matrix=rec(T/'NCP_twofold_shared_training_contract_v1.json'),storage=rec(T/'staged_archive_peak_storage_plan_v1.json'),reservation=rec(T/'group_budget_and_reservation_v1.json'))
q['qualification']='Final local entry and15 artificial CPU contracts pass. Audited C/D315 references bound. Real training not performed. Minimum payload sources frozen; transport and non-overwrite install remain separate. Exact request hash execution authorization required.'
F.mkdir(exist_ok=False);qp=F/'NCP_R_C_FC780_execution_request_v1.json';save(qp,q);v=rec(qp);payload.append(dict(local=str(qp),remote=q['control_paths'][0],bytes=v['bytes'],sha256=v['sha256']));assert len(payload)==22
save(F/'future_payload_sources_v1.json',dict(status='FROZEN_LOCAL_SOURCES_NO_TRANSPORT_YET',files=payload,files_count=22,new_directories=[q['install_root']],reused_assets=q['reused_assets'],output_must_remain_absent=q['output'],server_writes=0,installation_authorized=False,training_authorized=False))
p3=dict(status='P3_PASS_FINAL_R_C_REQUEST_FROZEN_NOT_EXECUTED',request=rec(qp),CPU=rec(O/'CPU_final_receipt_v4.json'),CPU_script=rec(O/'verify_final_training_CPU_v1.py'),sources=[rec(O/n) for n in ('ncp_R_C_training_entry_v1.py','ncp_training_data_v1.py')],reference630=q['evidence']['reference630'],audited_index=q['bindings']['reference_index'],source_manifest=q['bindings']['manifest'],readiness=q['readiness'],counts=q['counts'],payload_files=22,new_install_directories=1,restored_frozen_legacy_helpers=6,reused_asset_files=len(q['reused_assets']),all_new_payload_hashes_rechecked=True,initial_authority=q['bindings']['initial_rng'],scientific_changes=False,lambda_recalibration=False,real_training_steps=0,GPU_forward_calls=0,remote_writes=0,installation=False,execution=False,prior_CPU_failures_preserved=['CPU_final_receipt_v1.json','CPU_final_receipt_v2.json','CPU_final_receipt_v3.json'],CPU_fixture_repairs=['D historical order lacks fold/content-key fields: explicitly bind D identity and independently derive expected content keys from frozen historical D assets. R_C historical stored content keys unchanged.','Windows artificial entry test substitutes POSIX statvfs and normalizes fake donor/Chamfer path identity. Production identity/guards unchanged.'],limitations=q['device_limitations'],next='Freeze22-file minimal transport/non-overwrite mapping; upload readonly verification, separately authorized install/formal audit, then separate exact-hash R_C execution authorization.',created_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
save(F/'P3_R_C_final_training_preparation_receipt_v1.json',p3)
summary=f"""# NCP R_C 最终训练入口与待授权请求冻结记录

状态：本机实施、人工CPU验证及整组只读就绪核验通过；未安装、未训练。

## 冻结范围

- 只准备C折R臂，780次FC forward、780次L0、780次backward、780次AdamW step、6240次暴露、60个丢弃位置；完整模型forward、评价、BNCal均为0。
- C/D各315例，共630例正式参考索引SHA256：`{q['bindings']['reference_index']['sha256']}`。80例旧批文件按精确slot复用；550例逐例NPZ读取；训练时不重新生成教师或距离参考。
- C母版完整状态与原生FC四张量共同初态逐字节核验；恢复冻结的Python、NumPy、Torch CPU/CUDA RNG，不以运行时seed重生成结果为初态权威。
- C折原780个内容键逐项保持。D折历史账本没有内容键字段，本次仅以其冻结资产独立派生键并核对恢复输入；后续D入口仍需单独准备。
- λband=.00398726344172444；λNCP=.09999999403953552。R只用L0；S/K/T的公式、训练及执行均无新增授权。

## 验证与边界

人工CPU验证15/15通过。覆盖两种参考格式、mask完整性、精确哈希授权、冻结RNG恢复、项目读取/写入隔离，以及实际训练入口在纯人工数据上完成2步后注入故障并停止、不保存最终权重。未加载真实病例数组或权重，未调用CUDA，未进行真实训练。此前三个CPU失败回执保留。

服务器只读验证1190个输入/参考实体文件及完整构造链等依赖；当前GPU为o1g2ql上的4090D，UUID `{q['identity']['gpu_uuid']}`，驱动570.190，检查时显存1MiB。服务器空闲{ready['resources']['free_bytes']/1024**3:.3f}GiB，高于18.75GiB分时峰值要求；本机空闲{ready['local_free_bytes']/1024**3:.2f}GiB。安装和执行前必须重新核验。

保留同GPU累计6小时训练/预测预留、整组20小时预算、北京时间2026-12-02 23:59截止。C折完成后须先本机归档核验，再另行授权精确清理并核验空间，才可转入D折；每臂2GiB、操作空闲底线4GiB不变。

六份已清理的历史SBC辅助源码将从本机冻结副本恢复到新的NCP目录，不覆盖旧目录，不修改源码。最小待运输载荷为22文件、1个新安装目录，约{sum(r['bytes'] for r in payload)/1024**2:.2f}MiB。运输包和安装映射尚未生成。

## 请求

`NCP_R_C_FC780_execution_request_v1.json`

SHA256：`{v['sha256']}`

此记录不授权安装或训练。下一步仅冻结运输包及不覆盖安装映射；执行仍需完整请求哈希单独授权。CPU通过及既有CUDA证据均不代表本次训练成功或科研效果改善。
"""
(F/'NCP_R_C_最终训练准备与P3记录_zh_v1.md').write_text(summary,encoding='utf-8')
print(json.dumps(dict(status=p3['status'],request=rec(qp),payload_files=22,reused_assets=len(q['reused_assets']),CPU_tests=15,server_free_GiB=ready['resources']['free_bytes']/1024**3),ensure_ascii=False))
