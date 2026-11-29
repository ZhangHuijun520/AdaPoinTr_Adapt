"""CPU-only H entry/actual label batching/paired FC update contract checks."""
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
 entry=load('sbc_HD_cpu_entry',HERE/'sbc_H_C_training_entry_v1.py');core=load('sbc_HD_cpu_core',R/'sbc_fc_training_core_v1.py')
 fc=load('sbc_HD_cpu_fc',BASE/'p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py');loss=load('sbc_HD_cpu_loss',BASE/'p1_calibration_amendment_v1/bcsp_sbc_loss_pcap_v2.py')
 adapter=load('sbc_HD_cpu_adapter',BASE/'p1_isolated_cpu_v1/bcsp_sbc_train_adapter_v1.py');helper=load('sbc_HD_cpu_helper',BASE/'p1_isolated_cpu_v1/verify_sbc_cpu_v4.py')
 order=json.loads((R/'C1_shared_order_v1.json').read_bytes());assets=json.loads((R/'C1_training_asset_manifest_v1.json').read_bytes());contract=json.loads((R/'C1_shared_contract_v1.json').read_bytes())
 credential=json.loads((HERE/'R_C_pairing_freeze_credential_v1.json').read_bytes());initial=json.loads((R/'C1_shared_initial_state_v1.json').read_bytes());lambdas=json.loads((R/'C1_shared_lambda_freeze_v1.json').read_bytes())
 def unchanged():
  receipt=json.loads((R/'CPU_validation_v1/receipt_v1.json').read_bytes())
  for row in receipt['sources']:assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
  t=ast.parse((HERE/'sbc_H_C_training_entry_v1.py').read_bytes());compile(t,str(HERE/'sbc_H_C_training_entry_v1.py'),'exec')
  assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('capture_native','randperm','train') for n in ast.walk(t))
  s=(HERE/'sbc_H_C_training_entry_v1.py').read_text();assert "adapter.FCOnlyAdapter,'H',order" in s and "epoch=19,arm='H'" in s
  assert lambdas['coefficients']['lambda_H']['value']==0.028274069723659118
  return 'R sources/shared core unchanged; H selected in actual run and final checkpoint; exact admitted lambda_H'
 check('01_frozen_shared_sources_and_H_route',unchanged)
 q=json.loads((R/'SBC_R_C_FC780_execution_request_vtsubp_v1.json').read_bytes());q['arm']='H';q['counts']['autograd_grad']=10;q['schema']='bcsp-sbc-H-C-FC780-training-v1';q['paired_R_request_sha256']=credential['request_sha256'];q['paired_R_checkpoint']=credential['final_checkpoint']
 def contracts():
  bad=copy.deepcopy(q);bad['fold']='D';rejected(lambda:entry.validate(bad,contract,order,assets),'C fold')
  bad=copy.deepcopy(order);bad['batch_content_sha256_by_step'][0]='0'*64;rejected(lambda:entry.validate(q,contract,bad,assets),'content keys')
  entry.validate(q,contract,order,assets);entry.validate_pair(q,credential,initial);core.validate_order(order)
  bad=copy.deepcopy(q);bad['checkpoint']=credential['final_checkpoint'];rejected(lambda:entry.validate_pair(bad,credential,initial),'common mother')
  bad=copy.deepcopy(q);bad['bindings']['order']['sha256']='0'*64;rejected(lambda:entry.validate_pair(bad,credential,initial),'same paired order')
  bad=copy.deepcopy(q);bad['counts']['autograd_grad']=0;rejected(lambda:entry.validate(bad,contract,order,assets),'H only780')
  return 'Same mother (not trained R), exact RNG/order/lambda bindings and780/10 contract; substitutions rejected'
 check('02_pairing_and_training_budget',contracts)
 def authorize():
  h='a'*64;a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=h);rt=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256='b'*64)
  entry.authorize(q,h,a,'b'*64,rt);wrong=copy.deepcopy(q);wrong['schema']='bcsp-sbc-R-C-FC780-training-v1';rejected(lambda:entry.authorize(wrong,h,a,'b'*64,rt),'pending H')
  rejected(lambda:entry.authorize(q,'c'*64,a,'b'*64,rt),'exact hash')
  return 'R training authorization cannot authorize H; new exact H hash required'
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
  return dict(real_training_rows_verified=315*8192,actual_loader_H_Q_GT_labels=True,model_calls=0)
 check('04_actual_315_label_and_GT_row_loading_path',labels)
 records={r['case_id']:r for r in assets['cases']}
 def batch():
  ids=order['steps'][0]['case_ids'];b=entry.batch_from_rows(torch,np,arrays,records,ids,'cpu');regions=loss.bind_regions(b['G'],b['labels'],ids,b['region_records']);regions.validate(b['G'])
  reverse=ids[::-1];b2=entry.batch_from_rows(torch,np,arrays,records,reverse,'cpu');assert torch.equal(b2['G'][0],b['G'][-1])
  bad=b['labels'].clone();bad[0,0]=1-bad[0,0];rejected(lambda:loss.bind_regions(b['G'],bad,ids,b['region_records']),'label bytes')
  rejected(lambda:entry.batch_from_rows(torch,np,arrays,records,[ids[0]]*8,'cpu'),'batch8')
  badrecords=copy.deepcopy(b['region_records']);badrecords[0]['case_id']='wrong';rejected(lambda:loss.bind_regions(b['G'],b['labels'],ids,badrecords),'case ID')
  return 'Actual fixed/shuffled batch GT and E/J remain aligned; changed label bytes, duplicate IDs and wrong record IDs rejected'
 check('05_actual_batch_region_binding_and_negative_cases',batch)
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
   def batch(self,ids):return dict(H=h,Q=c,G=g,labels=lab,region_records=[dict(case_id=x,target_sha256=loss.tensor_sha(g[i]),labels_sha256=loss.tensor_sha(lab[i])) for i,x in enumerate(ids)])
  def sample():
   sample_calls[0]+=1
   if sample_calls[0]==3:raise ValueError('ARTIFICIAL_STOP_BEFORE_THIRD_UPDATE')
  def no_final(*a):raise AssertionError('No final checkpoint for incomplete run')
  rejected(lambda:core.run(torch,m,fc,loss,Bridge(),adapter.FCOnlyAdapter,'H',order,init,lambdas,Ops(),events.append,sample,lambda *a:None,no_final),'ARTIFICIAL_STOP')
  steps=[r['record'] for r in events if r['event']=='step_complete'];assert len(steps)==2 and 'diagnostic' in steps[0] and 'diagnostic' not in steps[1]
  assert all(r['coefficient']==0.028274069723659118 and r['auxiliary'] is not None for r in steps)
  f=next(r for r in events if r['event']=='training_failure');assert f['counts']==dict(full_forward=0,FC_forward=2,loss=2,backward=2,optimizer_step=2,autograd_grad=2,exposures=16,dropped_positions=0)
  after=fc.fingerprint(m);before=init['model_fingerprint_before_FC_unfreeze'];assert after['rng']==before['rng'] and after['buffers']==before['buffers'] and all(after['state'][n]==v for n,v in before['state'].items() if n not in fc.FC_SHAPES)
  (OUT/'artificial_H_two_update_events_v1.json').write_text(json.dumps(events,indent=2),encoding='utf-8')
  return dict(artificial_FC_updates=2,monitor_autograd=2,actual_lambda_H=True,prefix_buffers_RNG_preserved=True,no_real_data_model_forward=True)
 check('06_actual_H_FC_optimizer_monitor_and_failure_path',training_path)
 assert not torch.cuda.is_initialized();save('H_ENTRY_AND_LABEL_BINDING_CPU_PASS_NOT_GPU_OR_TRAINING_PASS')
 r=json.loads((OUT/'receipt_v1.json').read_bytes());r['sources']=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in (HERE/'sbc_H_C_training_entry_v1.py',R/'sbc_fc_training_core_v1.py',BASE/'p1_isolated_cpu_v1/bcsp_sbc_train_adapter_v1.py',BASE/'p1_calibration_amendment_v1/bcsp_sbc_loss_pcap_v2.py',Path(__file__))]
 (OUT/'receipt_v1.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
if __name__=='__main__':main()
