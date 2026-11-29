"""Bind existing local scoring assets and implementation scope; never scores cases."""
from pathlib import Path
import hashlib,json,datetime

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
D=PROJECT/'outputs/bcsp_sbc_20261128_v2/c1_cpu_scoring_nrhbs525_preparation_v1'
sha=lambda b:hashlib.sha256(b).hexdigest()
def rec(p):
    p=Path(p);assert p.is_file() and not p.is_symlink()
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def write(n,v):
    with (D/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def bound(r):assert rec(Path(r['path']))==r;return r

D.mkdir(exist_ok=False)
scopepath=HERE/'SBC_NRHBS_C_native525_scope_v2.json';scope=json.loads(scopepath.read_bytes())
localpath=HERE/'local_download_verification_v1/local_download_verification_receipt_v1.json'
local=json.loads(localpath.read_bytes());assert local['status']=='SBC_NATIVE525_LOCAL_DOWNLOAD_AND_ALL_MEMBERS_VERIFIED'
auditpath=HERE/'post_prediction_freeze_audit_v1/formal_post_prediction_freeze_receipt_v1.json'
assert rec(auditpath)['sha256']==local['formal_remote_audit_sha256']
backup=Path(local['backup_directory'])
for r in local['files']:assert rec(backup/r['name'])==dict(path=str((backup/r['name']).resolve()),bytes=r['bytes'],sha256=r['sha256'])
oldpath=PROJECT/'outputs/bcsp_ejtc_20261127_v2/cpu_scoring_rtj315_v1/EJTC_RTJ_D_CPU_scoring_execution_request_v1.json'
old=json.loads(oldpath.read_bytes());hist_request=PROJECT/'outputs/bcsp_oasg_20261124_v1/p7_cpu_scoring_v1/OASG_BA_C_CPU_scoring_execution_request_v1.json';hq=json.loads(hist_request.read_bytes());indexrec=bound(hq['case_index']);index=json.loads(Path(indexrec['path']).read_bytes())
assert [r['case_id'] for r in index['cases']]==scope['case_ids']
refs=[]
for c,r in zip(index['cases'],scope['inputs']):
    assert c['source_id']==r['source_id'] and c['normalization']==r['normalization'] and c['normalization_source']=='defective_bbox'
    assert c['point_file']['sha256']==r['input']['sha256'] and c['point_file']['bytes']==r['input']['bytes']
    for k in ('reference','point_file'):refs.append(bound(c[k]))
assert len(refs)==210
for k in ('scorer','metrics'):bound(old[k])
hist_audit=bound(scope['historical_N_reference'])
hist_request=PROJECT/'outputs/bcsp_oasg_20261124_v1/p7_cpu_scoring_v1/OASG_BA_C_CPU_scoring_execution_request_v1.json'
hq=json.loads(hist_request.read_bytes());hist_archive=bound(hq['archive'])
assert hq['case_index']==indexrec
history_output=Path(hq['output'])
history_files=[rec(p) for p in sorted(history_output.iterdir()) if p.is_file() and p.suffix in ('.json','.jsonl')]
assert history_files
protocol=PROJECT/'outputs/BCSP-SBC_阶段隔离分区带域覆盖监督_正式实验计划_2026-11-28_v2.md'
contract=dict(status='SCORING_SCOPE_PREPARED_REQUIRES_SEPARATE_IMPLEMENTATION_CPU_VALIDATION_AND_P3',execution_authorized=False,executable_request=False,entry=None,
    prediction_request_sha256=local['request_sha256'],prediction_scope=rec(scopepath),prediction_freeze=rec(auditpath),local_download_verification=rec(localpath),
    archive=rec(backup/'SBC_NRHBS_C_native525.tar.gz'),member_listing=rec(backup/'archive_members.json'),archive_checksum=rec(backup/'SBC_NRHBS_C_native525.tar.gz.sha256'),listing_checksum=rec(backup/'archive_members.json.sha256'),
    arms=['N','R','H','B','S'],fold='C',case_ids=scope['case_ids'],source_ids=sorted({r['source_id'] for r in scope['inputs']}),
    counts=dict(model_rows=525,case_pairs=105,sources=21,stage_values=1050,primary_comparisons=4,descriptive_comparisons=3,bootstrap_replicates=2000),
    primary_comparisons=['S_minus_N','S_minus_R','S_minus_H','S_minus_B'],descriptive_comparisons=['R_minus_N','H_minus_R','B_minus_R'],
    bootstrap=dict(generator='PCG64',seed=2026112811,replicates=2000,source_count=21,unit='source mean of five equal-weight defects',same_indices_for_all_comparisons=True,percentiles=[2.5,97.5],leave_one_source_out=True),
    protocol=rec(protocol),case_index=indexrec,scorer=old['scorer'],metrics=old['metrics'],reference_and_point_bindings=refs,
    historical_N=dict(score_audit=rec(PROJECT/'outputs/bcsp_oasg_20261124_v1/p7_cpu_scoring_v1/OASG_BA_C_formal_post_score_freeze_receipt_v1.json'),prediction_arm='A',donor_seed=2026112101,prediction_audit=hist_audit,archive=hist_archive,scoring_request=rec(hist_request),scored_evidence=history_files,coordinate_row_identity='PENDING',same_kernel_metric_replay='PENDING',severe_identity='PENDING'),
    score_contract=dict(original_score_prediction_unchanged=True,world_mm=True,normalization='frozen C-only center and scale',forward_surface='A1 area-weighted E/J',reverse='frozen A2 reference',thresholds_mm=[1,2,3],far20='strict >20 mm',severe='dense E P95 >20 mm OR dense J Cover@2 ==0',alignment=False,point_filtering=False,gate_decision=False,extra_shared_control_rows=0),
    numerical_identity=dict(preexisting_metric_tolerance_mm=1e-4,preexisting_coverage_far20_tolerance_pp=1e-4,severe_case_lists_must_match=True,coarse_and_FC_input_byte_identity_already_verified=True,historical_N_validation_must_precede_candidate_result_interpretation=True,no_tolerance_relaxation_from_results=True),
    proposed_limits=dict(wall_seconds=3600,RSS_bytes=8589934592,output_bytes=2147483648),numeric_versions=old['numeric_versions'],
    required_adaptation=['C-specific five-arm scope/manifest,seed2101 and historical OASG C score-request schema binding; neither EJTC nor SBC D entry may be run unchanged','Preserve original geometry kernels and existing endpoints; add E/J Cover@1/3 and other preregistered descriptions by reusing existing distances','Seven source-paired summaries using one frozen seed2026112811 bootstrap matrix and source LOO','Historical N coordinate/row/metric/severe replay and five-arm fixed-coarse identity; no new model forward','Artificial CPU authorization/count/sign/pp-unit/identity/tie/threshold/failure/resource regressions and bounded P3 before final executable request'],
    cross_device_deviation_retained=True,original_training_to_inference_same_GPU_criterion_met=False,real_prediction_distance_scores=0,new_forward_calls=0,scoring_started=False)
write('SBC_NRHBS_C_CPU_scoring_scope_preparation_v1.json',contract)
write('scoring_asset_preparation_receipt_v1.json',dict(status='SBC_NATIVE525_LOCAL_SCORING_ASSETS_VERIFIED_SCOPE_PREPARED',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),archive_members_verified=530,predictions=525,case_pairs=105,sources=21,reference_and_point_files_hashed=210,original_scorer=old['scorer'],original_metrics=old['metrics'],historical_archive=hist_archive,scope=rec(D/'SBC_NRHBS_C_CPU_scoring_scope_preparation_v1.json'),historical_scores_not_interpreted=True,executable_request_created=False,real_prediction_distance_scores=0,new_forward_calls=0,scoring_started=False))
print(json.dumps(dict(status='SCORING_ASSETS_AND_SCOPE_PREPARED_NOT_EXECUTABLE',reference_point_files=210,model_rows=525,stage_values=1050,comparisons=7,bootstrap_seed=2026112811,real_scores=0)))
