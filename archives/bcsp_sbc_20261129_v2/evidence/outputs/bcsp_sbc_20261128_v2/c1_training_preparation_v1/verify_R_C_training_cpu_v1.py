"""Targeted artificial CPU verification of FC training preparation; no real model/checkpoint."""
from pathlib import Path
import ast,copy,hashlib,importlib.util,json,os,sys,time,traceback
import numpy as np
import torch
from torch import nn
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;OUT=HERE/'CPU_validation_v1'
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def rejected(fn,word=None):
 try:fn()
 except ValueError as e:
  if word:assert word in str(e),(word,str(e))
  return
 raise AssertionError('invalid input accepted')
def main():
 assert os.environ['CUDA_VISIBLE_DEVICES']=='-1' and not torch.cuda.is_initialized();torch.set_num_threads(2);OUT.mkdir();begun=time.perf_counter();checks=[]
 def save(status):
  (OUT/'receipt_v1.json').write_text(json.dumps(dict(status=status,checks=checks,seconds=time.perf_counter()-begun,CUDA_calls=0,real_checkpoint_loads=0,full_model_forwards=0),indent=2),encoding='utf-8')
 def check(name,fn):
  try:r=fn();checks.append(dict(check=name,status='PASS',details=r));save('RUNNING');print('PASS',name,flush=True)
  except BaseException:checks.append(dict(check=name,status='FAIL',traceback=traceback.format_exc()));save('FAILED_STOP_NO_AUTOMATIC_RETRY');raise
 helper=load('sbc_train_cpu_helper',BASE/'p1_isolated_cpu_v1/verify_sbc_cpu_v4.py');fc=load('sbc_train_cpu_fc',BASE/'p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py')
 loss=load('sbc_train_cpu_loss',BASE/'p1_calibration_amendment_v1/bcsp_sbc_loss_pcap_v2.py');adapter=load('sbc_train_cpu_adapter',BASE/'p1_isolated_cpu_v1/bcsp_sbc_train_adapter_v1.py')
 core=load('sbc_train_cpu_core',HERE/'sbc_fc_training_core_v1.py');entry=load('sbc_train_cpu_entry',HERE/'sbc_R_C_training_entry_v1.py')
 order=json.loads((HERE/'C1_shared_order_v1.json').read_bytes());contract=json.loads((HERE/'C1_shared_contract_v1.json').read_bytes());assets=json.loads((HERE/'C1_training_asset_manifest_v1.json').read_bytes());lambdas=json.loads((HERE/'C1_shared_lambda_freeze_v1.json').read_bytes())
 def source():
  for p,h in helper.SOURCES.values():assert hashlib.sha256(p.read_bytes()).hexdigest()==h
  assert hashlib.sha256((BASE/'p1_isolated_cpu_v1/bcsp_sbc_train_adapter_v1.py').read_bytes()).hexdigest()==hashlib.sha256(Path(adapter.__file__).read_bytes()).hexdigest()
  for p in (HERE/'sbc_fc_training_core_v1.py',HERE/'sbc_R_C_training_entry_v1.py'):
   tree=ast.parse(p.read_bytes());compile(tree,str(p),'exec')
   assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('capture_native','randperm','train') for n in ast.walk(tree))
  return 'Frozen actual FC/MLP and adapter; no native forward, runtime shuffle or train() mode path'
 check('01_source_and_no_new_native_path',source)
 def permutations():
  core.validate_order(order);gen=torch.Generator(device='cpu').manual_seed(2026112807)
  assert [torch.randperm(315,generator=gen).tolist() for _ in range(20)]==order['permutations_20x315']
  bad=copy.deepcopy(order);bad['steps'][2]['case_ids'][0]='dev__013__bilateral';rejected(lambda:core.validate_order(bad),'content')
  bad=copy.deepcopy(order);bad['drops'][3]['indices'][0]=0;rejected(lambda:core.validate_order(bad),'tail3')
  return dict(exact_steps=780,exposures=6240,drops=60,independent_CPU_generator_torch=torch.__version__)
 check('02_complete_order_and_drop_identity',permutations)
 def qvalidation():
  q=dict(arm='R',fold='C',mother_seed=2026112101,checkpoint=dict(sha256='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022'),counts=dict(full_forward=0,FC_forward=780,loss=780,backward=780,optimizer_step=780,autograd_grad=0,exposures=6240,dropped_positions=60),
   parent=dict(environment=dict(CUDA_VISIBLE_DEVICES='GPU-T')),identity=dict(gpu_uuid='GPU-T'),resources=dict(wall_seconds=1800,torch_peak_bytes=20*1024**3))
  entry.validate(q,contract,order,assets)
  for field,value in [('fold','D'),('mother_seed',2026112102)]:
   bad=copy.deepcopy(q);bad[field]=value;rejected(lambda:entry.validate(bad,contract,order,assets),'C fold')
  bad=copy.deepcopy(order);bad['batch_content_sha256_by_step'][0]='0'*64;rejected(lambda:entry.validate(q,contract,bad,assets),'content keys')
  bad=copy.deepcopy(q);bad['counts']['optimizer_step']=3900;rejected(lambda:entry.validate(bad,contract,order,assets),'780')
  bad=copy.deepcopy(q);bad['arm']='S';rejected(lambda:entry.validate(bad,contract,order,assets),'R only')
  bad=copy.deepcopy(contract);bad['optimizer']['lr']=1e-4;rejected(lambda:entry.validate(q,bad,order,assets),'optimizer')
  return 'Concrete shared manifests accepted; 3900 steps, wrong arm and changed LR rejected'
 check('03_R_entry_matches_shared_contract',qvalidation)
 def authorization():
  h='a'*64;q=dict(schema='bcsp-sbc-R-C-FC780-training-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False)
  a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=h);r=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256='b'*64)
  entry.authorize(q,h,a,'b'*64,r);rejected(lambda:entry.authorize(q,'c'*64,a,'b'*64,r),'exact hash')
  q['schema']='bcsp-sbc-p1-pcap-continuation-v1';rejected(lambda:entry.authorize(q,h,a,'b'*64,r),'R training')
  return 'Separate new training request required; prior P1 authorization cannot start training'
 check('04_training_authorization_not_inherited',authorization)
 def matrix_guard():
  from datetime import datetime
  group=json.loads((HERE/'C1_matrix_budget_v1.json').read_bytes());deadline=datetime.fromisoformat(group['time_budget']['hard_deadline_UTC']).timestamp()
  entry.group_feasible(group,20*1024**3,deadline-40000)
  rejected(lambda:entry.group_feasible(group,20*1024**3,deadline-35000),'deadline')
  rejected(lambda:entry.group_feasible(group,10*1024**3,deadline-40000),'storage')
  return 'Existing per-arm thresholds retained; full-matrix10h deadline and14GiB conservative storage envelope separately enforced'
 check('04b_whole_matrix_feasibility',matrix_guard)
 env=dict(torch=torch,nn=nn);env['Mlp']=helper.extract_class(helper.SOURCES['mlp'][0],'Mlp',env);FC=helper.extract_class(helper.SOURCES['model'][0],'SimpleRebuildFCLayer',env)
 class Model(nn.Module):
  def __init__(self):
   super().__init__();self.decode_head=FC(768,32);self.prefix=nn.Linear(2,2);self.register_buffer('persistent',torch.tensor([2.]));self.decoder_type='fc';self.num_query=256;self.factor=32
  def forward(self,*a):raise AssertionError('full model forward prohibited')
 torch.manual_seed(123);model=Model().eval()
 for p in model.parameters():p.requires_grad_(False)
 state=copy.deepcopy(model.state_dict());start=fc.fingerprint(model)
 h=torch.randn(8,256,384)*.01;q=torch.randn(8,256,3)*.01
 with torch.no_grad():pred0=fc.replay_fc(model,h,q)
 g=(pred0+torch.tensor([.02,0.,0.])).detach().contiguous();labels=torch.arange(8192).remainder(2).to(torch.uint8).repeat(8,1)
 class Bridge:
  def l0(self,q,p,g):
   d=(p-g).square().sum(-1).sqrt();c=p.new_tensor(.01);dense=d.mean();return c+dense,c,dense,d
 bridge=Bridge()
 class Ops:
  def batch(self,ids):return dict(H=h,Q=q,G=g,labels=labels,scale=torch.full((8,),80.),region_records=[dict(case_id=c,target_sha256=loss.tensor_sha(g[i]),labels_sha256=loss.tensor_sha(labels[i])) for i,c in enumerate(ids)])
 def reset():
  model.load_state_dict(state,strict=True);model.eval()
  for p in model.parameters():p.requires_grad_(False);p.grad=None
 def optimizer_contract():
  reset();before=fc.fingerprint(model);a=adapter.FCOnlyAdapter(model,fc)
  assert a.initial['rng']==before['rng'] and not a.optimizer.state and len(a.optimizer.param_groups)==1
  assert sum(p.numel() for p in a.optimizer.param_groups[0]['params'])==442976
  r=a.step(h,q,lambda pred:loss.objective(bridge,q,pred,g,'R'))
  after=fc.fingerprint(model);assert r['step']==1 and any(after['state'][n]!=before['state'][n] for n in fc.FC_SHAPES)
  assert all(after['state'][n]==v for n,v in before['state'].items() if n not in fc.FC_SHAPES)
  assert after['buffers']==before['buffers'] and after['rng']==before['rng'] and all(not m.training for m in model.modules())
  return 'Actual FC AdamW step changes FC, preserves prefix/buffers/RNG/eval; exact one-group settings'
 check('05_actual_FC_optimizer_and_protected_state',optimizer_contract)
 def clip_and_ceiling():
  reset();a=adapter.FCOnlyAdapter(model,fc);a.steps=779
  r=a.step(h,q,lambda p:dict(loss=p.sum()*1e3));assert r['step']==780 and r['clip_applied']
  before=fc.fingerprint(model);rejected(lambda:a.step(h,q,lambda p:dict(loss=p.sum())),'780-step');assert fc.fingerprint(model)==before
  return 'Actual gradient clipping and strict780 ceiling verified on artificial FC'
 check('06_clip_and_no_781st_update',clip_and_ceiling)
 def loop_failure(arm):
  reset();initial=dict(model_fingerprint_before_FC_unfreeze=fc.fingerprint(model),starting_RNG_sha256=fc.fingerprint(model)['rng']);events=[];sample_calls=[0];initial_calls=[0];final_calls=[0]
  def sample():
   sample_calls[0]+=1
   if sample_calls[0]==3:raise ValueError('ARTIFICIAL_STOP_BEFORE_THIRD_UPDATE')
  def save_initial(*a):initial_calls[0]+=1
  def save_final(*a):final_calls[0]+=1;raise AssertionError('incomplete training cannot save final checkpoint')
  message=rejected(lambda:core.run(torch,model,fc,loss,bridge,adapter.FCOnlyAdapter,arm,order,initial,lambdas,Ops(),events.append,sample,save_initial,save_final),'ARTIFICIAL_STOP')
  steps=[r['record'] for r in events if r['event']=='step_complete'];assert len(steps)==2 and [r['case_ids'] for r in steps]==[r['case_ids'] for r in order['steps'][:2]]
  end=next(r for r in events if r['event']=='training_failure');assert end['counts']==dict(full_forward=0,FC_forward=2,loss=2,backward=2,optimizer_step=2,autograd_grad=0 if arm=='R' else 2,exposures=16,dropped_positions=0)
  assert end['completed_optimizer_steps']==2 and initial_calls==[1] and final_calls==[0]
  assert any(r['event']=='failure_state' for r in events) and not any(r['event']=='training_complete' for r in events)
  assert fc.fingerprint(model)['rng']==initial['starting_RNG_sha256']
  (OUT/(arm+'_artificial_two_update_events_v1.json')).write_text(json.dumps(events,indent=2),encoding='utf-8')
  return dict(arm=arm,artificial_updates=2,counts=end['counts'],no_final_checkpoint_for_partial_run=True)
 check('07_actual_R_loop_order_counters_and_failure',lambda:loop_failure('R'))
 check('08_matched_H_B_S_monitor_paths',lambda:[loop_failure(a) for a in ('H','B','S')])
 def wrong_initial():
  reset();initial=dict(model_fingerprint_before_FC_unfreeze=fc.fingerprint(model),starting_RNG_sha256='0'*64)
  rejected(lambda:core.run(torch,model,fc,loss,bridge,adapter.FCOnlyAdapter,'R',order,initial,lambdas,Ops(),lambda r:None,lambda:None,lambda *a:None,lambda *a:None),'RNG')
  return 'Wrong shared RNG stops before optimizer/update'
 check('09_shared_initial_RNG_guard',wrong_initial)
 assert not torch.cuda.is_initialized();save('CPU_TRAINING_CONTRACT_PASS_ARTIFICIAL_ONLY_NO_REAL_TRAINING')
 r=json.loads((OUT/'receipt_v1.json').read_bytes());r['sources']=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in (HERE/'sbc_fc_training_core_v1.py',HERE/'sbc_R_C_training_entry_v1.py',Path(__file__),BASE/'p1_isolated_cpu_v1/bcsp_sbc_train_adapter_v1.py')]
 (OUT/'receipt_v1.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
if __name__=='__main__':main()
