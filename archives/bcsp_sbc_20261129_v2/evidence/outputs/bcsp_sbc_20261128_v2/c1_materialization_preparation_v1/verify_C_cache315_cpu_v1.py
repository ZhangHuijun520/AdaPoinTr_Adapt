"""Artificial C315 CPU dispatch, seed/fold guards, real frozen FC capture. No real model."""
from pathlib import Path
from types import SimpleNamespace
import ast,copy,hashlib,importlib.util,json,sys
import numpy as np
import torch
from torch import nn

D=Path(__file__).resolve().parent;BASE=D.parent;P=BASE.parents[1];OUT=D/'cache315_CPU_validation_v1';OUT.mkdir(exist_ok=False)
torch.set_num_threads(2)
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def h(b):return hashlib.sha256(b).hexdigest()
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=h(b))
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def reject(fn):
 try:fn()
 except ValueError:return True
 raise AssertionError('Invalid artificial contract accepted')
entry=load('C315_entry_cpu',D/'sbc_C_cache315_entry_v1.py');fc=load('C315_capture_cpu',BASE/'p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py');stats=load('C315_support_cpu',BASE/'p0b_pilot15_preparation_v1/sbc_pilot_support_v1.py')
types=('bilateral','frontoorbital','parietotemporal','random_1','random_2');ids=[f'cpu__{i:03d}__{t}' for i in range(63) for t in types];pilot=[];used=set()
for t in types:
 chosen=[]
 for cid in ids:
  src=cid.split('__')[1]
  if cid.endswith('__'+t) and src not in used:chosen.append(cid);used.add(src)
  if len(chosen)==3:break
 pilot+=chosen
counts=dict(full_forward=315,native_FC_calls=315,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0)
q0=dict(fold='C',mother_seed=2026112101,head_seed=2026112402,refinement_seed=2026112807,checkpoint=dict(path='ARTIFICIAL',sha256='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022'),canonical_case_ids_315=ids,replay_case_ids_15=pilot,cases=[dict(case_id=c,source_id='cpu:'+c.split('__')[1]) for c in ids],counts=counts,support_gate=dict(active_rows_min=32,active_fraction_min=.1,distinct_parent_groups_min=16,TV_min=.1,joint_cases_min=252,sources_ge3_joint_min=50,joint_per_source_min=3,joint_per_type_min=45))
checks=[]
def check(n,fn):
 try:r=fn();checks.append(dict(check=n,status='PASS',detail=r))
 except BaseException as e:checks.append(dict(check=n,status='FAIL',error=repr(e)));save(OUT/'failed_checks.json',checks);raise
 print('PASS '+n,flush=True)
def schedule():
 entry.validate_schedule(q0)
 for key,val in [('mother_seed',2026112102),('fold','D'),('refinement_seed',2026112809)]:
  q=copy.deepcopy(q0);q[key]=val;reject(lambda:entry.validate_schedule(q))
 q=copy.deepcopy(q0);q['cases'].reverse();reject(lambda:entry.validate_schedule(q))
 q=copy.deepcopy(q0);q['counts']['cache_FC_replay']=315;reject(lambda:entry.validate_schedule(q))
 return dict(full315=True,exact15_replays=True,D_seed_and_wrong_fold_rejected=True)
check('C01_C_seed_order315_and15_replay_budget',schedule)
metric=dict(E=dict(n=1024,active_rows=1024,active_fraction=1.,distinct_parents=32,support_pass=True),J=dict(n=7168,active_rows=7168,active_fraction=1.,distinct_parents=224,support_pass=True),support_pass=True,TV=.375)
records=[dict(case_id=c,source_id='cpu:'+c.split('__')[1],metrics=copy.deepcopy(metric)) for c in ids]
def joint():
 assert entry.joint_decision(records)['joint_cases']==315
 for mode in ('total','source','type'):
  r=copy.deepcopy(records)
  for j,v in enumerate(r):
   bad=j<64 if mode=='total' else int(v['case_id'].split('__')[1])<14 and v['case_id'].split('__')[2] in types[:3] if mode=='source' else v['case_id'].endswith('__bilateral') and int(v['case_id'].split('__')[1])<19
   if bad:v['metrics']['TV']=None
  assert entry.joint_decision(r)['status']=='FULL315_SUPPORT_OR_TV_STOP'
 reject(lambda:entry.joint_decision(records[:-1]));return 'Original joint/source/type intersection gates preserved'
check('C02_original_support_TV_source_type_gates',joint)
def auth():
 q=dict(schema='bcsp-sbc-C1-cache315-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False);a=dict(schema='bcsp-development-authorization-v1',request_sha256='a'*64,explicit_user_authorization=True,user_authorization_text='a'*64);r=dict(schema='bcsp-development-runtime-v1',request_sha256='a'*64,authorization_sha256='b'*64)
 entry.authorize(q,'a'*64,a,'b'*64,r);reject(lambda:entry.authorize(q,'c'*64,a,'b'*64,r));return True
check('C03_exact_separate_hash_authorization',auth)
def extract(p,name,env):
 n=next(n for n in ast.parse(p.read_bytes()).body if isinstance(n,ast.ClassDef) and n.name==name);exec(compile(ast.Module(body=[n],type_ignores=[]),str(p),'exec'),env);return env[name]
def actual_FC():
 env=dict(torch=torch,nn=nn);extract(P/'outputs/cranial_bcsp_geov1_20261024/implementation_candidate_v4/overlay/models/Transformer_utils.py','Mlp',env);FC=extract(P/'outputs/bcsp_publish_20261104_v2/models/AdaPoinTr.py','SimpleRebuildFCLayer',env)
 class Prefix(nn.Module):
  def forward(self,x):return x[:,:256,:1].expand(-1,-1,384),x[:,:256],0,None
 class Model(nn.Module):
  def __init__(self):
   super().__init__();self.decoder_type='fc';self.num_query=256;self.factor=32;self.base_model=Prefix();self.reduce_map=nn.Linear(384,384);self.decode_head=FC(768,32)
  def forward(self,x):
   a,q,*_=self.base_model(x);a=self.reduce_map(a);return q,(self.decode_head(a)+q.unsqueeze(-2)).reshape(1,8192,3)
 model=Model().eval().requires_grad_(False);x=torch.randn(1,8192,3);prov=dict(case_id='CPU',source_id='CPU',partial_sha256=fc.digest(x[0]),donor_sha256=q0['checkpoint']['sha256'],source_sha256='1'*64,center=[0,0,0],scale=1.)
 hits=[];hook=model.decode_head.register_forward_hook(lambda *a:hits.append(1))
 try:
  a=fc.capture_native(model,x,prov,verify_replay=False);assert len(hits)==1;hits.clear();b=fc.capture_native(model,x,prov,verify_replay=True);assert len(hits)==2
  assert all(torch.equal(a[k],b[k]) for k in ('H','Q','P0','parent_id'))
 finally:hook.remove()
 return dict(real_frozen_FC_class=True,artificial_prefix=True,FC_calls_no_replay=1,FC_calls_replay=2)
check('C04_actual_FC_H_Q_P0_consumer_and_replay',actual_FC)
def full_run():
 work=OUT/'toy315';work.mkdir();out=work/'output';out.mkdir();x=np.zeros((8192,3),np.float32);lab=np.array([0]*1024+[1]*7168,np.uint8)
 point=work/'point.npz';label=work/'label.npz';np.savez(point,partial=x,implant=x);np.savez(label,labels_G=lab)
 fold=work/'fold.json';save(fold,dict(folds=dict(C=dict(train_case_ids=ids,train_sources=['cpu:'+f'{i:03d}' for i in range(63)],dev_case_ids=['SEALED_DEV'],dev_sources=['SEALED_SOURCE']))))
 fp=dict(state=dict(p='fixture'),buffers={},modes={'':False},requires_grad=dict(p=False),rng='0'*64)
 q=copy.deepcopy(q0);q.update(parent=dict(identity={},implementation=dict(oasg_entry=dict(sha256='1'*64)),fold=rec(fold)),identity={},bindings={k:dict(path=k) for k in ('native','constructor','capture','stats')},resources=dict(torch_peak_bytes=1024),mother_full_state_map_sha256=h(json.dumps(fp['state'],sort_keys=True,separators=(',',':')).encode()))
 for row in q['cases']:row.update(point=rec(point),labels=rec(label),target_sha256=h(x.tobytes()),labels_array_sha256=h(lab.tobytes()),partial_sha256=h(x.tobytes()),center=[0,0,0],scale=1.)
 class Model(nn.Module):
  def __init__(self):super().__init__();self.p=nn.Parameter(torch.ones(1))
  def to(self,*a,**k):return self
 hits=[];seeds=[]
 def capture(model,x,prov,*,verify_replay):
  hits.append((prov['case_id'],verify_replay));return dict(H=torch.zeros(1,256,384),Q=torch.zeros(1,256,3),P0=torch.zeros(1,8192,3),parent_id=torch.arange(256).repeat_interleave(32),trace=['coarse','reduce_map','FC_input','FC_output'],hashes={})
 def build(*args):seeds.append(args[-2:]);return Model(),None
 mods=dict(native=SimpleNamespace(prepare_models=lambda q,s:(torch,np,SimpleNamespace(),None)),constructor=SimpleNamespace(build_model=build),capture=SimpleNamespace(check_fc=lambda m:None,fingerprint=lambda m:fp,capture_native=capture),stats=SimpleNamespace(nearest=lambda *a:(torch.full((8192,),2.),torch.arange(8192)),summarize=stats.summarize))
 original=(entry.load,torch.load,torch.Tensor.cuda,torch.cuda.max_memory_allocated,entry.sys.addaudithook);events=[];samples=[]
 try:
  entry.load=lambda n,p:mods[str(p)];torch.load=lambda *a,**k:dict(base_model=dict(p=torch.ones(1)),scq_prime_run_identity=dict(variant='A',fold='C',seed=2026112101),epoch=99,updates=3900);torch.Tensor.cuda=lambda self,*a,**k:self;torch.cuda.max_memory_allocated=lambda *a:128;entry.sys.addaudithook=lambda x:None
  result=entry.run(q,SimpleNamespace(exact=lambda r:Path(r['path'])),out,events.append,samples.append)
 finally:entry.load,torch.load,torch.Tensor.cuda,torch.cuda.max_memory_allocated,entry.sys.addaudithook=original
 assert result['status']=='FULL315_JOINT_SUPPORT_PASS' and result['counts']==counts and len(hits)==315 and sum(v for _,v in hits)==15
 assert [c for c,_ in hits]==ids and seeds==[(2026112101,2026112402)] and len(list(out.glob('*.npz')))==315 and len(events)==len(samples)==630
 assert result['state_before']==result['state_after'] and result['fold']=='C' and not torch.cuda.is_initialized()
 return dict(artificial_full_dispatches=315,artificial_extra_FC_replays=15,real_model_forwards=0,model_checkpoint_calls_stubbed=True)
check('C05_actual_C315_worker_loop_seed_identity_cache_counts',full_run)
def boundary():
 root=(OUT/'guard_output').resolve();root.mkdir();a=(OUT/'a.npz').resolve();lab=(OUT/'lab.npz').resolve();cp=(OUT/'mother.pth').resolve();g=entry.data_boundary(dict(cases=[dict(point=dict(path=str(a)),labels=dict(path=str(lab)))],checkpoint=dict(path=str(cp))),root)
 g('open',(str(a),'rb',0));g('open',(str(root/'cache.npz'),'wb',0x241));reject(lambda:g('open',(str(OUT/'unexpected.npz'),'rb',0)));reject(lambda:g('open',(str(a),'wb',0x241)))
 tree=ast.parse((D/'sbc_C_cache315_entry_v1.py').read_bytes());assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('backward','step') for n in ast.walk(tree));return True
check('C06_exact_training_payload_guard_and_no_update_calls',boundary)
receipt=dict(status='C1_CACHE315_TARGETED_CPU_CONTRACT_PASS_NOT_CUDA_OR_SUPPORT_PASS',passed=len(checks),checks=checks,sources={n:rec(p) for n,p in [('constructor',D/'sbc_C_constructor_adapter_v1.py'),('entry',D/'sbc_C_cache315_entry_v1.py'),('capture',BASE/'p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py'),('support_stats',BASE/'p0b_pilot15_preparation_v1/sbc_pilot_support_v1.py')]},test=rec(Path(__file__)),real_model_forward_calls=0,real_checkpoints_loaded=0,CUDA_initialized=torch.cuda.is_initialized(),training_steps=0,server_operations=0,limitations=['Complete315 dispatch uses fake load/model and artificial arrays; does not establish real CUDA compatibility, support/TV or scientific efficacy','Actual frozen FC reconstruction/capture validated using artificial prefix only','C315 label independent replay is a separate evidence chain; no labels inferred from predictions'])
save(OUT/'CPU_receipt_v1.json',receipt);print(json.dumps(dict(status=receipt['status'],passed=len(checks),real_model_calls=0)))
