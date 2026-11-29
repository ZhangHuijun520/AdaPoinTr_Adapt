"""One versioned CPU-only manual regression of isolated P-cap continuation."""
import ast,copy,hashlib,importlib.util,json,os,subprocess,sys,time,traceback
from pathlib import Path
import numpy as np
import torch
from torch import nn
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;OLD=BASE/'p1_calibration_preparation_v1';OUT=HERE/'CPU_validation_v2'
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def rejected(fn,word=None):
 try:fn()
 except ValueError as e:
  if word is not None:assert word in str(e),(word,str(e))
  return str(e)
 raise AssertionError('invalid condition accepted')
def main():
 OUT.mkdir();started=time.perf_counter();receipt=dict(status='RUNNING',checks=[],CUDA_operations=0,real_model_constructed=False,real_checkpoint_loaded=False,real_case_forwards=0,optimizer_steps=0)
 def save():
  receipt['seconds']=time.perf_counter()-started;(OUT/'receipt_v1.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
 def check(n,fn):
  try:r=fn();receipt['checks'].append(dict(check=n,status='PASS',details=r));save();print('PASS',n,flush=True)
  except BaseException:receipt['checks'].append(dict(check=n,status='FAIL',traceback=traceback.format_exc()));receipt['status']='CPU_FAILED_STOP_NO_AUTOMATIC_RETRY';save();raise
 assert os.environ['CUDA_VISIBLE_DEVICES']=='-1' and not torch.cuda.is_initialized();torch.set_num_threads(2)
 helpers=load('sbc_amend_cpu_helpers',BASE/'p1_isolated_cpu_v1/verify_sbc_cpu_v4.py')
 fc=load('sbc_amend_cpu_fc',BASE/'p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py');loss=load('sbc_amend_loss',HERE/'bcsp_sbc_loss_pcap_v2.py')
 legacy=load('sbc_amend_old_loss',BASE/'p1_isolated_cpu_v1/bcsp_sbc_loss_v1.py');core=load('sbc_amend_core',HERE/'sbc_p1_continuation_core_v1.py');entry=load('sbc_amend_entry',HERE/'sbc_p1_continuation_entry_v1.py')
 budget=json.loads((HERE/'P1_amendment_call_budget_v1.json').read_bytes());frozen=json.loads((HERE/'frozen_calibration_reuse_v1.json').read_bytes());ids=frozen['records'][0]['batch']
 def identity():
  idx=json.loads((HERE/'implementation_baseline_source_index_v1.json').read_bytes())
  for r in idx['files']:assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']
  oldtree=ast.parse((BASE/'p1_isolated_cpu_v1/bcsp_sbc_loss_v1.py').read_bytes());newtree=ast.parse((HERE/'bcsp_sbc_loss_pcap_v2.py').read_bytes())
  omit=lambda t:[ast.dump(n) for n in t.body if not isinstance(n,ast.FunctionDef) or n.name!='freeze_lambdas']
  assert omit(oldtree)==omit(newtree)
  for p in (HERE/'sbc_p1_continuation_core_v1.py',HERE/'sbc_p1_continuation_entry_v1.py'):
   tree=ast.parse(p.read_bytes());compile(tree,str(p),'exec')
   assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('step','Adam','AdamW','SGD','capture_native') for n in ast.walk(tree))
  return 'Original sources byte-identical; only freeze_lambdas AST changed in new loss; no optimizer or native capture calls'
 check('01_isolation_and_exact_loss_diff',identity)
 def real_calibration():
  rejected(lambda:legacy.freeze_lambdas(frozen['records']),'weighted loss/gradient ceiling')
  got=loss.freeze_lambdas(frozen['records']);assert got['lambda_H']==0.028274069723659118 and got['lambda_band']==0.00398726344172444
  events=[];candidate,encoding=core.calibrate(np,loss,frozen['records'],events.append)
  assert candidate['lambda_band']==got['lambda_band'] and events[-1]['event']=='lambda_frozen_for_admission'
  assert len(events[0]['gates']['S']['weighted'])==5
  return dict(old_failure_reproduced=True,new_H=got['lambda_H'],new_common_BS=got['lambda_band'],effective_FP32=encoding['lambda_band']['effective_FP32'])
 check('02_real_frozen_five_scalar_Pcap_and_FP32_boundary',real_calibration)
 def infeasible():
  rows=copy.deepcopy(frozen['records'])
  for r in rows:r['S']['grad_P']=r['grad_L0_P']*1e9
  events=[];rejected(lambda:core.calibrate(np,loss,rows,events.append),'ineffective weighted FC gradient');assert [r['event'] for r in events]==['calibration_candidate']
  bad=copy.deepcopy(frozen['records']);bad[0]['grad_L0_P']=0;rejected(lambda:loss.freeze_lambdas(bad),'denominator')
  bad=copy.deepcopy(frozen['records']);bad[0]['S']['grad_P']=float('nan');rejected(lambda:loss.freeze_lambdas(bad),'bad calibration')
  for r in rows:
   for a in ('H','B','S'):r[a].update(value=.01,grad_FC=r['grad_L0_FC']*50,grad_P=r['grad_L0_P']*100)
  got=loss.freeze_lambdas(rows);assert got['lambda_H']==got['lambda_band']==.005
  return 'Pcap applies to H and B/S; ineffective shared coefficient, zero denominator and NaN stop; candidate persisted before stop'
 check('03_infeasible_and_Pcap_dominant_cases',infeasible)
 def contract():
  q=dict(counts=core.LIMITS,timing_batch=ids,cases=[dict(case_id=c) for c in ids],model_seed=2026112102,head_seed=2026112402,
   parent=dict(environment=dict(CUDA_VISIBLE_DEVICES='GPU-TEST')),identity=dict(gpu_uuid='GPU-TEST'),resources=dict(wall_seconds=1800,torch_peak_bytes=20*1024**3),
   old_request_sha256='84a5e35eeb6a2b9f6bd747b224a5c714306650c0ee3e781ce36e7bef63d3707c')
  entry.validate(q,budget,frozen)
  for field in ('consumed','new_cumulative_limits'):
   bad=copy.deepcopy(budget);bad[field]['autograd_grad']=0;rejected(lambda:entry.validate(q,bad,frozen))
  bad=copy.deepcopy(q);bad['parent']['environment']['CUDA_VISIBLE_DEVICES']='GPU-OLD';rejected(lambda:entry.validate(bad,budget,frozen),'GPU')
  bad=copy.deepcopy(q);bad['timing_batch']=ids[::-1];rejected(lambda:entry.validate(bad,budget,frozen),'first mixed')
  assert core.LIMITS==budget['new_call_limits'] and sum(r['autograd_grad'] for r in budget['schedule'])==13
  return 'Exact28 FC/13grad/28backward, cumulative335full/50FC/36grad; changed order/GPU and reset consumed counts rejected'
 check('04_budget_and_fixed_batch_actual_entry_contract',contract)
 def auth():
  h='a'*64;q=dict(schema='bcsp-sbc-p1-pcap-continuation-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,training_authorized=False)
  a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=h);r=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256='b'*64)
  entry.authorize(q,h,a,'b'*64,r);rejected(lambda:entry.authorize(q,'c'*64,a,'b'*64,r),'full hash')
  old=dict(q,schema='bcsp-sbc-p1-cuda-v1');rejected(lambda:entry.authorize(old,h,a,'b'*64,r),'new pending')
  p=OUT/'bad_control.json';p.write_text('{}');rejected(lambda:entry.control(p,'0'*64),'exact control')
  proc=subprocess.run([sys.executable,'-I','-B',str(HERE/'sbc_p1_continuation_entry_v1.py'),'--help'],capture_output=True,timeout=10)
  assert proc.returncode==0 and b'--request-sha256' in proc.stdout
  return 'New schema/fullhash binding required; old request and bad control rejected; actual entry CLI works'
 check('05_authorization_and_real_CLI',auth)
 ch=helpers.load('sbc_amend_actual_chamfer',helpers.SOURCES['chamfer'][0]);original_model=helpers.original_loss(ch);actual_bridge=loss.FrozenChamferBridge(ch)
 def original_loss():
  torch.manual_seed(42);q=torch.randn(2,7,3);g=torch.randn(2,11,3);p=torch.randn(2,11,3,requires_grad=True)
  v,c,d,dist=actual_bridge.l0(q,p,g);a,b=original_model.get_loss((q,q[:,:0],p[:,:0],p),g,0);ref=a+b
  x=torch.autograd.grad(v,p,retain_graph=True)[0];y=torch.autograd.grad(ref,p)[0]
  torch.testing.assert_close(v,ref,rtol=0,atol=0);torch.testing.assert_close(x,y,rtol=0,atol=0);assert float(c)>0 and not c.requires_grad
  x=torch.tensor([.5,1.,2.,3.,4.],dtype=torch.float64,requires_grad=True);v=loss.band_phi(x);grad=torch.autograd.grad(v.sum(),x)[0];eps=1e-5
  fd=(loss.band_phi(x.detach()+eps)-loss.band_phi(x.detach()-eps))/(2*eps);assert float((fd-grad).abs().max())<=1e-5
  return 'Unmodified original get_loss and bridge exact values/gradients on small tensors; coarse constant retained; band derivative boundaries unchanged'
 check('06_real_original_loss_and_band_boundary',original_loss)
 env=dict(torch=torch,nn=nn);env['Mlp']=helpers.extract_class(helpers.SOURCES['mlp'][0],'Mlp',env);FC=helpers.extract_class(helpers.SOURCES['model'][0],'SimpleRebuildFCLayer',env)
 class Model(nn.Module):
  def __init__(self):
   super().__init__();self.decode_head=FC(768,step=32);self.prefix=nn.Linear(2,2);self.register_buffer('frozen_buffer',torch.tensor([2.]));self.decoder_type='fc';self.num_query=256;self.factor=32
  def forward(self,*a):raise AssertionError('Full forward forbidden in continuation')
 torch.manual_seed(123);model=Model().eval()
 for p in model.parameters():p.requires_grad_(False)
 h=torch.randn(8,256,384)*.01;q=torch.randn(8,256,3)*.01
 with torch.no_grad():p0=fc.replay_fc(model,h,q)
 g=(p0+torch.tensor([.02,0.,0.])).detach().contiguous();labels=torch.arange(8192).remainder(2).to(torch.uint8).repeat(8,1)
 batch=dict(H=h,Q=q,P0=p0,G=g,labels=labels,scale=torch.full((8,),80.),region_records=[dict(case_id=c,target_sha256=loss.tensor_sha(g[i]),labels_sha256=loss.tensor_sha(labels[i])) for i,c in enumerate(ids)])
 class Bridge:
  def l0(self,q,p,g):
   d=(p-g).square().sum(-1).sqrt();coarse=p.new_tensor(.01);dense=d.mean();return coarse+dense,coarse,dense,d
 bridge=Bridge();region=loss.bind_regions(g,labels,ids,batch['region_records'])
 for n,p in model.named_parameters():p.requires_grad_(n in fc.FC_SHAPES)
 pred=fc.replay_fc(model,h,q);l0,c,d,dist=bridge.l0(q,pred,g);objectives=dict(L0=l0,H=loss.auxiliary(dist,g,'H',regions=region),B=loss.auxiliary(dist,g,'B',batch['scale']),S=loss.auxiliary(dist,g,'S',batch['scale'],region))
 row=dict(L0=float(l0.detach()),batch=ids)
 for a,v in objectives.items():
  gs=torch.autograd.grad(v,tuple(dict(model.named_parameters())[n] for n in fc.FC_SHAPES)+(pred,),retain_graph=True);info=core.describe(torch,gs,list(fc.FC_SHAPES))
  if a=='L0':row.update(grad_L0_FC=info['FC'],grad_L0_P=info['P'])
  else:row[a]=dict(value=float(v.detach()),grad_FC=info['FC'],grad_P=info['P'])
 synthetic_rows=[copy.deepcopy(row) for _ in range(5)]
 for p in model.parameters():p.requires_grad_(False);p.grad=None
 del objectives,l0,c,d,dist,pred,gs
 class Ops:
  clock=0.
  def batch(self,wanted):assert wanted==ids;return batch
  def synchronize(self):pass
  def time(self):self.clock+=1.;return self.clock
  def reset_peak(self):pass
  def peak(self):return 1000000
  def free_bytes(self):return 2*1024**3
 def execute(fail=None):
  events=[];calls=dict(FC=0,autograd_grad=0,backward=0);handle=model.decode_head.register_forward_hook(lambda *a:calls.__setitem__('FC',calls['FC']+1))
  ag=torch.autograd.grad;back=torch.Tensor.backward
  def counted_grad(*a,**kw):calls['autograd_grad']+=1;return ag(*a,**kw)
  def counted_back(self,*a,**kw):calls['backward']+=1;return back(self,*a,**kw)
  torch.autograd.grad=counted_grad;torch.Tensor.backward=counted_back
  original=lambda q,p,g:bridge.l0(q,p,g)[0]+(1. if fail=='numeric' else 0.)
  samples=[0]
  def sample():
   samples[0]+=1
   if fail=='runtime' and samples[0]==5:raise ValueError('injected runtime after backward')
  try:result=core.run(torch,np,model,fc,loss,bridge,synthetic_rows,ids,Ops(),original,events.append,sample);error=None
  except ValueError as e:result=None;error=str(e)
  finally:torch.autograd.grad=ag;torch.Tensor.backward=back;handle.remove()
  return result,error,events,calls
 def success():
  result,error,events,calls=execute();assert error is None,error
  assert calls==dict(FC=28,autograd_grad=13,backward=28) and result['counts']==core.LIMITS
  assert all('phase' in e for e in events if e['event']=='call')
  assert result['before']==result['after'] and len([r for r in events if r['event']=='numeric_check'])==3 and len([r for r in events if r['event']=='actual_weighted_gradient'])==3
  for arm in ('R','H','B','S'):
   timed=[r for r in events if r['event']=='FC_iteration' and r['arm']==arm];assert len(timed)==7 and sum(r['measured'] for r in timed)==5
  assert events[-1]['event']=='terminal_state' and events[-1]['exact_match']
  (OUT/'artificial_complete_result_v1.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
  return dict(actual_calls=calls,full_model_forward=0,actual_FC_parameters=442976,state_RNG_flags_restored=True,artificial_diagonal_support_only=True)
 check('07_complete_actual_FC_counted_graph_28_13_28_0',success)
 def failures():
  for kind in ('numeric','runtime'):
   result,error,events,calls=execute(kind);assert result is None and error is not None
   assert any(r['event']=='core_failure' for r in events) and events[-1]['event']=='terminal_state' and events[-1]['exact_match'] and events[-1]['all_grad_none']
   if kind=='numeric':assert any(r['event']=='numeric_check' for r in events) and calls['backward']==0 and calls['autograd_grad']==4
   else:assert calls['backward']==5 and calls['autograd_grad']==4
   (OUT/('artificial_failure_'+kind+'_events_v1.json')).write_text(json.dumps(events,indent=2),encoding='utf-8')
  return 'Numerical mismatch and post-backward runtime failure both preserve counts, phase, trace, terminal fingerprint and cleanup; no update/retry'
 check('08_failure_evidence_and_restoration',failures)
 def arm_paths():
  counts=dict(H=0,B=0,S=0);original=loss.auxiliary
  def counted(*a,**kw):counts[a[2]]+=1;return original(*a,**kw)
  loss.auxiliary=counted
  try:r,error,events,calls=execute()
  finally:loss.auxiliary=original
  assert error is None,error;assert counts==dict(H=7,B=7,S=7)
  return dict(actual_auxiliary_calls=counts,R_auxiliary_calls=0)
 check('09_arm_specific_auxiliary_costs',arm_paths)
 assert not torch.cuda.is_initialized();receipt['status']='CPU_AMENDED_P1_CONTRACT_PASS_NOT_CUDA_OR_SCIENCE_PASS'
 receipt['source_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (HERE/'bcsp_sbc_loss_pcap_v2.py',HERE/'sbc_p1_continuation_core_v1.py',HERE/'sbc_p1_continuation_entry_v1.py',HERE/'P1_amendment_call_budget_v1.json',Path(__file__))};save()
if __name__=='__main__':main()
