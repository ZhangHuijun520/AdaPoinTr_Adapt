"""CPU contract checks:toy forward only; never load real weights or initialize CUDA."""
from pathlib import Path
from types import SimpleNamespace as NS
import ast,copy,hashlib,importlib.util,json,os,sys,tempfile,tarfile
import numpy as np
import torch
from torch import nn
HERE=Path(__file__).resolve().parent;OUT=HERE/'CPU_validation_v3'
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def rejected(fn):
 try:fn()
 except (ValueError,AssertionError,KeyError):return
 raise AssertionError('invalid input accepted')
def record(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 assert os.environ['CUDA_VISIBLE_DEVICES']=='-1' and not torch.cuda.is_initialized();torch.set_num_threads(2);OUT.mkdir();checks=[]
 m=load('sbc525_CPU',HERE/'ncp_C_native525_v1.py');fc=load('sbc525_CPU_fc',HERE.parent/'r_c_final_preparation_v1/payload_v1/bcsp_sbc_fc_capture_v3.py')
 scope=json.loads((HERE/'NCP_NRSKT_C_native525_scope_v1.json').read_bytes());matrix=json.loads((HERE/'NCP_C_four_arm_freeze_v1.json').read_bytes())
 def check(name,fn):
  try:detail=fn();checks.append(dict(check=name,status='PASS',details=detail))
  except BaseException as e:
   checks.append(dict(check=name,status='FAIL',error=repr(e)));write('CPU_FAILED_STOP_NO_RETRY');raise
  print('PASS',name,flush=True)
 def write(status):
  (OUT/'receipt_v1.json').write_text(json.dumps(dict(status=status,checks=checks,real_model_forwards=0,real_checkpoint_loads=0,CUDA_initialized=torch.cuda.is_initialized(),parameter_updates=0,sources=[record(p) for p in (HERE/'ncp_C_native525_v1.py',HERE/'NCP_NRSKT_C_native525_scope_v1.json',HERE/'NCP_C_four_arm_freeze_v1.json',Path(__file__))]),indent=2),encoding='utf-8')
 def scope_check():
  root=Path('outputs/cranial_bcsp_scq_foldC_training_preparation_20261113_v1/candidate_payload');fold=json.loads((root/'fold_binding.json').read_bytes());manifest=[json.loads(l) for l in (root/'manifest_8192.jsonl').read_text().splitlines()]
  m.validate_scope(scope,fold,manifest);m.validate_matrix(scope,matrix)
  bad=copy.deepcopy(scope);bad['case_ids'][0]=fold['folds']['C']['train_case_ids'][0];rejected(lambda:m.validate_scope(bad,fold,manifest))
  bad=copy.deepcopy(scope);bad['inputs'][0]['normalization']['scale']+=1.;rejected(lambda:m.validate_scope(bad,fold,manifest))
  bad=copy.deepcopy(matrix);bad['arms']['S']['counts']['optimizer_step']=779;rejected(lambda:m.validate_matrix(scope,bad))
  return '105 held-out cases/21 sources,actual path rows,five weights,complete780-step matrix;wrong split/frame/count rejected'
 check('01_actual_scope_and_training_matrix',scope_check)
 def auth():
  h='a'*64;a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=h);r=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256='b'*64)
  q=dict(schema='bcsp-ncp-C-native525-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,counts=m.COUNTS,arms=list(m.ARMS));m.authorize(q,h,a,'b'*64,r)
  bad=copy.deepcopy(q);bad['schema']='bcsp-sbc-S-D-FC780-training-v1';rejected(lambda:m.authorize(bad,h,a,'b'*64,r))
  rejected(lambda:m.authorize(q,'c'*64,a,'b'*64,r))
  budget=m.ForwardBudget(scope['case_ids']);rejected(lambda:budget.claim('S',scope['case_ids'][0]))
  for a in m.ARMS:
   for c in scope['case_ids']:budget.claim(a,c)
  budget.finish(525);rejected(lambda:budget.claim('N',scope['case_ids'][0]));rejected(lambda:budget.finish(524))
  return 'Only new Native525 authorization;five-by105 exact order;early finish/wrong arm/526th call rejected'
 check('02_authorization_and525_order_budget',auth)
 def identity():
  fake=dict(base_model={'x':torch.ones(1)},scq_prime_run_identity=dict(variant='A',fold='C',seed=2026112101),epoch=99,updates=3900)
  m.validate_checkpoint(fake,'N',scope)
  bad=copy.deepcopy(fake);bad['scq_prime_run_identity']['fold']='D';rejected(lambda:m.validate_checkpoint(bad,'N',scope))
  for a in m.ARMS[1:]:
   ck=dict(base_model={'x':torch.ones(1)},fold='C',arm=a,step=780,epoch=19,counts=scope['training_counts'][a],request_sha256=scope['training_request_sha256'][a],reference_index_sha256=scope['reference_index_sha256']);m.validate_checkpoint(ck,a,scope)
   for key,value in [('fold','D'),('arm','N'),('step',3900),('epoch',99),('request_sha256','0'*64),('reference_index_sha256','0'*64)]:
    bad=copy.deepcopy(ck);bad[key]=value;rejected(lambda:m.validate_checkpoint(bad,a,scope))
  donor={k:torch.zeros(shape) for k,shape in fc.FC_SHAPES.items()};donor['prefix']=torch.ones(2);trained={k:v.clone() for k,v in donor.items()};trained[next(iter(fc.FC_SHAPES))].add_(1.)
  merged=fc.merge_fc_state(donor,trained);assert torch.equal(merged['prefix'],donor['prefix'])
  bad=copy.deepcopy(trained);bad['prefix'].add_(1.);rejected(lambda:fc.merge_fc_state(donor,bad))
  # Exercise the actual construct/load function with tiny state dictionaries and a
  # constructor stub; no real model or checkpoint is loaded in this test.
  class Model:
   def load_state_dict(self,state,strict):assert strict;self.state=state
   def eval(self):return self
   def requires_grad_(self,flag):assert flag is False;return self
   def parameters(self):return [torch.empty(39907012,device='meta')]
  ctor_calls=[]
  def build(*args):ctor_calls.append(args[-2:]);return Model(),None
  toy=dict(checkpoints={a:dict(path=a) for a in m.ARMS},donor_seed=2026112101,head_seed=2026112402,training_request_sha256=scope['training_request_sha256'],training_counts=scope['training_counts'],full_state_map_sha256={},reference_index_sha256=scope['reference_index_sha256'])
  states={};checkpoints={}
  for a in m.ARMS:
   state=donor if a=='N' else trained;states[a]={n:fc.digest(t) for n,t in state.items()};toy['full_state_map_sha256'][a]=hashlib.sha256(json.dumps(states[a],sort_keys=True,separators=(',',':')).encode()).hexdigest()
   checkpoints[a]=dict(base_model=state,fold='C',arm=a,step=780,epoch=19,counts=scope['training_counts'].get(a),request_sha256=scope['training_request_sha256'].get(a),reference_index_sha256=scope['reference_index_sha256'])
   if a=='N':checkpoints[a].update(scq_prime_run_identity=dict(variant='A',fold='C',seed=2026112101),epoch=99,updates=3900)
  class Torch:
   @staticmethod
   def load(path,map_location,weights_only):assert map_location=='cpu' and weights_only;return checkpoints[path]
  fakefc=NS(merge_fc_state=fc.merge_fc_state,fingerprint=lambda model:dict(state={n:fc.digest(t) for n,t in model.state.items()}))
  for a in m.ARMS:m.construct_load(Torch,None,NS(build_model=build),NS(exact=lambda r:r['path']),{},toy,a,fakefc)
  assert ctor_calls==[(2026112101,2026112402)]*5
  bad=copy.deepcopy(toy);bad['full_state_map_sha256']['N']='0'*64;rejected(lambda:m.construct_load(Torch,None,NS(build_model=build),NS(exact=lambda r:r['path']),{},bad,'N',fakefc))
  return 'Actual strict-load path,seeds,four780 identities,whole-state digests and frozen non-FC merge exercised using tiny stubs;wrong identities/non-FC changes rejected'
 check('03_actual_construct_load_and_FC_only_identity',identity)
 def partial_boundary():
  x=np.zeros((8192,3),np.float32);row=dict(input=dict(path=str((OUT/'guard_fixture/input.npz').resolve())),partial_array_sha256=hashlib.sha256(x.tobytes()).hexdigest());access=[]
  class Archive:
   def __enter__(self):return self
   def __exit__(self,*unused):pass
   def __getitem__(self,key):access.append(key);assert key=='partial';return x
  class NP:
   float32=np.float32;isfinite=np.isfinite
   @staticmethod
   def load(path,allow_pickle):assert not allow_pickle;return Archive()
  m.load_partial(NP,NS(exact=lambda r:r['path']),row);assert access==['partial']
  bad=copy.deepcopy(row);bad['partial_array_sha256']='0'*64;rejected(lambda:m.load_partial(NP,NS(exact=lambda r:r['path']),bad))
  out=(OUT/'guard_fixture/output').resolve();guard=m.data_boundary(dict(inputs=[row],checkpoints={a:dict(path=str((OUT/(a+'.pth')).resolve())) for a in m.ARMS},case_ids=['case']),out)
  guard('open',(row['input']['path'],'r',os.O_RDONLY));guard('open',(str(out/'predictions/N_C__case.npz'),'w',os.O_WRONLY|os.O_CREAT))
  for p in ('/fake/G.npy','/fake/labels.npz','/fake/training_cache.npz','/outside/result.npz'):rejected(lambda p=p:guard('open',(p,'r',os.O_RDONLY)))
  rejected(lambda:guard('open',('/outside/file.txt','w',os.O_WRONLY|os.O_CREAT)))
  return 'Actual loader touches only partial;G/labels/cache/tensor substitution and outside writes rejected by data boundary'
 check('04_partial_only_access_and_payload_guard',partial_boundary)
 class Block(nn.Module):
  def __init__(self):super().__init__();self.attn=nn.Module();self.attn.mixer=nn.Identity()
 class Dec(nn.Module):
  def __init__(self):super().__init__();self.self_ssm=nn.Identity();self.cond_ssm=nn.Identity()
 class Toy(nn.Module):
  def __init__(self):
   super().__init__();self.base_model=nn.Module();self.base_model.encoder=nn.Module();self.base_model.encoder.blocks=nn.Module();self.base_model.encoder.blocks.blocks=nn.ModuleList([Block() for _ in range(6)]);self.base_model.decoder=nn.Module();self.base_model.decoder.blocks=nn.ModuleList([Dec() for _ in range(8)]);self.reduce_map=nn.Identity();self.decode_head=nn.Linear(384,96);self.break_identity=False;self.calls=0
  def forward(self,x):
   self.calls+=1;mix=[b.attn.mixer for b in self.base_model.encoder.blocks.blocks]+[v for b in self.base_model.decoder.blocks for v in (b.self_ssm,b.cond_ssm)]
   for v in mix+mix[:14]:v(x)
   h=self.reduce_map(x[:,:256].repeat(1,1,128));q=x[:,:256]+.001;p=(self.decode_head(h.clone() if self.break_identity else h).reshape(1,256,32,3)+q.unsqueeze(-2)).reshape(1,8192,3);return q,p
 class Native:
  @staticmethod
  def observe_once(t,n,model,x,arm):
   assert arm=='A'
   with torch.inference_mode():q,p=model(x)
   return dict(coarse=q[0].numpy(),prediction=p[0].numpy(),S=x[0,:256].numpy(),delta=np.full((256,3),.001,np.float32),parent_index=np.arange(256).repeat(32),token_index=np.arange(256))
 def observer():
  torch.manual_seed(3);model=Toy().eval().requires_grad_(False);x=torch.zeros(1,8192,3);before=fc.fingerprint(model)
  payload,d=m.observe(torch,np,Native,model,x);assert d['FC_input_shape']==[1,256,384] and d['FC_calls']==1 and d['SSM_calls']==36 and d['MultiheadAttention_calls']==0 and model.calls==1
  assert fc.fingerprint(model)==before and len(payload['parent_index'])==8192
  model.break_identity=True;rejected(lambda:m.observe(torch,np,Native,model,x));assert not model.decode_head._forward_pre_hooks and not model.reduce_map._forward_hooks
  return 'Actual observer hooks on a toy22-module/36-call graph;one Native/FC call,H object/byte identity,parent slots,state/RNG preservation and cleanup verified;not an actual CUDA Mamba pass'
 check('05_actual_FC_observer_identity_state_and_hook_cleanup',observer)
 def archive():
  with tempfile.TemporaryDirectory() as temp:
   out=Path(temp);saved=[]
   for i in range(525):
    p=out/(str(i)+'.npz');p.write_bytes(b'cpu archive fixture');saved.append(p)
   for n in ('started.json','events.jsonl','manifest.jsonl','inference_complete.json','resources.jsonl'):(out/n).write_text('{}',encoding='utf-8')
   r=m.pack(out,saved);assert r['members']==530 and len(json.loads((out/'archive_members.json').read_bytes()))==530
   with tarfile.open(out/r['name'],'r:gz') as t:assert len(t.getmembers())==530 and all(v.isfile() for v in t.getmembers())
   assert m.sha(out/r['name'])==r['sha256'] and m.sha(out/'archive_members.json')==r['member_listing_sha256']
  return 'Actual exclusive packer:525 prediction fixtures+5 evidence files,530 members and SHA/listing checks;no real predictions'
 check('06_actual_archive_member_counts_and_hashes',archive)
 assert not torch.cuda.is_initialized();write('NATIVE525_CPU_CONTRACT_PASS_TOY_ONLY_NOT_GPU_OR_PERFORMANCE_PASS')
if __name__=='__main__':main()
