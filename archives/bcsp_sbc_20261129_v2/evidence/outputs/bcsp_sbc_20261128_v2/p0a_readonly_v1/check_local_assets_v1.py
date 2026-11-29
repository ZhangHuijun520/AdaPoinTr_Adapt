"""Read existing local assets and AST only; no model construction/forward/gradient/test."""
from pathlib import Path
import ast,hashlib,json
import numpy as np
d=Path(__file__).resolve().parent;R=d.parents[2];ej=R/'outputs/bcsp_ejtc_20261127_v2'
load=lambda p:json.loads(p.read_bytes());h=lambda raw:hashlib.sha256(raw).hexdigest()
def record(p):return dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=h(p.read_bytes()))
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2)
q=load(R/'outputs/bcsp_oasg_20261124_v1/seed2_training_v1/OASG_seed2_A_D_training_execution_request_v1.json')
audit=load(R/'outputs/bcsp_oasg_20261124_v1/seed2_training_v1/seed2_A_D_formal_post_training_pair_freeze_receipt_v1.json')
meta=load(d/'donor_weight_metadata_v1.json');assert meta['run_identity']==dict(variant='A',fold='D',seed=2026112102) and meta['epoch']==99 and meta['updates']==3900
assert audit['completion']['checkpoint_sha256']==meta['sha256'] and audit['model_construction']['total_parameters']==39907012
mapping=load(R/'outputs/p1pub/archives/bcsp_ejtc_20261128_v1/dependency_source_mapping_v1.json');lookup={r['remote_path']:R/r['archived_path'] for r in mapping}
lookup[q['implementation']['oasg_entry']['path']]=R/'outputs/bcsp_oasg_20261124_v1/seed2_training_v1/bcsp_oasg_entry_seed2_v1.py'
sources=[]
for k,r in q['implementation'].items():
 p=lookup[r['path']];assert p.stat().st_size==r['bytes'] and h(p.read_bytes())==r['sha256'];sources.append(dict(key=k,remote_path=r['path'],**record(p)))
model=R/'outputs/bcsp_publish_20261104_v2/models/AdaPoinTr.py';chamfer=R/'work/PoinTr_mamba_v12_dev/extensions/chamfer_dist/__init__.py';runtime=lookup[q['implementation']['training_runtime']['path']]
assert h(model.read_bytes())=='1f3eb07ad0c3e2f78756682dcb273d745939dc7efda5563c6528915d6d89a1d4'
assert h(chamfer.read_bytes())=='6456934164750c2d326236effe4827dc37c77a7d6d915d3c28fa65a90a9b1c50'
tree=ast.parse(model.read_bytes());layer=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='SimpleRebuildFCLayer');ada=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='AdaPoinTr')
methods={n.name:n for n in ada.body if isinstance(n,ast.FunctionDef)}
snippets={k:ast.get_source_segment(model.read_text(),methods[k]) for k in ('build_loss_func','get_fine_loss_components','get_loss','forward')}
assert 'loss_coarse + loss_fine' in snippets['get_loss'] and 'return loss_denoised, loss_recon' in snippets['get_loss']
assert 'relative_xyz + coarse_point_cloud.unsqueeze(-2)' in snippets['forward']
static=lookup[q['static_config']['path']];assert record(static)['sha256']==q['static_config']['sha256'];cfg=load(static)['model']
assert (cfg['denoise_weight'],cfg['fine_coverage_weight'],cfg['fine_local_weight'],cfg['decoder_type'])==(0,1,0,'fc')
rt=runtime.read_text();assert 'sparse, dense = model.get_loss' in rt and "'loss_denoise': float(sparse.detach())" in rt
fc=dict(module='decode_head',complete_input='actual reduce_map output H, Bx256x384',within_head='max over 256 tokens, concatenate broadcast max and token: Bx256x768; Linear768->512, GELU, dropout0, Linear512->96; reshape Bx256x32x3',consumer='relative_xyz + Q.unsqueeze(-2), then parent-major flatten Bx8192x3',trainable_state_keys=meta['FC_keys'],trainable_parameters=442976,trainable_fraction=442976/39907012,FC_buffers=[],frozen_modules=['base_model encoder/OASG/LQI','increase_dim','reduce_map'],exact_runtime_input_capture_verified=False)
loss=dict(L0='CD_L1(Q,G) + CD_L1(P,G)',CD='0.5*(mean Euclidean prediction->GT + mean Euclidean GT->prediction)',coarse_term='nonzero active call retained in L0; constant w.r.t. FC parameters under frozen Q',denoise='disabled 0; first get_loss return',local_fine='disabled 0',backend='frozen Python implementation uses cdist**2, min then sqrt; actual future backend still requires CUDA check',log_names=dict(loss_sparse='denoise return, not coarse',loss_dense='loss_recon = coarse + fine',loss_reconstruction='same combined reconstruction'),training_to_eval_bridge='Native eval returns (Q,P), but get_loss requires length4/5 training tuple; isolated future loss bridge must preserve exact original objective without running stochastic train branch',numeric_equivalence_verified_here=False,source=record(model),chamfer=record(chamfer),runtime=record(runtime),static_config=record(static))
save(d/'FC_and_actual_L0_static_contract_v1.json',dict(FC=fc,loss=loss,source_bindings=sources,selected_snippets=snippets))
geo=R/'outputs/cranial_bcsp_geov1_20261024';foldpath=geo/'consolidated_binding_v1/fold_binding.json';manifestpath=geo/'real_data_qc_v1/manifest_8192.jsonl'
assert record(foldpath)['sha256']==q['fold']['sha256'] and record(manifestpath)['sha256']==q['point_manifest']['sha256']
fold=load(foldpath)['folds']['D'];ids=fold['train_case_ids'];assert len(ids)==315 and len(fold['train_sources'])==63 and len(fold['dev_case_ids'])==105 and not set(ids)&set(fold['dev_case_ids'])
pointrows={r['case_id']:r for r in map(json.loads,manifestpath.read_bytes().splitlines())}
labelmanifest=ej/'p0b_full315_v1/label_manifest_v1.json';labels=load(labelmanifest)['cases'];assert {r['case_id'] for r in labels}==set(ids)
tablepath=ej/'d1_j_d_preparation_v1/J_D_label_table_v1.json';table=load(tablepath);assert h(labelmanifest.read_bytes())==table['label_manifest_sha256']
verified=[];recovery=[]
for row in labels:
 cid=row['case_id'];pr=pointrows[cid];point=geo/'real_data_qc_v1'/pr['point_path'];lab=ej/row['label_path'];rp=ej/row['record_path']
 assert h(point.read_bytes())==pr['sha256'] and h(lab.read_bytes())==row['label_sha256'] and h(rp.read_bytes())==row['record_sha256']
 proof=load(rp);assert proof['ordered_target_byte_match'] is True and proof['normalization']==pr['normalization'] and proof['target_ordered_fp32_sha256']==row['target_sha256']==pr['target_array_sha256']
 with np.load(point,allow_pickle=False) as z:target=z['implant'];partial=z['partial']
 assert target.shape==partial.shape==(8192,3) and target.dtype==partial.dtype==np.float32 and np.isfinite(target).all() and np.isfinite(partial).all() and h(target.tobytes())==row['target_sha256']
 with np.load(lab,allow_pickle=False) as z:
  assert set(z.files)=={'labels_G','face_index','face_key','is_fov'};v=z['labels_G'];fk=z['face_key'];fi=z['face_index']
  assert v.shape==(8192,) and v.dtype==np.uint8 and set(np.unique(v))=={0,1} and h(v.tobytes())==proof['labels_sha256']
  assert fk.shape==(8192,5) and h(fk.tobytes())==proof['face_key_sha256'] and h(fi.tobytes())==proof['face_index_sha256']
  assert int((v==0).sum())==row['n_E']>=32 and int((v==1).sum())==row['n_J']>=32
 lr=table['cases'][cid]['labels'];assert [lr['bytes'],lr['sha256']]==[lab.stat().st_size,h(lab.read_bytes())]
 verified.append(dict(case_id=cid,source_id=row['source_id'],target_sha256=row['target_sha256'],labels=record(lab),record=record(rp),point=record(point),n_E=row['n_E'],n_J=row['n_J']))
 recovery.append(dict(case_id=cid,local_file=str(lab.resolve()),bytes=lr['bytes'],sha256=lr['sha256'],old_remote_path=lr['path'],old_path_deleted_by_exact753_cleanup=True,proposed_SBC_target=None))
save(d/'D315_label_point_identity_readonly_v1.json',dict(status='LOCAL315_LABEL_TARGET_ROWS_AND_COORDINATES_PASS',cases=315,sources=63,target_rows=2580480,files=verified,raw_segmentation_replay_repeated=False,new_geometry_or_model_computation=False))
orderpath=R/'outputs/cranial_bcsp_scq_foldC_training_preparation_20261113_v1/shared_order_foldD_seed0_v1.json'
if not orderpath.exists():
 matches=list((ej/'d1_j_d_preparation_v1/post_training_freeze_audit_v1/evidence').glob('order_plan.json'));orderpath=matches[0]
assert h(orderpath.read_bytes())==q['order']['sha256'];order=load(orderpath)
save(d/'label_recovery_candidates_v1.json',dict(status='LOCAL_ONLY_NO_TRANSPORT_FROZEN',files=315,bytes=sum(r['bytes'] for r in recovery),labels=recovery,reason='Former EJTC label targets were deleted; reuse verified local bytes under a new SBC-specific mapping after separate authorization'))
save(d/'P0a_local_readonly_delta_receipt_v1.json',dict(status='P0A_LOCAL_ASSET_DELTA_PASS_WITH_LOSS_REPORT_CORRECTION',donor=meta['sha256'],FC_trainable_parameters=442976,train_cases=315,train_sources=63,dev_cases=105,dev_sources=21,verified_target_rows=2580480,old_D_training_order=record(orderpath),SBC_new20epoch_order_generated=False,sources_verified=len(sources),labels_to_restore=315,server_operations=0,model_constructed=False,forward_calls=0,loss_calls=0,backward_calls=0,optimizer_steps=0,unresolved=['Real FC hook/cache/native numerical equivalence pending implementation/CPU and separately authorized CUDA','Band support and TV unmeasured; lambda_H and lambda_band undetermined','Actual runtime and new server target identity not checked; no transport or execution request generated'],correction='EJTC report had inferred absent coarse loss from loss_sparse=0; frozen get_loss and runtime show loss_sparse is denoise and loss_dense is coarse+fine. Preserve original scientific decision, issue correction before SBC loss bridge implementation.'))
print(json.dumps(dict(status='P0A_LOCAL_ASSET_DELTA_PASS_WITH_LOSS_REPORT_CORRECTION',FC_parameters=442976,labels_verified=315,model_calls=0,server_operations=0)))
