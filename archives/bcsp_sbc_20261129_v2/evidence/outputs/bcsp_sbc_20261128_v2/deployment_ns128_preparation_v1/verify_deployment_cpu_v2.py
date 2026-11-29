"""CPU-only timing contracts; fake CUDA/weights exercise actual worker scheduling."""
from pathlib import Path
from contextlib import nullcontext
from types import SimpleNamespace
import copy,hashlib,importlib.util,json,sys
import numpy as np

D=Path(__file__).resolve().parent;OUT=D/'CPU_validation_v2';OUT.mkdir(exist_ok=False)
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
core=load('timing_core_cpu',D/'sbc_deployment_core_v1.py');w=load('timing_worker_cpu',D/'sbc_deployment_worker_v2.py')
q=json.loads((D/'deployment128_local_candidate_v1.json').read_bytes());scope=json.loads((D/'SBC_NS_deployment128_scope_v1.json').read_bytes());checks=[]
def check(name,fn):
 try:r=fn();checks.append(dict(check=name,status='PASS',detail=r))
 except BaseException as exc:
  checks.append(dict(check=name,status='FAIL',error=repr(exc)));save(OUT/'failed_checks.json',checks);raise
 print('PASS '+name,flush=True)
def reject(fn):
 try:fn()
 except (ValueError,KeyError):return True
 raise AssertionError('Invalid fixture accepted')
def schedule_check():
 s=core.schedule(scope['case_ids']);assert s==scope['schedule'] and len(s)==128 and len({r['block'] for r in s})==12
 for p in core.PATHS:
  for a in ('N','S'):
   assert sum(r['warmup'] and r['path']==p and r['arm']==a for r in s)==2
   for cid in scope['case_ids']:assert sorted(r['repeat'] for r in s if not r['warmup'] and r['arm']==a and r['path']==p and r['case_id']==cid)==[0,1,2]
 return dict(warmup=8,measured=120,fixed_blocks=12)
check('T01_exact128_fixed_case_schedule',schedule_check)
def budget():
 b=core.Budget(scope['schedule']);reject(lambda:b.claim(scope['schedule'][1]))
 for r in scope['schedule']:b.claim(r)
 b.finish();reject(lambda:b.claim(scope['schedule'][0]));return True
check('T02_out_of_order_and129th_call_rejected',budget)
def authorization():
 x=copy.deepcopy(q);x['status']='AWAITING_EXPLICIT_USER_AUTHORIZATION';h='a'*64;a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=h);r=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256='b'*64)
 w.authorize(x,h,a,'b'*64,r);y=copy.deepcopy(x);y['counts']['forward']=129;reject(lambda:w.authorize(y,h,a,'b'*64,r));reject(lambda:w.authorize(x,h,dict(a,user_authorization_text='no hash'),'b'*64,r));return True
check('T03_request_authorization_and_count_guards',authorization)
def timing_boundaries():
 all_events={}
 for path in core.PATHS:
  events=[];times=iter([100,1100])
  def clock():events.append('clock');return next(times)
  cuda=SimpleNamespace(synchronize=lambda _:events.append('sync'),reset_peak_memory_stats=lambda _:events.append('reset'),memory_allocated=lambda _:100,memory_reserved=lambda _:200,max_memory_allocated=lambda _:1000,max_memory_reserved=lambda _:2000)
  t=SimpleNamespace(cuda=cuda,inference_mode=nullcontext)
  def transfer(x):events.append('transfer');return x
  def model(x):events.append('forward');return x
  _,r=core.measure(t,model,1,path,transfer=transfer,clock_ns=clock)
  assert r['seconds']==1e-6 and events.count('forward')==1 and events[-2:]==['sync','clock']
  if path==core.PATHS[0]:assert events.index('clock')<events.index('transfer')<events.index('forward')
  else:assert events.index('transfer')<events.index('clock')<events.index('forward')
  all_events[path]=events
 return all_events
check('T04_actual_measure_cold_hot_transfer_sync_boundaries',timing_boundaries)
def summaries():
 rows=[dict(r,seconds=(1. if r['arm']=='N' else 1.09),peak_allocated_bytes=(1000 if r['arm']=='N' else 1001),peak_reserved_bytes=2000,resident_allocated_bytes=100,resident_reserved_bytes=200,post_forward_resources=dict(used_MiB=100)) for r in scope['schedule']]
 s=core.summarize(np,rows);assert s['all_preregistered_timing_thresholds_pass']
 for p in core.PATHS:assert s['groups'][p]['S']['samples']==30 and abs(s['groups'][p]['S']['P95_seconds']-1.09)<1e-12
 changed=copy.deepcopy(rows)
 for r in changed:
  if r['arm']=='S':r['seconds']=1.101
 assert not core.summarize(np,changed)['all_preregistered_timing_thresholds_pass'];reject(lambda:core.summarize(np,rows[:-1]))
 return 'All30 samples included; original P50/P95/16MiB gates and missing-row rejection'
check('T05_percentiles_all_samples_and_fixed_thresholds',summaries)
def input_binding():
 prior=json.loads((D/'local_scope_preparation_receipt_v1.json').read_bytes())
 for local,row in zip(prior['local_input_records'],scope['inputs']):
  assert rec(local['path'])==local
  with np.load(local['path'],allow_pickle=False) as z:a=z['partial']
  assert a.shape==(8192,3) and a.dtype==np.float32 and hashlib.sha256(a.tobytes()).hexdigest()==row['partial_array_sha256']
 return dict(real_training_inputs_verified=10,GT_read=False)
check('T06_ten_preselected_real_partial_rows_and_bytes',input_binding)
# Actual worker.run with fake device operations and toy full-forward outputs.
class Tensor:
 def __init__(self,a):self.a=a
 def unsqueeze(self,axis):return Tensor(np.expand_dims(self.a,axis))
 def to(self,*a):return self
 def detach(self):return self
 def cpu(self):return self
 def contiguous(self):return self
 def numpy(self):return self.a
 @property
 def dtype(self):return self.a.dtype
 @property
 def shape(self):return self.a.shape
class Param:
 requires_grad=False
 def __init__(self):self.device=SimpleNamespace(type='cpu')
 def numel(self):return 39907012
class Model:
 training=False
 def __init__(self,arm):self.arm=arm;self.p=Param();self.calls=0
 def parameters(self):return [self.p]
 def buffers(self):return []
 def modules(self):return [self]
 def to(self,where):self.p.device.type='cpu' if where=='cpu' else 'cuda';return self
 def __call__(self,x):self.calls+=1;return Tensor(x.a[:,:256,:].copy()),Tensor(x.a.copy()+(0 if self.arm=='N' else .01))
def complete_worker():
 target=OUT/'artificial_worker';target.mkdir();helper=SimpleNamespace(assert_numeric=lambda t:None);models={};events=[];samples=[]
 cuda=SimpleNamespace(init=lambda:None,synchronize=lambda _:None,reset_peak_memory_stats=lambda _:None,memory_allocated=lambda _:100,memory_reserved=lambda _:200,max_memory_allocated=lambda _:1000,max_memory_reserved=lambda _:2000,empty_cache=lambda:None)
 t=SimpleNamespace(cuda=cuda,float32=np.dtype('float32'),from_numpy=lambda a:Tensor(a),inference_mode=nullcontext)
 def build(torch,helper,constructor,support,parent,s,arm,fc):models[arm]=Model(arm);return models[arm]
 def partial(np,support,row):return np.linspace(0,1,8192*3,dtype=np.float32).reshape(8192,3)
 nw=SimpleNamespace(data_boundary=lambda *args:lambda *args:None,construct_load=build,load_partial=partial)
 native=SimpleNamespace(prepare_models=lambda p,s:(t,np,helper,None))
 fc=SimpleNamespace(fingerprint=lambda m:dict(state=dict(weight=m.arm),buffers={},modes=dict(root=m.training),requires_grad=dict(weight=m.p.requires_grad),rng='0'*64))
 def loader(name,r):
  return {'sbc_timing_native525':nw,'sbc_timing_native':native,'sbc_timing_constructor':object(),'sbc_timing_core':core,'sbc_timing_fc':fc}[name]
 def sample(peak=None):
  r=dict(used_MiB=100,peak=peak);samples.append(r);return r
 old=w.load;w.load=loader
 try:r=w.run(copy.deepcopy(q),copy.deepcopy(scope),None,target,events.append,sample)
 finally:w.load=old
 assert sum(m.calls for m in models.values())==128 and all(m.calls==64 for m in models.values()) and len(events)==256
 assert len(samples)==128 and len((target/'measurements.jsonl').read_bytes().splitlines())==128
 fp=json.loads((target/'model_state_fingerprints.json').read_bytes());assert fp['before']==fp['after'] and len(fp['residency'])==12
 assert all(m.p.device.type=='cpu' for m in models.values()) and r['counts']==core.COUNTS
 return dict(toy_complete_forward_calls=128,CPU_only=True,real_model_forward_calls=0,CUDA_initializations=0)
check('T07_actual_worker_run_full128_toy_calls_state_restoration',complete_worker)
def static_review():
 import ast
 tree=ast.parse((D/'sbc_deployment_worker_v2.py').read_bytes());compile(tree,'worker','exec')
 text=ast.unparse(tree)
 assert 'observe_once' not in text and 'register_forward_hook' not in text and 'optimizer' not in {n.attr for n in ast.walk(tree) if isinstance(n,ast.Attribute)}
 assert 'core.measure' in text and 'nw.construct_load' in text and 'nw.load_partial' in text and 'before == after' in text
 return 'Actual original construction reused; uninstrumented full model call timed; no new warmup/preflight/FC replay'
check('T08_actual_worker_graph_and_no_timed_hooks',static_review)
def deadline_check():
 from datetime import datetime
 deadline=datetime.fromisoformat(q['hard_deadline_UTC']).timestamp()
 w.check_deadline(q,deadline-q['resources']['wall_seconds']-1)
 reject(lambda:w.check_deadline(q,deadline-q['resources']['wall_seconds']+1))
 return 'Full900-second budget must fit original deadline'
check('T09_original_deadline_full_budget_guard',deadline_check)
receipt=dict(status='DEPLOYMENT128_TARGETED_CPU_CONTRACT_PASS_NOT_CUDA_OR_LATENCY_PASS',checks=checks,passed=len(checks),sources={n:rec(D/n) for n in ('sbc_deployment_core_v1.py','sbc_deployment_worker_v2.py')},test=rec(Path(__file__)),real_training_inputs_hashed=10,artificial_worker_complete_forwards=128,real_model_forward_calls=0,CUDA_initializations=0,torch_imported='torch' in sys.modules,limitations=['128-forward scheduler exercised on toy output geometry and fake CUDA operations only','Timing boundary ordering tested using an injected clock; CPU tests do not establish CUDA performance, memory or model quality','Historical native construction is reused by exact source binding; no real checkpoint loaded in tests','No server operations performed in this validation'])
assert not receipt['torch_imported'];save(OUT/'CPU_validation_receipt_v1.json',receipt)
print(json.dumps(dict(status=receipt['status'],passed=len(checks),real_forward_calls=0)))
