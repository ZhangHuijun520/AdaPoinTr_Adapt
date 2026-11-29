"""Artificial actual-main control and monitor-finalization path; no real model/CUDA."""
from pathlib import Path
from types import SimpleNamespace
import copy,hashlib,importlib.util,json,os,socket,sys
D=Path(__file__).resolve().parent;OUT=D/'pilot_main_CPU_validation_v2';OUT.mkdir(exist_ok=False)
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def put(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f)
 return rec(p)
spec=importlib.util.spec_from_file_location('Cpilot_actualmainCPU',D/'sbc_C_pilot15_entry_v1.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
checkpoint=OUT/'mother.fixture';checkpoint.write_bytes(b'artificial checkpoint placeholder')
supportsrc=OUT/'support.fixture';supportsrc.write_bytes(b'artificial read-only support placeholder')
checks=[]
def one(failure):
 tag='failure' if failure else 'success';root=OUT/tag;root.mkdir();output=root/'new_output';p=root/'request.json'
 q=dict(schema='bcsp-sbc-C1-pilot15-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,fold='C',mother_seed=2026112101,head_seed=2026112402,counts=dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0),cases=[dict(case_id='CPU'+str(i),source_id='SOURCE'+str(i),point=rec(checkpoint),labels=rec(checkpoint)) for i in range(15)],identity=dict(hostname=socket.gethostname(),uid=1000,python_realpath=str(Path(sys.executable).resolve()),gpu_uuid='-1'),parent=dict(p2_support=rec(supportsrc),environment={},site_packages=str(OUT)),bindings=dict(worker=rec(D/'sbc_C_pilot15_entry_v1.py')),checkpoint=rec(checkpoint),reused_assets=[],output=str(output),resources=dict(wall_seconds=1800))
 ap=root/'authorization.json';rp=root/'runtime.json';q['control_paths']=[str(p),str(ap),str(rp)];qr=put(p,q)
 ar=put(ap,dict(schema='bcsp-development-authorization-v1',request_sha256=qr['sha256'],explicit_user_authorization=True,user_authorization_text='Artificial main fixture '+qr['sha256']))
 rr=put(rp,dict(schema='bcsp-development-runtime-v1',request_sha256=qr['sha256'],authorization_sha256=ar['sha256']))
 old=(sys.argv,w.load,w.run,sys.flags,getattr(os,'getuid',None));calls=[]
 def exact(r):assert rec(r['path'])==r;return Path(r['path'])
 support=SimpleNamespace(exact=exact,resources=lambda *a,**k:dict(used_MiB=0))
 def run(*args):
  calls.append(1)
  if failure:raise ValueError('ARTIFICIAL_MAIN_FAILURE')
  return dict(status='PILOT_SUPPORT_PASS',counts=q['counts'])
 try:
  sys.argv=['fixture','--request',str(p),'--request-sha256',qr['sha256'],'--authorization',str(ap),'--authorization-sha256',ar['sha256'],'--runtime',str(rp),'--runtime-sha256',rr['sha256']]
  w.load=lambda *a:support;w.run=run;sys.flags=SimpleNamespace(**{**{k:getattr(sys.flags,k) for k in dir(sys.flags) if not k.startswith('_') and not callable(getattr(sys.flags,k))},'isolated':1,'no_site':1});os.getuid=lambda:1000
  if failure:
   try:w.main()
   except ValueError as ex:assert str(ex)=='ARTIFICIAL_MAIN_FAILURE'
   else:raise AssertionError('Failure was swallowed')
   assert not (output/'completion.json').exists() and json.loads((output/'events.jsonl').read_text().splitlines()[-1])['event']=='failure'
  else:
   assert w.main()==0 and json.loads((output/'completion.json').read_bytes())['request_sha256']==qr['sha256']
  assert len(calls)==1
 finally:
  sys.argv,w.load,w.run,sys.flags=old[:4]
  if old[4] is None:del os.getuid
  else:os.getuid=old[4]
 return dict(check='actual_main_'+tag,status='PASS',actual_model_calls=0,actual_CUDA_calls=0,run_replaced_by_explicit_sentinel=True)
for failure in (False,True):checks.append(one(failure));print('PASS '+checks[-1]['check'],flush=True)
receipt=dict(status='C1_PILOT_ACTUAL_MAIN_CPU_CONTRACT_PASS_WITH_SENTINEL',checks=checks,passed=2,entry=rec(D/'sbc_C_pilot15_entry_v1.py'),test=rec(Path(__file__)),real_model_calls=0,CUDA_calls=0,scope='Actual authorize/control/parent output/monitor start-stop/completion/failure flow; run() is an explicit artificial sentinel; sys no-site and LinuxUID supplied only in test fixture')
with (OUT/'CPU_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
print(json.dumps(dict(status=receipt['status'],passed=2)))
