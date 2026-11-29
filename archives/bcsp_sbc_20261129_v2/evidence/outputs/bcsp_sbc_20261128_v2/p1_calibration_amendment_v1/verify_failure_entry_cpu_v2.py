"""Artificial stdlib-only test of real entry main failure serialization; no model import."""
import hashlib,importlib.util,json,os,socket,sys
from pathlib import Path
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent;OUT=HERE/'CPU_failure_entry_v2'
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,v):p.write_text(json.dumps(v,indent=2),encoding='utf-8')
def main():
 OUT.mkdir();p=HERE/'sbc_p1_continuation_entry_v1.py';s=importlib.util.spec_from_file_location('sbc_artificial_entry_main',p);entry=importlib.util.module_from_spec(s);s.loader.exec_module(entry)
 helper=OUT/'artificial_support.py'
 helper.write_text("from pathlib import Path\nimport hashlib\ndef exact(r):\n p=Path(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'];return p\ndef clean(p):return Path(p)\ndef resources(*args,**kwargs):return dict(used_MiB=1,free_MiB=24000,rss_bytes=10000000,disk_free_bytes=10*1024**3,output_bytes=0)\n",encoding='utf-8')
 budget=HERE/'P1_amendment_call_budget_v1.json';cal=HERE/'frozen_calibration_reuse_v1.json';ids=json.loads(cal.read_bytes())['records'][0]['batch']
 paths=[str((OUT/n).resolve()) for n in ('request.json','authorization.json','runtime.json')]
 q=dict(schema='bcsp-sbc-p1-pcap-continuation-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,training_authorized=False,
  counts=entry.COUNTS,timing_batch=ids,cases=[dict(case_id=c) for c in ids],model_seed=2026112102,head_seed=2026112402,
  identity=dict(hostname=socket.gethostname(),uid=1000,python_realpath=str(Path(sys.executable).resolve()),gpu_uuid='-1'),
  parent=dict(environment=dict(CUDA_VISIBLE_DEVICES='-1'),p2_support=rec(helper),site_packages=str(OUT.resolve())),
  resources=dict(wall_seconds=1800,torch_peak_bytes=20*1024**3),bindings=dict(worker=rec(p),budget=rec(budget),calibration=rec(cal)),reused_assets=[],
  output=str((OUT/'artificial_output').resolve()),control_paths=paths,old_request_sha256='84a5e35eeb6a2b9f6bd747b224a5c714306650c0ee3e781ce36e7bef63d3707c')
 save(Path(paths[0]),q);h=rec(Path(paths[0]))['sha256'];auth=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text='ARTIFICIAL CPU fixture '+h)
 save(Path(paths[1]),auth);save(Path(paths[2]),dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=rec(Path(paths[1]))['sha256']))
 argv=[str(p)]
 for k,path in zip(('request','authorization','runtime'),paths):argv.extend(['--'+k,path,'--'+k+'-sha256',rec(Path(path))['sha256']])
 counts=dict(full_forward=0,native_FC_calls=0,extra_FC_forward=1,autograd_grad=4,backward=0,optimizer_step=0)
 def injected_run(q,support,out,emit,sample):
  emit(dict(event='core_failure',phase='ARTIFICIAL_NUMERIC_FIXTURE',counts=counts,traceback='artificial core failure'))
  emit(dict(event='terminal_state',counts=counts,fingerprint=dict(artificial=True),exact_match=True,all_grad_none=True))
  raise ValueError('ARTIFICIAL_CPU_FAILURE_NO_MODEL')
 entry.run=injected_run
 entry.sys=SimpleNamespace(flags=SimpleNamespace(isolated=1,no_site=1),dont_write_bytecode=True,executable=sys.executable,path=list(sys.path),modules=sys.modules)
 saved_environment=os.environ.get('CUDA_VISIBLE_DEVICES');os.environ['CUDA_VISIBLE_DEVICES']='-1'
 saved_argv=sys.argv;old_uid=getattr(os,'getuid',None);os.getuid=lambda:1000;sys.argv=argv
 try:code=entry.main()
 finally:
  sys.argv=saved_argv
  if saved_environment is None:os.environ.pop('CUDA_VISIBLE_DEVICES',None)
  else:os.environ['CUDA_VISIBLE_DEVICES']=saved_environment
  if old_uid is None:del os.getuid
  else:os.getuid=old_uid
 out=Path(q['output']);failure=json.loads((out/'failure.json').read_bytes());events=[json.loads(s) for s in (out/'events.jsonl').read_text().splitlines()]
 assert code==1 and failure['status']=='FAILED_STOP_NO_RETRY' and failure['counts']==counts and failure['phase']=='ARTIFICIAL_NUMERIC_FIXTURE'
 assert failure['terminal_state']['exact_match'] and 'ARTIFICIAL_CPU_FAILURE_NO_MODEL' in failure['traceback']
 assert failure['request_sha256']==h and events[-1]['event']=='failure' and not (out/'completion.json').exists()
 save(OUT/'receipt_v1.json',dict(status='CPU_ACTUAL_ENTRY_FAILURE_PERSISTENCE_PASS',checks=['real main authorization/control/hash path','artificial support boundary only','failure.json phase/count/trace/request/terminal identity','no completion on failure','exit code1 no retry'],
  source=rec(p),test_source=rec(Path(__file__)),model_imports=0,CUDA_operations=0,server_operations=0,
  limitation='Artificial injected run and support replace GPU construction/resource helpers only; core gradient/fingerprint behavior tested separately on actual CPU FC.'))
 print(json.dumps(dict(status='CPU_ACTUAL_ENTRY_FAILURE_PERSISTENCE_PASS',checks=5,CUDA=0)))
if __name__=='__main__':main()
