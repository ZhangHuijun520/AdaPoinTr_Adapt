"""CPU-only S entry,real E/J/scale binding and paired FC update contract checks."""
from pathlib import Path
import ast,copy,hashlib,importlib.util,json,os,sys,time,traceback
import numpy as np
import torch
from torch import nn
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;R=BASE/'c1_training_preparation_v1';OUT=HERE/'CPU_validation_v1'
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def rejected(fn,word=None):
 try:fn()
 except ValueError as e:
  if word:assert word in str(e),(word,str(e))
  return
 raise AssertionError('invalid contract accepted')
def main():
 assert os.environ['CUDA_VISIBLE_DEVICES']=='-1' and not torch.cuda.is_initialized();torch.set_num_threads(2);OUT.mkdir();begun=time.perf_counter();checks=[]
 def save(status):
  (OUT/'receipt_v1.json').write_text(json.dumps(dict(status=status,checks=checks,seconds=time.perf_counter()-begun,CUDA_calls=0,full_model_forwards=0,real_checkpoint_loads=0,real_case_FC_forwards=0),indent=2),encoding='utf-8')
 def check(n,fn):
  try:r=fn();checks.append(dict(check=n,status='PASS',details=r));save('RUNNING');print('PASS',n,flush=True)
  except BaseException:checks.append(dict(check=n,status='FAIL',traceback=traceback.format_exc()));save('CPU_FAILED_STOP_NO_AUTOMATIC_RETRY');raise
 entry=load('sbc_SD_cpu_entry',HERE/'sbc_S_C_training_entry_v1.py');core=load('sbc_SD_cpu_core',R/'sbc_fc_training_core_v1.py')
 fc=load('sbc_SD_cpu_fc',BASE/'p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py');loss=load('sbc_SD_cpu_loss',BASE/'p1_calibration_amendment_v1/bcsp_sbc_loss_pcap_v2.py')
 adapter=load('sbc_SD_cpu_adapter',BASE/'p1_isolated_cpu_v1/bcsp_sbc_train_adapter_v1.py');helper=load('sbc_SD_cpu_helper',BASE/'p1_isolated_cpu_v1/verify_sbc_cpu_v4.py')
 order=json.loads((R/'C1_shared_order_v1.json').read_bytes());assets=json.loads((R/'C1_training_asset_manifest_v1.json').read_bytes());contract=json.loads((R/'C1_shared_contract_v1.json').read_bytes())
 credentials={a:json.loads((HERE/(a+'_C_pairing_freeze_credential_v1.json')).read_bytes()) for a in ('R','H','B')};credential=credentials['R'];initial=json.loads((R/'C1_shared_initial_state_v1.json').read_bytes());lambdas=json.loads((R/'C1_shared_lambda_freeze_v1.json').read_bytes())
 def unchanged():
  receipt=json.loads((R/'CPU_validation_v1/receipt_v1.json').read_bytes())
  for row in receipt['sources']:assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
  t=ast.parse((HERE/'sbc_S_C_training_entry_v1.py').read_bytes());compile(t,str(HERE/'sbc_S_C_training_entry_v1.py'),'exec')
  assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('capture_native','randperm','train') for n in ast.walk(t))
  s=(HERE/'sbc_S_C_training_entry_v1.py').read_text();assert "adapter.FCOnlyAdapter,'S',order" in s and "epoch=19,arm='S'" in s
  assert lambdas['coefficients']['lambda_band']['value']==0.00398726344172444
  return 'R sources/shared core unchanged; S selected in actual run and final checkpoint; exact admitted lambda_band'
 check('01_frozen_shared_sources_and_S_route',unchanged)
 q=json.loads((R/'SBC_R_C_FC780_execution_request_vtsubp_v1.json').read_bytes());q['arm']='S';q['counts']['autograd_grad']=10;q['schema']='bcsp-sbc-S-C-FC780-training-v1';q['paired_R_request_sha256']=credential['request_sha256'];q['paired_R_checkpoint']=credential['final_checkpoint'];q['paired_H_request_sha256']=credentials['H']['request_sha256'];q['paired_H_checkpoint']=credentials['H']['final_checkpoint'];q['paired_B_request_sha256']=credentials['B']['request_sha256'];q['paired_B_checkpoint']=credentials['B']['final_checkpoint'];q['common_start']['active_coefficient']=0.00398726344172444
 def contracts():
  bad=copy.deepcopy(q);bad['fold']='D';rejected(lambda:entry.validate(bad,contract,order,assets),'C fold')
  bad=copy.deepcopy(order);bad['batch_content_sha256_by_step'][0]='0'*64;rejected(lambda:entry.validate(q,contract,bad,assets),'content keys')
  entry.validate(q,contract,order,assets);entry.validate_pair(q,credentials,initial);core.validate_order(order)
  bad=copy.deepcopy(q);bad['checkpoint']=credential['final_checkpoint'];rejected(lambda:entry.validate_pair(bad,credentials,initial),'common mother')
  bad=copy.deepcopy(q);bad['bindings']['order']['sha256']='0'*64;rejected(lambda:entry.validate_pair(bad,credentials,initial),'same paired order')
  bad=copy.deepcopy(q);bad['counts']['autograd_grad']=0;rejected(lambda:entry.validate(bad,contract,order,assets),'S only780')
  return 'Same mother (not trained R), exact RNG/order/lambda bindings and780/10 contract; substitutions rejected'
 check('02_pairing_and_training_budget',contracts)
 def authorize():
  h='a'*64;a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=h);rt=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256='b'*64)
  entry.authorize(q,h,a,'b'*64,rt);wrong=copy.deepcopy(q);wrong['schema']='bcsp-sbc-R-C-FC780-training-v1';rejected(lambda:entry.authorize(wrong,h,a,'b'*64,rt),'pending S')
  rejected(lambda:entry.authorize(q,'c'*64,a,'b'*64,rt),'exact hash')
  return 'R training authorization cannot authorize S; new exact S hash required'
 check('03_no_inherited_execution_authorization',authorize)
 local=json.loads((R/'C1_local_asset_sources_v1.json').read_bytes())['cases'];local={r['case_id']:r for r in local};lookup={}
 for r in assets['cases']:
  for kind in ('cache','point','labels'):lookup[r[kind]['path']]=local[r['case_id']][kind]
 class Support:
  @staticmethod
  def exact(r):
   l=lookup[r['path']];p=Path(l['path']);b=p.read_bytes();assert len(b)==r['bytes']==l['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']==l['sha256'];return p
 arrays={}
 def labels():
  arrays.update(entry.load_training_rows(assets['cases'],Support,np));assert len(arrays)==315
  return dict(real_training_rows_verified=315*8192,real_scales_verified=315,actual_loader_H_Q_GT_scale_labels=True,model_calls=0)
 check('04_actual_315_GT_scale_and_label_loading_path',labels)
 records={r['case_id']:r for r in assets['cases']}
 def batch():
  ids=order['steps'][0]['case_ids'];batch=entry.batch_from_rows(torch,np,arrays,records,ids,'cpu')
  assert set(batch)=={'H','Q','G','scale','labels','region_records'} and batch['scale'].shape==(8,) and batch['scale'].dtype==torch.float32
  assert torch.equal(batch['scale'],torch.tensor([records[c]['scale'] for c in ids],dtype=torch.float32))
  loss.bind_regions(batch['G'],batch['labels'],ids,batch['region_records']).validate(batch['G'])
  badlabels=batch['labels'].clone();badlabels[0,0]=1-badlabels[0,0];rejected(lambda:loss.bind_regions(batch['G'],badlabels,ids,batch['region_records']),'label bytes')
  badrecords=copy.deepcopy(batch['region_records']);badrecords[0]['case_id']='wrong';rejected(lambda:loss.bind_regions(batch['G'],batch['labels'],ids,badrecords),'case ID')
  reverse=ids[::-1];b2=entry.batch_from_rows(torch,np,arrays,records,reverse,'cpu');assert torch.equal(b2['G'][0],batch['G'][-1]) and b2['scale'][0]==batch['scale'][-1] and torch.equal(b2['labels'][0],batch['labels'][-1])
  rejected(lambda:entry.batch_from_rows(torch,np,arrays,records,[ids[0]]*8,'cpu'),'batch8')
  bad=copy.deepcopy(records);bad[ids[0]]['scale']+=1.;rejected(lambda:entry.batch_from_rows(torch,np,arrays,bad,ids,'cpu'),'scale binding')
  for value in (0.,-1.,float('nan')):
   badcase=copy.deepcopy(assets['cases'][0]);badcase['scale']=value;rejected(lambda:entry.load_training_rows([badcase],Support,np),'positive scale')
  return 'Actual fixed/reversed batch retains frozen GT/physical-scale alignment; duplicate IDs, wrong scales, zero/negative/nonfinite scales rejected; E/J labels byte-bound; changed labels and wrong case IDs rejected'
 check('05_actual_batch_scale_binding_and_negative_cases',batch)
 del arrays
 env=dict(torch=torch,nn=nn);env['Mlp']=helper.extract_class(helper.SOURCES['mlp'][0],'Mlp',env);FC=helper.extract_class(helper.SOURCES['model'][0],'SimpleRebuildFCLayer',env)
 class Model(nn.Module):
  def __init__(self):
   super().__init__();self.decode_head=FC(768,32);self.prefix=nn.Linear(2,2);self.register_buffer('persistent',torch.tensor([2.]));self.decoder_type='fc';self.num_query=256;self.factor=32
  def forward(self,*a):raise AssertionError('full forward not allowed')
 def training_path():
  torch.manual_seed(123);m=Model().eval()
  for p in m.parameters():p.requires_grad_(False)
  h=torch.randn(8,256,384)*.01;c=torch.randn(8,256,3)*.01
  with torch.no_grad():p=fc.replay_fc(m,h,c)
  g=(p+torch.tensor([.02,0.,0.])).detach().contiguous();lab=torch.arange(8192).remainder(2).to(torch.uint8).repeat(8,1)
  init=dict(model_fingerprint_before_FC_unfreeze=fc.fingerprint(m),starting_RNG_sha256=fc.fingerprint(m)['rng']);events=[];sample_calls=[0]
  class Bridge:
   def l0(self,q,p,g):
    d=(p-g).square().sum(-1).sqrt();coarse=p.new_tensor(.01);dense=d.mean();return coarse+dense,coarse,dense,d
  class Ops:
   def batch(self,ids):return dict(H=h,Q=c,G=g,scale=torch.full((8,),100.),labels=lab,region_records=[dict(case_id=x,target_sha256=loss.tensor_sha(g[i]),labels_sha256=loss.tensor_sha(lab[i])) for i,x in enumerate(ids)])
  def sample():
   sample_calls[0]+=1
   if sample_calls[0]==3:raise ValueError('ARTIFICIAL_STOP_BEFORE_THIRD_UPDATE')
  def no_final(*a):raise AssertionError('No final checkpoint for incomplete run')
  rejected(lambda:core.run(torch,m,fc,loss,Bridge(),adapter.FCOnlyAdapter,'S',order,init,lambdas,Ops(),events.append,sample,lambda *a:None,no_final),'ARTIFICIAL_STOP')
  steps=[r['record'] for r in events if r['event']=='step_complete'];assert len(steps)==2 and 'diagnostic' in steps[0] and 'diagnostic' not in steps[1]
  assert all(r['coefficient']==0.00398726344172444 and 0<r['auxiliary']<1 for r in steps)
  assert all(abs(r['loss']-(r['L0']+r['coefficient']*r['auxiliary']))<1e-7 for r in steps)
  f=next(r for r in events if r['event']=='training_failure');assert f['counts']==dict(full_forward=0,FC_forward=2,loss=2,backward=2,optimizer_step=2,autograd_grad=2,exposures=16,dropped_positions=0)
  after=fc.fingerprint(m);before=init['model_fingerprint_before_FC_unfreeze'];assert after['rng']==before['rng'] and after['buffers']==before['buffers'] and all(after['state'][n]==v for n,v in before['state'].items() if n not in fc.FC_SHAPES)
  (OUT/'artificial_S_two_update_events_v1.json').write_text(json.dumps(events,indent=2),encoding='utf-8')
  return dict(artificial_FC_updates=2,monitor_autograd=2,actual_lambda_band=True,prefix_buffers_RNG_preserved=True,no_real_data_model_forward=True)
 check('06_actual_S_FC_optimizer_monitor_and_failure_path',training_path)
 def band_numeric():
  mm=torch.tensor([[0.,1.,2.,3.,4.,2.]]).repeat_interleave(32,dim=1).requires_grad_();scale=torch.tensor([100.]);g=torch.zeros(1,192,3);labels=torch.tensor([[0,0,0,0,1,1]],dtype=torch.uint8).repeat_interleave(32,dim=1)
  ids=['synthetic'];records=[dict(case_id=ids[0],target_sha256=loss.tensor_sha(g[0]),labels_sha256=loss.tensor_sha(labels[0]))]
  regions=loss.bind_regions(g,labels,ids,records)
  value=loss.auxiliary(mm/scale[:,None],g,'S',scale,regions)
  assert torch.allclose(value,torch.tensor(.5625))
  grad=torch.autograd.grad(value,mm)[0];assert torch.allclose(grad,torch.tensor([[0.,0.,.09375,0.,0.,.1875]]).repeat_interleave(32,dim=1)/32)
  # Unequal region sizes prove equal E/J means, not global row averaging; saturated rows remain included.
  assert not torch.allclose(value,loss.auxiliary(mm.detach()/scale[:,None],g,'B',scale))
  rejected(lambda:loss.auxiliary(mm.detach(),g,'S',torch.tensor([-1.]),regions),'nonpositive')
  rejected(lambda:loss.auxiliary(mm.detach(),g,'S',scale,None),'missing bound regions')
  return 'Frozen1-3mm band,physical scale,equal E/J regional means,all saturated rows and boundary/interior gradients verified; distinct from global B on unequal region sizes'
 check('07_equal_EJ_band_physical_units_and_gradient_contract',band_numeric)
 assert not torch.cuda.is_initialized();save('S_ENTRY_AND_REGION_SCALE_BINDING_CPU_PASS_NOT_GPU_OR_TRAINING_PASS')
 r=json.loads((OUT/'receipt_v1.json').read_bytes());r['sources']=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in (HERE/'sbc_S_C_training_entry_v1.py',R/'sbc_fc_training_core_v1.py',BASE/'p1_isolated_cpu_v1/bcsp_sbc_train_adapter_v1.py',BASE/'p1_calibration_amendment_v1/bcsp_sbc_loss_pcap_v2.py',Path(__file__))]
 (OUT/'receipt_v1.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
if __name__=='__main__':main()
