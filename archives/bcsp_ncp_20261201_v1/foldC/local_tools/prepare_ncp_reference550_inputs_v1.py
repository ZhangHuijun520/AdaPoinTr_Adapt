"""Restore local packed arrays without inference, distance computation or server writes."""
from pathlib import Path
import hashlib,json
import numpy as np
R=Path(__file__).resolve().parent.parent;B=R/'outputs/bcsp_ncp_p0_20261130_v2';T=B/'training_preparation_v1';O=T/'reference550_materialization_preparation_v1'
ROOT='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_reference550_o1g2ql_20261130_v1'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def ah(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def exact(r):
 p=Path(r['path']);assert rec(p)==r and not any(x.is_symlink() for x in (p,*p.parents));return p
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
plan=json.loads((T/'full630_reference_connection_plan_v1.json').read_bytes());old=json.loads((B/'p1_cuda_preparation_v1/frozen_request_o1g2ql_v1/NCP_P1_training_bindings_o1g2ql_v1.json').read_bytes())
O.mkdir(exist_ok=False);A=O/'inputs550';A.mkdir();manifest=dict(status='INPUTS_FROZEN_NO_TEACHERS_GENERATED',folds={});payload=[];reuse=[];counts={}
for fold in ('C','D'):
 f=plan['folds'][fold];canonical=[r['case_id'] for r in f['cases']];fm=dict(canonical_ids=canonical,cases={},reused_references={},N_FC=old['folds'][fold]['states']['N']['file'],mother_sha256=old['folds'][fold]['mother_sha256'],batches=f['proposed_materialization_batches'])
 for c in f['cases']:
  cid=c['case_id'];row=dict(case_id=cid,fold=fold,role='train',source_id=c['source_id'],mother_sha256=c['mother_sha256'],cache_sha256=c['local_inputs']['cache']['sha256'],target_sha256=c['target_sha256'],labels_sha256=c['labels_array_sha256'],scale_D=c['scale'],center_D=c['center'],source_files=c['local_inputs'])
  if c['formal_reference'] is not None:
   fm['reused_references'][cid]=dict(c['formal_reference'],format='batch_pth_slot',case_id=cid,fold=fold,role='train',target_sha256=c['target_sha256'],mother_sha256=c['mother_sha256'])
   row.update(input=c['restored_p1_payload'],array_hashes=old['folds'][fold]['cases'][cid]['array_hashes']);reuse.append(c['restored_p1_payload'])
  else:
   paths={k:exact(v) for k,v in c['local_inputs'].items()}
   with np.load(paths['cache'],allow_pickle=False) as z:arrays={k:z[k].copy() for k in ('H','Q','P0')}
   with np.load(paths['point'],allow_pickle=False) as z:arrays['G']=z['implant'].copy()
   with np.load(paths['labels'],allow_pickle=False) as z:arrays['labels']=z['labels_G'].copy()
   arrays['scale']=np.asarray([c['scale']],dtype=np.float32)
   assert arrays['H'].shape==(256,384) and arrays['Q'].shape==(256,3) and arrays['P0'].shape==arrays['G'].shape==(8192,3) and arrays['labels'].shape==(8192,)
   assert all(arrays[k].dtype==np.float32 and np.isfinite(arrays[k]).all() for k in ('H','Q','P0','G','scale')) and arrays['labels'].dtype==np.uint8
   assert all(ah(arrays[k])==c['array_hashes'][k] for k in ('H','Q','P0')) and ah(arrays['G'])==c['target_sha256'] and ah(arrays['labels'])==c['labels_array_sha256']
   assert set(np.unique(arrays['labels']))<={0,1} and all(int((arrays['labels']==k).sum())>=32 for k in (0,1)) and arrays['scale'][0]>0
   p=A/(fold+'_'+cid+'.npz')
   with p.open('xb') as fp:np.savez_compressed(fp,**arrays)
   r=rec(p);remote=ROOT+'/inputs550/'+p.name;payload.append(dict(local=str(p),remote=remote,bytes=r['bytes'],sha256=r['sha256']))
   row.update(input=dict(r,path=remote),array_hashes={k:ah(v) for k,v in arrays.items()})
   with np.load(p,allow_pickle=False) as z:assert set(z.files)==set(arrays) and all(ah(z[k])==row['array_hashes'][k] for k in arrays)
  fm['cases'][cid]=row
 assert len(fm['cases'])==315 and len(fm['reused_references'])==40 and sum(c['formal_reference'] is None for c in f['cases'])==275
 manifest['folds'][fold]=fm;counts[fold]=dict(all_cases=315,reuse=40,new_inputs=275)
assert len(payload)==550 and len({r['remote'] for r in payload})==550
save(O/'NCP_reference550_full630_binding_manifest_v1.json',manifest)
save(O/'local_input550_payload_index_v1.json',dict(files=payload,reused80_inputs=reuse,new_input_count=550,unpacked_input_bytes=sum(r['bytes'] for r in payload),server_install_root=ROOT))
save(O/'local_input550_freeze_receipt_v1.json',dict(status='PASS550_PACKED_ARRAYS_AND_FULL630_MANIFEST',folds=counts,input_files=550,total_bytes=sum(r['bytes'] for r in payload),manifest=rec(O/'NCP_reference550_full630_binding_manifest_v1.json'),all_source_files_rehashed=1650,all_arrays_roundtrip_verified=True,coordinates_normalization_unchanged=True,reference_reuse_only=80,new_native_distances=0,new_forward=0,server_operations=0,teacher_generation_executed=False))
print(json.dumps(dict(status='PASS550_INPUTS_FULL630_BINDINGS',files=550,bytes=sum(r['bytes'] for r in payload),manifest=rec(O/'NCP_reference550_full630_binding_manifest_v1.json')),ensure_ascii=False))
