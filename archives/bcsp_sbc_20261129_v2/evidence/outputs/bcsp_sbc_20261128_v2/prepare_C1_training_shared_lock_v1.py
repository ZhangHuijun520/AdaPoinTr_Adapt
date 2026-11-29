"""CPU-only C-fold shared state/RNG/order/lambda lock; no model construction/forward."""
from pathlib import Path
import copy,hashlib,json,os
import numpy as np
import torch
B=Path(__file__).resolve().parent;C=B/'c1_materialization_preparation_v1';O=B/'c1_training_preparation_v1';A=C/'remaining300_preparation_v1/post_collection_freeze_audit_v1';P=C/'cache_readback_request_v2/post_collection_freeze_audit_v2';OLD=B/'d1_training_preparation_v1'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def put(n,v):
 with (O/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 assert os.environ['CUDA_VISIBLE_DEVICES']=='-1' and not torch.cuda.is_initialized()
 a=load(A/'formal_post_collection_freeze_receipt_v1.json');assert a['status']=='FORMAL_READONLY_FULL315_COLLECTION_FREEZE_AUDIT_PASS' and a['independent_full315_decision']['joint_cases']==315
 for r in load(A/'audit_complete_evidence_sha256_index_v2.json')['files']:assert rec(Path(r['path']))==r
 q=load(C/'remaining300_preparation_v1/SBC_C1_remaining300_execution_request_vtsubp_v1.json');pq=load(C/'cache_readback_request_v2/SBC_C1_pilot15_execution_request_vtsubp_v2.json')
 completion=load(A/'downloaded/completion.json');donor=completion['state_before'];assert donor==completion['state_after']==load(P/'downloaded/completion.json')['state_before']
 assert sha(json.dumps(donor['state'],sort_keys=True,separators=(',',':')).encode())==q['mother_full_state_map_sha256']
 O.mkdir(exist_ok=False);ids=q['canonical_case_ids_315'];rows={r['case_id']:r for r in q['cases']+pq['cases']};assert set(rows)==set(ids) and len(ids)==315
 originals={r['case_id']:r for r in load(C/'label_replay_v1/C315_label_manifest_v1.json')['cases']};snap={r['relative_path']:r for r in load(A/'artifact_snapshot_after.json')['files']};pilot={r['case_id']:r for r in q['pilot']['caches']}
 cases=[];local=[]
 for cid in ids:
  row=copy.deepcopy(rows[cid]);source=originals[cid];p=(P/'downloaded' if cid in pilot else A/'downloaded')/(cid+'.npz');rr=rec(p)
  remote={k:pilot[cid][k] for k in ('path','bytes','sha256')} if cid in pilot else dict(path=q['output']+'/'+p.name,bytes=snap[p.name]['bytes'],sha256=snap[p.name]['sha256'])
  assert rr['bytes']==remote['bytes'] and rr['sha256']==remote['sha256']
  for key in ('point','labels'):assert rec(Path(source[key]['path']))==source[key] and (source[key]['bytes'],source[key]['sha256'])==(row[key]['bytes'],row[key]['sha256'])
  with np.load(p,allow_pickle=False) as z:arr={k:z[k] for k in ('H','Q','P0')}
  with np.load(source['point']['path'],allow_pickle=False) as z:g=z['implant'];x=z['partial']
  with np.load(source['labels']['path'],allow_pickle=False) as z:lab=z['labels_G']
  assert arr['H'].shape==(256,384) and arr['Q'].shape==(256,3) and arr['P0'].shape==g.shape==(8192,3)
  assert all(v.dtype==np.float32 and np.isfinite(v).all() for v in [*arr.values(),g,x]) and lab.dtype==np.uint8 and lab.shape==(8192,)
  assert sha(g.tobytes())==row['target_sha256'] and sha(x.tobytes())==row['partial_sha256'] and sha(lab.tobytes())==row['labels_array_sha256']
  row.update(cache=remote,array_hashes={k:sha(v.tobytes()) for k,v in arr.items()});cases.append(row);local.append(dict(case_id=cid,cache=rr,point=source['point'],labels=source['labels']))
 put('C1_training_asset_manifest_v1.json',dict(status='ALL315_C_FROZEN_TRAINING_ASSETS_VERIFIED',fold='C',cases=cases,canonical_case_ids=ids,development_cases_included=False))
 put('C1_local_asset_sources_v1.json',dict(cases=local))
 # Reuse only the already frozen numeric permutations, never the D case names.
 dorder=load(OLD/'D1_shared_order_v1.json');matrix=copy.deepcopy(dorder['permutations_20x315']);assert len(matrix)==20
 byid={r['case_id']:r for r in cases};steps=[];drops=[];keys=[]
 def key(batch):
  return sha(json.dumps([dict(case_id=cid,source_id=byid[cid]['source_id'],cache=byid[cid]['cache']['sha256'],H=byid[cid]['array_hashes']['H'],Q=byid[cid]['array_hashes']['Q'],G=byid[cid]['target_sha256'],labels=byid[cid]['labels_array_sha256']) for cid in batch],sort_keys=True,separators=(',',':')).encode())
 for epoch,perm in enumerate(matrix):
  assert sorted(perm)==list(range(315));drops.append(dict(epoch=epoch,indices=perm[312:],case_ids=[ids[i] for i in perm[312:]]))
  for b in range(39):
   ix=perm[b*8:(b+1)*8];batch=[ids[i] for i in ix];steps.append(dict(step=len(steps)+1,epoch=epoch,batch_index=b,indices=ix,case_ids=batch));keys.append(key(batch))
 assert len(steps)==780 and len(keys)==780
 put('C1_shared_order_v1.json',dict(status='FROZEN_COMMON_C_ORDER_FOR_R_H_B_S',fold='C',seed=2026112807,algorithm=dorder['algorithm'],generator_torch_version=dorder['generator_torch_version'],generator_device='cpu',runtime_must_not_regenerate=True,numeric_permutation_source=rec(OLD/'D1_shared_order_v1.json'),numeric_permutations_identical_to_D=True,C_case_bindings_recomputed=True,canonical_case_ids=ids,permutations_20x315=matrix,steps=steps,drops=drops,batch_content_sha256_by_step=keys,batch_size=8,epochs=20,updates=780,exposures=6240,drops_count=60))
 mother=load(B/'c1_p0a_local_readonly_v1/C1_mother_metadata_v1.json')['checkpoint'];assert rec(Path(mother['path']))==mother and mother['sha256']==q['checkpoint']['sha256']
 ck=torch.load(mother['path'],map_location='cpu',weights_only=True);state=ck['base_model'];assert set(state)==set(donor['state'])
 for name,t in state.items():assert sha(t.detach().cpu().contiguous().numpy().tobytes())==donor['state'][name]
 fc={n:t.detach().cpu().clone() for n,t in state.items() if n.startswith('decode_head.')};assert len(fc)==4 and sum(t.numel() for t in fc.values())==442976
 with (O/'C1_common_FC_CPU_state_v1.pth').open('xb') as f:torch.save(dict(FC=fc,mother=mother,starting_RNG_sha256=donor['rng'],note='CPU FC tensor archival only; actual CUDA RNG bytes must be saved at separately authorized R_C startup.'),f)
 put('C1_shared_initial_state_v1.json',dict(status='FROZEN_C_MOTHER_AND_ACTUAL_C_COLLECTION_START_FINGERPRINT',mother=q['checkpoint'],construction_seed=2026112807,model_seed=2026112101,head_seed=2026112402,model_fingerprint_before_FC_unfreeze=donor,common_FC_tensor_sha256={n:donor['state'][n] for n in fc},starting_RNG_sha256=donor['rng'],first_arm_must_match_before_step=True,rule='Use actual C seeded constructor and strict C mother load; no FC reinitialization or reseeding after construction. Read frozen batch order without global RNG consumption.',optimizer_initial_state='fresh empty one-group AdamW over exactly4 FC parameters',provenance=rec(A/'downloaded/completion.json'),common_FC_CPU_archive=rec(O/'C1_common_FC_CPU_state_v1.pth'),RNG_scope='Actual C collection start fingerprint frozen. CPU cannot materialize CUDA RNG state bytes; first authorized R_C saves those bytes before update and later arms must match the fingerprint.',independent_initial_model_forward_required=False))
 lp=OLD/'D1_shared_lambda_freeze_v1.json';assert rec(lp)['sha256']=='671a4a2248bf8460895b82ad4ea25089f2e7745d9406962570b7d3fee2221a97'
 with (O/'C1_shared_lambda_freeze_v1.json').open('xb') as f:f.write(lp.read_bytes())
 budget=load(OLD/'D1_matrix_budget_v1.json');budget.update(status='C1_FOUR_ARM_MATRIX_BUDGET_LOCK_NOT_EXECUTION_AUTHORIZATION',fold='C',GPU_reservation_guaranteed=False,same_GPU_group_window_confirmation_required_before_first_training_execution=True)
 put('C1_matrix_budget_v1.json',budget)
 contract=load(OLD/'D1_shared_contract_v1.json');contract.update(status='C1_SHARED_CONTRACT_FROZEN_PENDING_VALIDATED_R_C_ENTRY_AND_FRESH_READINESS',fold='C',mother_seed=2026112101,order=rec(O/'C1_shared_order_v1.json'),initial=rec(O/'C1_shared_initial_state_v1.json'),lambdas=rec(O/'C1_shared_lambda_freeze_v1.json'),assets=rec(O/'C1_training_asset_manifest_v1.json'),matrix_budget=rec(O/'C1_matrix_budget_v1.json'),C_collection_audit=rec(A/'formal_post_collection_freeze_receipt_v1.json'),lambda_recalibrated=False,device_continuity='C collection on vtsubp; historical C donor training and original D P1 used different GPU/driver. Disclose; no new CUDA preflight claimed.',execution_authorized=False)
 put('C1_shared_contract_v1.json',contract)
 assert not torch.cuda.is_initialized();print(json.dumps(dict(status='C1_SHARED_LOCK_FROZEN',cases=315,steps=780,exposures=6240,drops=60,FC_tensors=4,FC_parameters=442976,RNG_sha256=donor['rng'],lambda_unchanged=True,CUDA_calls=0)))
if __name__=='__main__':main()
