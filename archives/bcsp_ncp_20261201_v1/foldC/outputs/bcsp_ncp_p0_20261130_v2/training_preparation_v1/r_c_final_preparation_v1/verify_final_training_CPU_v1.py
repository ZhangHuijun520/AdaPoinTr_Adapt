"""Artificial CPU contracts plus metadata-only frozen content checks. No CUDA/real training."""
import os
os.environ.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2')
import ast,copy,hashlib,importlib.util,json,random,sys,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import torch
HERE=Path(__file__).resolve().parent;T=HERE.parent;ROOT=T.parents[2]
sys.path[:0]=[str(HERE),str(T),str(T.parent/'p1_isolated_cpu_v1')]
import ncp_training_data_v1 as data
import ncp_R_C_training_entry_v1 as worker
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
old=load('ncp_final_existing_contracts',T/'verify_training_CPU_v1.py')
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
class FinalContracts(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.q=json.loads((HERE/'R_C_candidate_request_v1.json').read_bytes());cls.m=json.loads((HERE/'payload_v1/NCP_reference550_full630_binding_manifest_v1.json').read_bytes());cls.idx=json.loads((HERE/'payload_v1/audited_reference_index630_v1.json').read_bytes())
 def test_01_bothfold780_actual_content_and_mutations(self):
  for f in ('C','D'):
   folder=ROOT/'outputs/bcsp_sbc_20261128_v2'/(f.lower()+'1_training_preparation_v1');order=json.loads((folder/(f+'1_shared_order_v1.json')).read_bytes())
   expected=None
   if f=='D':
    # Historical D ledger predates stored content keys; independently derive them from frozen historical assets, never from restored inputs.
    refs={r['case_id']:r for r in json.loads((folder/'D1_training_asset_manifest_v1.json').read_bytes())['cases']};expected=[]
    for row in order['steps']:
     v=[dict(case_id=c,source_id=refs[c]['source_id'],cache=refs[c]['cache']['sha256'],H=refs[c]['array_hashes']['H'],Q=refs[c]['array_hashes']['Q'],G=refs[c]['target_sha256'],labels=refs[c]['labels_array_sha256']) for c in row['case_ids']]
     expected.append(hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest())
   self.assertEqual(len(data.content_keys(self.m['folds'][f],order,f,expected)),780)
   wrong=copy.deepcopy(self.m['folds'][f]);wrong['cases'][order['steps'][0]['case_ids'][0]]['cache_sha256']='0'*64
   with self.assertRaisesRegex(ValueError,'content keys'):data.content_keys(wrong,order,f,expected)
 def reference_fixture(self,p):
  cid='train__001__random_1';native=np.full(8192,.02,np.float32);labels=np.arange(8192,dtype=np.uint16).astype(np.uint8)%2;scale=np.array([100.],np.float32)
  masks=np.stack([np.stack([(labels==e)&(scale[0]*native<=t) for t in (2.,3.)]) for e in (0,1)])
  a=dict(native=native,labels=labels,scale=scale,masks=masks);source=dict(mother_sha256='a'*64,cache_sha256='b'*64,target_sha256='c'*64,array_hashes={k:data.digest(v) for k,v in a.items()})
  np.savez(p,**a);r=dict(file=rec(p),case_id=cid,fold='C',role='train',mother_sha256='a'*64,target_sha256='c'*64,format='case_npz',**{k+'_sha256':data.digest(v) for k,v in a.items()})
  return cid,a,source,r
 def test_02_both_actual_saved_file_read_paths_and_wrong_slot(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'case.npz';cid,a,s,r=self.reference_fixture(p);exact=lambda r:Path(r['path'])
   actual=data.read_reference(torch,np,exact,r,cid,'C',s,{})
   for k in a:self.assertTrue(np.array_equal(actual[k],a[k]))
   p=Path(d)/'batch.pth';torch.save(dict(native=torch.from_numpy(a['native'][None]),labels=torch.from_numpy(a['labels'][None]),scale=torch.from_numpy(a['scale']),masks=torch.from_numpy(a['masks'][None]),case_ids=[cid],provenance=[('a'*64,'b'*64,old.KERNEL_SHA256)]),p)
   r.update(file=rec(p),format='batch_pth_slot',slot=0);actual=data.read_reference(torch,np,exact,r,cid,'C',s,{})
   for k in a:self.assertTrue(np.array_equal(actual[k],a[k]))
   r['slot']=1
   with self.assertRaises((ValueError,IndexError)):data.read_reference(torch,np,exact,r,cid,'C',s,{})
 def test_03_masks_mutation_boundary_zero_and_scale(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'case.npz';cid,a,s,r=self.reference_fixture(p);a['masks'][0,0,0]=False;np.savez(p,**a);r.update(file=rec(p),masks_sha256=data.digest(a['masks']))
   with self.assertRaisesRegex(ValueError,'mask identities'):data.read_reference(torch,np,lambda r:Path(r['path']),r,cid,'C',s,{})
 def test_04_authorization_exact_hash_only(self):
  h='c'*64;ah='d'*64;a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text='Explicitly authorize '+h);r=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah)
  worker.authorize(self.q,h,a,ah,r)
  for x in (dict(a,request_sha256='e'*64),dict(a,explicit_user_authorization=False),dict(a,user_authorization_text='permission for another request')):
   with self.assertRaises(ValueError):worker.authorize(self.q,h,x,ah,r)
 def test_05_frozen_rng_bytes_restored_without_seed_regeneration(self):
  random.seed(77);np.random.seed(88);torch.manual_seed(99);n=np.random.get_state();f=dict(python_RNG=random.getstate(),numpy_RNG=dict(algorithm=n[0],keys=n[1].tolist(),position=n[2],has_gauss=n[3],cached_gaussian=n[4]),torch_CPU_RNG=torch.get_rng_state().clone(),torch_CUDA_RNG=[torch.tensor([7],dtype=torch.uint8)])
  expected=(random.random(),np.random.random(),torch.rand(3));random.seed(1);np.random.seed(1);torch.manual_seed(1)
  with patch.object(torch.cuda,'set_rng_state_all') as cuda:
   data.restore_rng(torch,np,f);cuda.assert_called_once_with(f['torch_CUDA_RNG'])
  self.assertEqual(random.random(),expected[0]);self.assertEqual(np.random.random(),expected[1]);torch.testing.assert_close(torch.rand(3),expected[2],atol=0,rtol=0)
 def test_06_project_reads_and_writes_exact_and_traceback_readable(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);q=dict(parent=dict(project=str(root)),control_paths=[str(root/'request')],bindings=dict(worker=dict(path=str(root/'entry.py'),bytes=10,sha256='a'*64)))
   audit=worker.project_file_guard(q,root/'output')
   audit('open',(str(root/'entry.py'),'r',0));audit('open',(str(root/'output/failure.json'),'x',os.O_CREAT|os.O_WRONLY))
   for p,mode,flags in [(root/'dev.npz','r',0),(root/'output/unbound.pth','w',os.O_CREAT|os.O_WRONLY),(root/'entry.py','w',os.O_WRONLY)]:
    with self.assertRaises(ValueError):audit('open',(str(p),mode,flags))
 def test_07_actual_worker_run_two_artificial_updates_failure_no_final(self):
  # Actual entry -> actual core/adapter/loss path. Bootstrap and I/O supply only synthetic data.
  fixture=old.Contracts();fixture.setUpClass();model,bridge,batch=fixture.fixture();model.to=lambda *a,**k:model
  q=copy.deepcopy(self.q);q['chamfer']['path']=str(HERE/'artificial_chamfer.py');pmap={r['path']:HERE/'payload_v1'/Path(r['path']).name for r in q['bindings'].values()}
  initial=fixture.fc.fingerprint(model);q['request_sha256_runtime']='f'*64
  initjson=dict(mother=q['checkpoint'],model_fingerprint_before_FC_unfreeze=initial,starting_RNG_sha256=initial['rng'])
  n=np.random.get_state();saved=dict(FC={k:t.detach().clone() for k,t in model.state_dict().items() if k in fixture.fc.FC_SHAPES},optimizer=dict(state={}),mother=q['checkpoint'],fingerprint=initial,python_RNG=random.getstate(),numpy_RNG=dict(algorithm=n[0],keys=n[1].tolist(),position=n[2],has_gauss=n[3],cached_gaussian=n[4]),torch_CPU_RNG=torch.get_rng_state().clone(),torch_CUDA_RNG=[torch.get_rng_state().clone()])
  donor=dict(base_model={k:t.detach().clone() for k,t in model.state_dict().items()},scq_prime_run_identity=dict(variant='A',fold='C',seed=2026112101),epoch=99,updates=3900)
  class Ops:
   def batch(self,ids):return batch(ids)
  real_load=worker.load;real_tload=torch.load;ch=SimpleNamespace(__file__=q['chamfer']['path']);oldch=sys.modules.get('extensions.chamfer_dist');sys.modules['extensions.chamfer_dist']=ch
  class Support:
   def exact(self,r):return pmap.get(r['path'],Path(r['path']))
  def modules(name,p):
   if name=='ncp_native_bootstrap':return SimpleNamespace(prepare_models=lambda *a:(torch,np,SimpleNamespace(_MONITOR=None),None))
   if name=='ncp_C_constructor':return SimpleNamespace(build_model=lambda *a:(model,None))
   if name=='ncp_train_legacy':return SimpleNamespace(bind_regions=fixture.legacy.bind_regions,objective=fixture.legacy.objective,FrozenChamferBridge=lambda ch:bridge)
   return real_load(name,p)
  calls=[0];events=[]
  def sample(*a):
   calls[0]+=1
   if calls[0]==3:raise ValueError('ARTIFICIAL_ENTRY_STOP_BEFORE_THIRD')
  try:
   with tempfile.TemporaryDirectory() as d:
    temp=Path(d);ip=temp/'initial.json';ip.write_text(json.dumps(initjson));pmap[q['bindings']['initial']['path']]=ip
    with patch.object(worker.os,'statvfs',return_value=SimpleNamespace(f_bavail=20132659200,f_frsize=1),create=True),patch.object(worker,'load',side_effect=modules),patch.object(torch,'load',side_effect=lambda p,**k: donor if str(p)==str(Path(q['checkpoint']['path'])) else saved if str(p)==str(pmap[q['bindings']['initial_rng']['path']]) else real_tload(p,**k)),patch.object(data,'preload',return_value={}),patch.object(data,'make_ops',return_value=Ops()),patch.object(torch.cuda,'set_rng_state_all'),patch.object(torch.cuda,'get_rng_state_all',return_value=[]),patch.object(torch.cuda,'max_memory_allocated',return_value=0):
     # Worker loads data under its own module name: direct it to the already patched data helper.
     actual=modules
     def withdata(name,p):return data if name=='ncp_train_data' else actual(name,p)
     with patch.object(worker,'load',side_effect=withdata):
      with self.assertRaisesRegex(ValueError,'ARTIFICIAL_ENTRY_STOP'):worker.run(q,Support(),temp,events.append,sample)
    self.assertTrue((temp/'initial-FC-state.pth').is_file());self.assertFalse((temp/'ckpt-last.pth').exists())
    failure=next(e for e in events if e['event']=='training_failure');self.assertEqual(failure['completed_optimizer_steps'],2);self.assertEqual(failure['counts']['FC_forward'],2)
  finally:
   if oldch is None:sys.modules.pop('extensions.chamfer_dist',None)
   else:sys.modules['extensions.chamfer_dist']=oldch
 def test_08_group_resource_and_reference_guards(self):
  q=self.q;J=lambda k:json.loads((HERE/'payload_v1'/Path(q['bindings'][k]['path']).name).read_bytes());group=J('group_budget');gate=load('ncp_final_gate',HERE/'payload_v1/ncp_training_entry_contract_v1.py')
  worker.validate(q,J('contract'),J('order'),self.m,self.idx,group,J('initial'),gate,0,20132659200)
  for now,free in [(1796227140,20132659200),(0,20132659199)]:
   with self.assertRaises(ValueError):worker.validate(q,J('contract'),J('order'),self.m,self.idx,group,J('initial'),gate,now,free)
  bad=copy.deepcopy(self.idx);bad['folds']['D']['formal_freeze_pass']=False
  with self.assertRaises(ValueError):worker.validate(q,J('contract'),J('order'),self.m,bad,group,J('initial'),gate,0,20132659200)
 def test_09_frozen_payload_syntax_and_no_real_CUDA(self):
  for p in (HERE/'payload_v1').glob('*.py'):ast.parse(p.read_bytes())
  self.assertFalse(torch.cuda.is_initialized())
if __name__=='__main__':
 torch.set_num_threads(2);begun=time.monotonic();suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(old.Contracts),unittest.defaultTestLoader.loadTestsFromTestCase(FinalContracts)]);r=unittest.TextTestRunner(verbosity=2).run(suite)
 receipt=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),seconds=time.monotonic()-begun,artificial_only=True,real_training_steps=0,real_weights_loaded=0,real_case_arrays_loaded=0,CUDA_calls=0,metadata_content_keys_C=780,metadata_content_keys_D=780,scope='Six existing core contracts plus nine final-entry/data/authorization/failure contracts; actual entry synthetic2 updates, no final checkpoint')
 with (HERE/(sys.argv[1] if len(sys.argv)>1 else 'CPU_final_receipt_v1.json')).open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
 raise SystemExit(0 if r.wasSuccessful() else 1)
