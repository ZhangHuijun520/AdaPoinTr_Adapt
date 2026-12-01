"""Local binding/FC extraction only: no model construction, distances, or inference."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
import torch
R=Path(__file__).resolve().parent.parent;B=R/'outputs/bcsp_ncp_p0_20261130_v2';O=B/'p1_cuda_preparation_v1'
O.mkdir(exist_ok=True);A=O/'assets';A.mkdir(exist_ok=True)
review=json.loads((B/'p1_prereview_v1/training_asset_and_resource_review_v1.json').read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def arr(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def record(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def save(p,x):
 with p.open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
def exact(r):
 p=Path(r['path']);assert p.stat().st_size==r['bytes'] and sha(p)==r['sha256'];return p
def extract(r,key):
 p=exact(r);ck=torch.load(p,map_location='cpu',weights_only=True)
 state=ck[key];out={k.removeprefix('decode_head.'):v.detach().cpu().clone() for k,v in state.items() if k.startswith('decode_head.')}
 assert set(out)=={'layer.fc1.weight','layer.fc1.bias','layer.fc2.weight','layer.fc2.bias'}
 assert sum(t.numel() for t in out.values())==442976 and all(t.dtype==torch.float32 and torch.isfinite(t).all() for t in out.values())
 return out
manifest=dict(status='BOUND_TRAINING_ONLY_NO_NUMERICAL_RUN',folds={},calls=dict(FC_forward=30,L0_graphs=30,pairwise_calls=60,autograd_grad=90,backward=0,optimizer_step=0,full_Native_forward=0),reference_rule='each N first L0 graph G_to_P detached; reuse same batch for R/S',states=['N','R','S'])
for fold in ('C','D'):
 cases={x['case_id']:x for x in review['folds'][fold]['cases']}
 if fold=='D':
  source=R/'outputs/bcsp_sbc_20261128_v2/p1_calibration_amendment_v1/frozen_calibration_reuse_v1.json'
  batches=[x['batch'] for x in json.loads(source.read_bytes())['records']]
  rule='exact five historical training calibration batches, unmodified'
 else:
  source=R/'outputs/bcsp_sbc_20261128_v2/c1_training_preparation_v1/C1_shared_order_v1.json'
  batches=[x['case_ids'] for x in json.loads(source.read_bytes())['steps'][:5]]
  rule='first five original frozen C training batches; chosen before new gradients'
 assert len(batches)==5 and all(len(x)==len(set(x))==8 for x in batches)
 donor=[x for x in review['weights'] if x.get('kind') is None and '_'+fold+'_' in Path(x['path']).name][0]
 states={};native=extract(donor,'base_model')
 for arm in ('N','R','S'):
  rec=donor if arm=='N' else next(x for x in review['weights'] if x.get('fold')==fold and x.get('arm')==arm and x.get('kind')=='final')
  fc=native if arm=='N' else extract(rec,'base_model')
  if arm!='N':
   init=next(x for x in review['weights'] if x.get('fold')==fold and x.get('arm')==arm and x.get('kind')=='initial')
   ini=extract(init,'FC');assert all(torch.equal(ini[k],native[k]) for k in native),'common FC initial bytes differ'
  p=A/(fold+'_'+arm+'_FC.pth')
  with p.open('xb') as f:torch.save(fc,f)
  states[arm]=dict(file=record(p),source={k:rec[k] for k in ('path','bytes','sha256')},tensor_hashes={k:arr(v.numpy()) for k,v in fc.items()})
 rows={}
 for cid in dict.fromkeys(c for batch in batches for c in batch):
  c=cases[cid];cp=exact(c['cache']);lp=exact(c['labels']);gp=exact(c['point'])
  with np.load(cp,allow_pickle=False) as z:h=z['H'];q=z['Q'];p0=z['P0'];old=z['G_to_P']
  with np.load(lp,allow_pickle=False) as z:labels=z['labels_G']
  with np.load(gp,allow_pickle=False) as z:g=z['implant']
  assert h.shape==(256,384) and q.shape==(256,3) and g.shape==p0.shape==(8192,3) and labels.dtype==np.uint8
  assert arr(g)==c['target_sha256'] and arr(labels)==c['labels_array_sha256']
  assert all(arr(v)==c['array_hashes'][k] for k,v in [('H',h),('Q',q),('P0',p0)])
  scale=np.asarray([c['scale']],dtype=np.float32);p=A/(fold+'_'+cid+'.npz')
  arrays=dict(H=h,Q=q,G=g,labels=labels,P0=p0,historical_distance=old,scale=scale)
  with p.open('xb') as f:np.savez_compressed(f,**arrays)
  rows[cid]=dict(file=record(p),case_id=cid,fold=fold,role='train',mother_sha256=donor['sha256'],cache_sha256=c['cache']['sha256'],source={k:c[k] for k in ('cache','labels','point')},array_hashes={k:arr(v) for k,v in arrays.items()})
 manifest['folds'][fold]=dict(batch_rule=rule,batch_source=record(source),batches=batches,states=states,cases=rows,mother_sha256=donor['sha256'])
save(O/'training_reference_binding_manifest_v1.json',manifest)
save(O/'local_binding_receipt_v1.json',dict(status='PASS',case_payloads=sum(len(v['cases']) for v in manifest['folds'].values()),FC_states=6,common_initial_FC_verified=True,checkpoint_deserialization='trusted frozen backups, weights_only CPU',model_construction=0,forward=0,distance=0,CUDA_initialized=torch.cuda.is_initialized(),parameter_updates=0,manifest=record(O/'training_reference_binding_manifest_v1.json')))
print('PASS training batches and six FC states bound; no inference')
