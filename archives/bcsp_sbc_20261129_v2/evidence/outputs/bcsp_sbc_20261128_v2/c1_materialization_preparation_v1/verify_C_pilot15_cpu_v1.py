"""Actual pilot.run with explicit toy CPU replacements; no real model or checkpoint."""
from pathlib import Path
from types import SimpleNamespace
import ast,copy,hashlib,importlib.util,json,sys
import numpy as np
import torch
from torch import nn

D=Path(__file__).resolve().parent;BASE=D.parent;OUT=D/'pilot15_CPU_validation_v1';OUT.mkdir(exist_ok=False)
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def sha(b):return hashlib.sha256(b).hexdigest()
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def reject(fn):
 try:fn()
 except ValueError:return
 raise AssertionError('Invalid fixture accepted')
entry=load('CpilotCPU',D/'sbc_C_pilot15_entry_v1.py');stats=load('CpilotStats',BASE/'p0b_pilot15_preparation_v1/sbc_pilot_support_v1.py');torch.set_num_threads(2)
checks=[]
def check(n,fn):
 try:r=fn();checks.append(dict(check=n,status='PASS',detail=r))
 except BaseException as e:checks.append(dict(check=n,status='FAIL',error=repr(e)));save(OUT/'failed_checks.json',checks);raise
 print('PASS '+n,flush=True)
types=('bilateral','frontoorbital','parietotemporal','random_1','random_2');ids=[f'cpu__{i:03d}__{t}' for j,t in enumerate(types) for i in range(j*3,j*3+3)]
q=dict(schema='bcsp-sbc-C1-pilot15-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,fold='C',mother_seed=2026112101,head_seed=2026112402,counts=dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0),cases=[dict(case_id=c,source_id='cpu:'+c.split('__')[1]) for c in ids])
a=dict(schema='bcsp-development-authorization-v1',request_sha256='a'*64,explicit_user_authorization=True,user_authorization_text='a'*64);rt=dict(schema='bcsp-development-runtime-v1',request_sha256='a'*64,authorization_sha256='b'*64)
def auth():
 entry.authorize(q,'a'*64,a,'b'*64,rt)
 for field,value in [('fold','D'),('mother_seed',2026112102),('counts',dict(q['counts'],full_forward=16))]:
  x=copy.deepcopy(q);x[field]=value;reject(lambda:entry.authorize(x,'a'*64,a,'b'*64,rt))
 return 'C identity,15full+15replay and separate hash guards'
check('P01_exact_pilot15_C_contract_authorization',auth)
def run_fixture():
 work=OUT/'toy';work.mkdir();out=work/'output';out.mkdir();x=np.zeros((8192,3),np.float32);lab=np.array([0]*1024+[1]*7168,np.uint8)
 point=work/'point.npz';label=work/'label.npz';np.savez(point,partial=x,implant=x);np.savez(label,labels_G=lab)
 fold=work/'fold.json';save(fold,dict(folds=dict(C=dict(train_case_ids=ids,dev_case_ids=['SEALED_DEV']))))
 fp=dict(state=dict(p='fixture'),buffers={},modes={'':False},requires_grad=dict(p=False),rng='0'*64)
 z=copy.deepcopy(q);z.update(parent=dict(identity={},implementation=dict(oasg_entry=dict(sha256='1'*64)),fold=rec(fold)),identity={},bindings={k:dict(path=k) for k in ('native','prefix','fc','stats')},checkpoint=dict(path='ARTIFICIAL',sha256='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022'),resources=dict(torch_peak_bytes=1024),mother_full_state_map_sha256=sha(json.dumps(fp['state'],sort_keys=True,separators=(',',':')).encode()))
 for r in z['cases']:r.update(point=rec(point),labels=rec(label),partial_sha256=sha(x.tobytes()),target_sha256=sha(x.tobytes()),labels_array_sha256=sha(lab.tobytes()),center=[0,0,0],scale=1.)
 class Model(nn.Module):
  def __init__(self):super().__init__();self.p=nn.Parameter(torch.ones(1))
  def to(self,*a,**k):return self
 seeds=[];hits=[]
 def build(*a):seeds.append(a[-2:]);return Model(),None
 def capture(model,x,prov):
  hits.append(prov['case_id']);return dict(H=torch.zeros(1,256,384),Q=torch.zeros(1,256,3),P0=torch.zeros(1,8192,3),parent_id=torch.arange(256).repeat_interleave(32),trace=['coarse','reduce_map','FC_input','FC_output'],hashes={})
 mods=dict(native=SimpleNamespace(prepare_models=lambda *a:(torch,np,SimpleNamespace(),None)),prefix=SimpleNamespace(build_model=build),fc=SimpleNamespace(check_fc=lambda *a:None,fingerprint=lambda *a:fp,capture_native=capture),stats=SimpleNamespace(nearest=lambda *a:(torch.full((8192,),2.),torch.arange(8192)),summarize=stats.summarize))
 original=(entry.load,torch.load,torch.Tensor.cuda,torch.cuda.max_memory_allocated,entry.sys.addaudithook);events=[];samples=[]
 try:
  entry.load=lambda n,p:mods[str(p)];torch.load=lambda *a,**k:dict(base_model=dict(p=torch.ones(1)),scq_prime_run_identity=dict(variant='A',fold='C',seed=2026112101),epoch=99,updates=3900);torch.Tensor.cuda=lambda self,*a,**k:self;torch.cuda.max_memory_allocated=lambda *a:128;entry.sys.addaudithook=lambda *a:None
  result=entry.run(z,SimpleNamespace(exact=lambda r:Path(r['path'])),out,events.append,lambda:samples.append(1))
 finally:entry.load,torch.load,torch.Tensor.cuda,torch.cuda.max_memory_allocated,entry.sys.addaudithook=original
 assert result['counts']==q['counts'] and result['status']=='PILOT_SUPPORT_PASS' and hits==ids and seeds==[(2026112101,2026112402)] and len(events)==30 and len(samples)==30
 assert result['state_before']==result['state_after'] and len(list(out.glob('*.npz')))==15 and result['TV_gate_applied'] is False
 return dict(toy_full_dispatches=15,toy_FC_replay_budget=15,real_model_calls=0,actual_C_builder_seed_forwarded=True)
check('P02_actual_C15_worker_run_and_cache_state',run_fixture)
def sourcecheck():
 src=(D/'sbc_C_pilot15_entry_v1.py').read_text();tree=ast.parse(src)
 assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('backward','step') for n in ast.walk(tree))
 assert "monitor_thread.join(20)" in src and "need(not monitor_thread.is_alive()" in src and 'thread.join' not in src.replace('monitor_thread.join','')
 assert not torch.cuda.is_initialized();return True
check('P03_no_training_and_monitor_freeze_order',sourcecheck)
receipt=dict(status='C1_PILOT15_TARGETED_CPU_CONTRACT_PASS_NOT_CUDA_OR_SUPPORT_PASS',checks=checks,passed=len(checks),sources={n:rec(D/n) for n in ('sbc_C_constructor_adapter_v1.py','sbc_C_pilot15_entry_v1.py')},test=rec(Path(__file__)),real_model_calls=0,real_checkpoint_loads=0,CUDA_initialized=torch.cuda.is_initialized(),training_steps=0,server_operations=0,limitations=['Toy CPU model and explicit checkpoint/CUDA replacement; trueCUDA and real C support remain untested','Actual frozen FC observer and real registered seed constructor are tested in separate CPU evidence; no real model was instantiated'])
save(OUT/'CPU_receipt_v1.json',receipt);print(json.dumps(dict(status=receipt['status'],passed=len(checks))))
