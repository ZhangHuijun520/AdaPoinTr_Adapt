"""Frozen training inputs/reference readers. No teacher, forward or distance calls."""
import hashlib,json,random

def need(v,s):
 if not v:raise ValueError(s)
def digest(x):return hashlib.sha256(x.tobytes()).hexdigest()

def content_keys(fold,order,fold_name,expected_keys=None):
 need(fold_name in ('C','D') and order.get('fold',fold_name)==fold_name,'explicit fold identity')
 need(fold['canonical_ids']==order['canonical_case_ids'],'ordered315 input roster')
 keys=[]
 for row in order['steps']:
  values=[]
  for cid in row['case_ids']:
   r=fold['cases'][cid]
   need(r['role']=='train' and r['fold']==fold_name and r['case_id']==cid,'training input identity')
   values.append(dict(case_id=cid,source_id=r['source_id'],cache=r['cache_sha256'],H=r['array_hashes']['H'],Q=r['array_hashes']['Q'],G=r['target_sha256'],labels=r['array_hashes']['labels']))
  keys.append(hashlib.sha256(json.dumps(values,sort_keys=True,separators=(',',':')).encode()).hexdigest())
 expected=order.get('batch_content_sha256_by_step',expected_keys)
 need(expected is not None and keys==expected and len(keys)==780,'all780 actual content keys')
 return keys

def restore_rng(torch,np,frozen):
 """Frozen saved bytes, rather than regenerated seed streams, are authoritative."""
 random.setstate(frozen['python_RNG']);n=frozen['numpy_RNG']
 np.random.set_state((n['algorithm'],np.array(n['keys'],dtype=np.uint32),n['position'],n['has_gauss'],n['cached_gaussian']))
 torch.set_rng_state(frozen['torch_CPU_RNG'])
 need(len(frozen['torch_CUDA_RNG'])==1,'one saved CUDA RNG stream')
 torch.cuda.set_rng_state_all(frozen['torch_CUDA_RNG'])

def read_reference(torch,np,exact,r,cid,fold,source,batch_files):
 need(r['case_id']==cid and r['fold']==fold and r['role']=='train' and r['mother_sha256']==source['mother_sha256'] and r['target_sha256']==source['target_sha256'],'reference case/mother/target identity')
 p=exact(r['file'])
 if r['format']=='case_npz':
  with np.load(p,allow_pickle=False) as z:
   need(set(z.files)=={'native','labels','scale','masks'},'reference NPZ fields');a={k:z[k].copy() for k in z.files}
  for k in a:need(digest(a[k])==r[k+'_sha256'],'reference '+k+' row hash')
 elif r['format']=='batch_pth_slot':
  if str(p) not in batch_files:batch_files[str(p)]=torch.load(p,map_location='cpu',weights_only=True)
  b=batch_files[str(p)];i=r['slot'];need(b['case_ids'][i]==cid,'saved batch slot identity')
  need(tuple(b['provenance'][i])==(source['mother_sha256'],source['cache_sha256'],'6456934164750c2d326236effe4827dc37c77a7d6d915d3c28fa65a90a9b1c50'),'saved batch provenance')
  a={k:b[k][i].numpy().copy() for k in ('native','labels','masks')};a['scale']=b['scale'][i:i+1].numpy().copy()
 else:raise ValueError('unknown reference format')
 need(a['native'].dtype==np.float32 and a['native'].shape==(8192,) and np.isfinite(a['native']).all() and (a['native']>=0).all(),'native distance shape/value')
 need(a['labels'].dtype==np.uint8 and a['labels'].shape==(8192,) and digest(a['labels'])==source['array_hashes']['labels'],'reference label rows')
 need(a['scale'].dtype==np.float32 and a['scale'].shape==(1,) and digest(a['scale'])==source['array_hashes']['scale'] and np.isfinite(a['scale']).all() and (a['scale']>0).all(),'reference scale bytes')
 masks=np.stack([np.stack([(a['labels']==e)&(a['scale'][0]*a['native']<=t) for t in (2.,3.)]) for e in (0,1)])
 need(a['masks'].dtype==np.bool_ and a['masks'].shape==(2,2,8192) and np.array_equal(masks,a['masks']),'frozen four mask identities')
 return a

def preload(torch,np,exact,manifest,index,fold,order):
 f=manifest['folds'][fold];content_keys(f,order,fold);refs=index['folds'][fold]
 need(refs['formal_freeze_pass'] is True and set(refs['cases'])==set(f['cases']) and len(f['cases'])==315,'audited315 inputs/references')
 rows={};saved={}
 for cid in f['canonical_ids']:
  r=f['cases'][cid]
  with np.load(exact(r['input']),allow_pickle=False) as z:a={k:z[k].copy() for k in ('H','Q','G','labels','scale')}
  for k,shape in [('H',(256,384)),('Q',(256,3)),('G',(8192,3)),('labels',(8192,)),('scale',(1,))]:
   need(a[k].shape==shape and a[k].dtype==(np.uint8 if k=='labels' else np.float32) and np.isfinite(a[k]).all() and digest(a[k])==r['array_hashes'][k],k+' input shape/hash')
  need(digest(a['G'])==r['target_sha256'],'ordered target bytes')
  ref=read_reference(torch,np,exact,refs['cases'][cid],cid,fold,r,saved)
  need(np.array_equal(ref['labels'],a['labels']) and np.array_equal(ref['scale'],a['scale']),'input/reference row agreement')
  a.update(native=ref['native'],masks=ref['masks']);rows[cid]=a
 return rows

def make_ops(torch,np,binding,rows,manifest,fold,device='cuda:0'):
 f=manifest['folds'][fold]
 class Ops:
  def batch(self,ids):
   need(len(ids)==len(set(ids))==8 and set(ids)<=set(rows),'eight distinct frozen training IDs')
   b={k:torch.from_numpy(np.stack([rows[c][k] for c in ids])).to(device) for k in ('H','Q','G','labels','scale','native','masks')};b['scale']=b['scale'].reshape(8)
   records=[dict(case_id=c,fold=fold,role='train',reference_producer='frozen_chamfer_bridge.native',kernel_sha256=binding.KERNEL_SHA256,mother_sha256=f['mother_sha256'],cache_sha256=f['cases'][c]['cache_sha256'],target_sha256=f['cases'][c]['target_sha256'],labels_sha256=digest(rows[c]['labels']),native_sha256=digest(rows[c]['native']),scale_sha256=digest(rows[c]['scale'])) for c in ids]
   ref=binding.bind_native(b['G'],b['labels'],b['native'],b['scale'],ids,fold,records,set(f['canonical_ids']),f['mother_sha256'])
   need(torch.equal(ref.masks,b['masks']),'batch fixed-mask equality')
   b.update(native_reference=ref,all315_reference_freeze_pass=True,region_records=[dict(case_id=r['case_id'],target_sha256=r['target_sha256'],labels_sha256=r['labels_sha256']) for r in records])
   return b
 return Ops()
