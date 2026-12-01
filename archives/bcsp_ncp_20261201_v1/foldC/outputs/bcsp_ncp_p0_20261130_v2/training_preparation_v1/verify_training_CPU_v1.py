"""Artificial-only FC780 contract tests; no real weights/arrays or CUDA."""
import os
os.environ.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2')
import ast,copy,importlib.util,json,sys,time,unittest
from pathlib import Path
import torch
from torch import nn
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SBC=ROOT/'outputs/bcsp_sbc_20261128_v2';NCP=HERE.parent
sys.path[:0]=[str(HERE),str(NCP/'p1_isolated_cpu_v1')]
import ncp_training_core_v1 as core,ncp_training_entry_contract_v1 as entry,ncp_training_loss_adapter_v1 as adapt
from ncp_reference_binding_v1 import bind_native,sha,KERNEL_SHA256
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
class Contracts(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.legacy=load('ncp_train_legacy',SBC/'p1_calibration_amendment_v1/bcsp_sbc_loss_pcap_v2.py');cls.fc=load('ncp_train_boundary',SBC/'p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py');cls.adapter=load('ncp_train_step',SBC/'p1_isolated_cpu_v1/bcsp_sbc_train_adapter_v1.py');helper=load('ncp_train_helper',SBC/'p1_isolated_cpu_v1/verify_sbc_cpu_v4.py')
  env=dict(torch=torch,nn=nn);helper.extract_class(helper.SOURCES['mlp'][0],'Mlp',env);cls.FC=helper.extract_class(helper.SOURCES['model'][0],'SimpleRebuildFCLayer',env)
  cls.order=json.loads((SBC/'c1_training_preparation_v1/C1_shared_order_v1.json').read_bytes());cls.contract=json.loads((SBC/'c1_training_preparation_v1/C1_shared_contract_v1.json').read_bytes())
 def fixture(self):
  owner=self
  class Model(nn.Module):
   def __init__(self):
    super().__init__();self.decode_head=owner.FC(768,32);self.prefix=nn.Linear(2,2);self.register_buffer('persistent',torch.tensor([2.]));self.decoder_type='fc';self.num_query=256;self.factor=32
   def forward(self,*args):raise AssertionError('full model prohibited')
  torch.manual_seed(736);model=Model().eval()
  for p in model.parameters():p.requires_grad_(False)
  H=torch.randn(8,256,384)*.01;Q=torch.randn(8,256,3)*.01
  with torch.no_grad():P=self.fc.replay_fc(model,H,Q)
  G=(P+.02).detach().contiguous();lab=torch.arange(8192).remainder(2).to(torch.uint8).repeat(8,1);scale=torch.full((8,),50.)
  class Bridge:
   def l0(self,q,p,g):
    d=(p-g).square().sum(-1).sqrt();c=p.new_tensor(.01);de=d.mean();return c+de,c,de,d
  bridge=Bridge();native=bridge.l0(Q,P,G)[3].detach();roster=self.order['canonical_case_ids']
  def batch(ids):
   records=[dict(case_id=c,fold='C',role='train',reference_producer='frozen_chamfer_bridge.native',kernel_sha256=KERNEL_SHA256,mother_sha256='a'*64,cache_sha256='b'*64,target_sha256=sha(G[i]),labels_sha256=sha(lab[i]),native_sha256=sha(native[i]),scale_sha256=sha(scale[i:i+1])) for i,c in enumerate(ids)]
   ref=bind_native(G,lab,native,scale,ids,'C',records,set(roster),'a'*64)
   return dict(H=H,Q=Q,G=G,labels=lab,scale=scale,native_reference=ref,all315_reference_freeze_pass=True,region_records=[dict(case_id=c,target_sha256=sha(G[i]),labels_sha256=sha(lab[i])) for i,c in enumerate(ids)])
  return model,bridge,batch
 def test_01_complete_twofold_order_and_mutations(self):
  for f in ('C','D'):
   o=json.loads((SBC/(f.lower()+'1_training_preparation_v1')/(f+'1_shared_order_v1.json')).read_bytes());core.validate_order(o)
  bad=copy.deepcopy(self.order);bad['steps'][0]['case_ids'][0]='dev__013'
  with self.assertRaises(ValueError):core.validate_order(bad)
 def test_02_four_arms_actual_loop_two_updates_failure_pairing(self):
  for arm in ('R','S','K','T'):
   model,bridge,batch=self.fixture();loss=adapt.BoundTrainingLoss(self.legacy,'C',self.order['canonical_case_ids']);before=self.fc.fingerprint(model);initial=dict(model_fingerprint_before_FC_unfreeze=before,starting_RNG_sha256=before['rng']);events=[];calls=[0];final=[]
   class Ops:
    def batch(self,ids):return batch(ids)
   def sample():
    calls[0]+=1
    if calls[0]==3:raise ValueError('ARTIFICIAL_STOP_BEFORE_THIRD')
   with self.assertRaisesRegex(ValueError,'ARTIFICIAL_STOP'):
    core.run(torch,model,self.fc,loss,bridge,self.adapter.FCOnlyAdapter,arm,self.order,initial,dict(lambda_band=.00398726344172444,lambda_NCP=.09999999403953552),Ops(),events.append,sample,lambda *a:None,lambda *a:final.append(a))
   steps=[e['record'] for e in events if e['event']=='step_complete'];self.assertEqual(len(steps),2);self.assertEqual([r['case_ids'] for r in steps],[r['case_ids'] for r in self.order['steps'][:2]]);self.assertFalse(final)
   counts=next(e['counts'] for e in events if e['event']=='training_failure');self.assertEqual(counts,dict(full_forward=0,FC_forward=2,loss=2,backward=2,optimizer_step=2,autograd_grad=0 if arm=='R' else 2,exposures=16,dropped_positions=0))
   after=self.fc.fingerprint(model);self.assertEqual(before['rng'],after['rng']);self.assertEqual(before['buffers'],after['buffers']);self.assertTrue(all(after['state'][k]==v for k,v in before['state'].items() if k not in self.fc.FC_SHAPES))
 def test_03_R_S_exact_legacy_and_K_T_exact_objective(self):
  from ncp_loss_v1 import objective
  model,bridge,batch=self.fixture();b=batch(self.order['steps'][0]['case_ids']);loss=adapt.BoundTrainingLoss(self.legacy,'C',self.order['canonical_case_ids']);loss.bind_batch(b,self.order['steps'][0]['case_ids'])
  for p in model.decode_head.parameters():p.requires_grad_(True)
  p=self.fc.replay_fc(model,b['H'],b['Q']);regions=loss.bind_regions(b['G'],b['labels'],loss.case_ids,b['region_records'])
  for arm in ('R','S','K','T'):
   actual=loss.objective(bridge,b['Q'],p,b['G'],arm,0 if arm=='R' else 1,b['scale'],regions)
   if arm in ('R','S'):expected=self.legacy.objective(bridge,b['Q'],p,b['G'],arm,0 if arm=='R' else adapt.LAMBDA_BAND,b['scale'],regions)
   else:expected=objective(self.legacy,bridge,b['Q'],p,b['G'],arm,loss.case_ids,'C',b['native_reference'],regions,b['scale'],adapt.LAMBDA_KEEP)
   torch.testing.assert_close(actual['loss'],expected['loss'],atol=0,rtol=0)
   ag=torch.autograd.grad(actual['loss'],tuple(model.decode_head.parameters()),retain_graph=True);eg=torch.autograd.grad(expected['loss'],tuple(model.decode_head.parameters()),retain_graph=True)
   for a,e in zip(ag,eg):torch.testing.assert_close(a,e,atol=0,rtol=0)
 def test_04_missing_full_reference_and_wrong_rng_stop(self):
  model,bridge,batch=self.fixture();ids=self.order['steps'][0]['case_ids'];b=batch(ids);b['all315_reference_freeze_pass']=False;loss=adapt.BoundTrainingLoss(self.legacy,'C',self.order['canonical_case_ids']);loss.bind_batch(b,ids);regions=loss.bind_regions(b['G'],b['labels'],ids,b['region_records'])
  with self.assertRaisesRegex(ValueError,'full315'):loss.objective(bridge,b['Q'],b['G'],b['G'],'K',1,b['scale'],regions)
  before=self.fc.fingerprint(model);initial=dict(model_fingerprint_before_FC_unfreeze=before,starting_RNG_sha256='bad')
  with self.assertRaisesRegex(ValueError,'RNG'):core.run(torch,model,self.fc,loss,bridge,self.adapter.FCOnlyAdapter,'R',self.order,initial,{},None,None,None,None,None)
 def test_05_group_contract_missing_reference_storage_deadline(self):
  q=dict(fold='C',arm='R',lambda_band=adapt.LAMBDA_BAND,lambda_NCP=adapt.LAMBDA_KEEP,counts=dict(full_forward=0,FC_forward=780,loss=780,backward=780,optimizer_step=780,autograd_grad=0,exposures=6240,dropped_positions=60));refs=dict(folds={f:dict(formal_freeze_pass=True,cases=self.order['canonical_case_ids']) for f in ('C','D')});g=dict(GPU_reserved_seconds=21600,user_GPU_reservation_confirmed=True,total_remaining_seconds=72000,required_group_free_bytes=32*1024**3)
  entry.validate(q,self.contract,self.order,refs,g,0,32*1024**3)
  with self.assertRaisesRegex(ValueError,'storage'):entry.validate(q,self.contract,self.order,refs,g,0,21*1024**3)
  refs['folds']['D']['formal_freeze_pass']=False
  with self.assertRaisesRegex(ValueError,'all315'):entry.validate(q,self.contract,self.order,refs,g,0,32*1024**3)
 def test_06_original_adapter_781_ceiling_and_source_syntax(self):
  model,bridge,batch=self.fixture();a=self.adapter.FCOnlyAdapter(model,self.fc);a.steps=780;b=batch(self.order['steps'][0]['case_ids'])
  with self.assertRaisesRegex(ValueError,'780-step'):a.step(b['H'],b['Q'],lambda p:dict(loss=p.sum()))
  for p in HERE.glob('*.py'):ast.parse(p.read_bytes())
  self.assertFalse(torch.cuda.is_initialized())
if __name__=='__main__':
 torch.set_num_threads(2);start=time.monotonic();r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Contracts))
 with (HERE/(sys.argv[1] if len(sys.argv)>1 else 'CPU_contract_receipt_v1.json')).open('x',encoding='utf-8') as f:json.dump(dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),seconds=time.monotonic()-start,artificial_only=True,real_checkpoint_loads=0,real_case_arrays_loaded=0,real_training_steps=0,artificial_steps_expected=8,CUDA_calls=0),f,indent=2)
 sys.exit(0 if r.wasSuccessful() else 1)
