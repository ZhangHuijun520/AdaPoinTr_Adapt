"""Actual four frozen provider Python files under real guard; native execution stubbed."""
import hashlib,importlib,importlib.abc,importlib.util,json,os,sys,traceback,types
from pathlib import Path
config=json.loads(Path(sys.argv[1]).read_bytes());q=config['request'];case=config['case'];root=Path(q['parent']['project']);out=Path(config['output'])
# Real CPU torch classes support unchanged provider class definitions, never point kernels.
sys.path.insert(0,config['CPU_site_packages'])
import torch
import torch.nn.functional
assert not torch.cuda.is_initialized()
def bootstrap(name,r):
 b=Path(r['path']).read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
 s=importlib.util.spec_from_file_location(name,r['path']);m=importlib.util.module_from_spec(s);sys.modules[name]=m;exec(compile(b,r['path'],'exec',dont_inherit=True),m.__dict__);return m
worker=bootstrap('ncp_provider_real_worker_fixture',q['bindings']['worker'])
events=[]
def observe(event,args):
 if event!='open' or isinstance(args[0],int):return
 p=os.path.normcase(os.path.abspath(os.fsdecode(args[0])));r=os.path.normcase(str(root))
 if p==r or p.startswith(r+os.sep):events.append(dict(path=p,mode=args[1],flags=args[2]))
sys.addaudithook(observe);sys.addaudithook(worker.project_file_guard(q,out))
imports=worker.load('ncp_real_provider_import_policy',Path(q['bindings']['source_loader']['path']),q['bindings']['source_loader'])
policy=imports.install(q);worker._SOURCE_ONLY_POLICY=policy
assert sys.dont_write_bytecode and sys.flags.isolated and sys.flags.no_site
native_access=[]
class NativeStub(types.ModuleType):
 def __getattr__(self,name):
  if name.startswith('__'):raise AttributeError(name)
  native_access.append(name);raise AssertionError('CPU_NATIVE_EXECUTION_FORBIDDEN '+name)
stub=NativeStub('pointnet2_ops._ext')
class MissingBinary(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname=='pointnet2_ops._ext':raise ImportError('ARTIFICIAL_NATIVE_BINARY_UNAVAILABLE')
if case=='binary_unavailable':sys.meta_path.insert(0,MissingBinary())
else:sys.modules['pointnet2_ops._ext']=stub
sys.path.insert(0,config['provider_root']);result=dict(case=case,status='PASS',actual_provider_python_bytes_unchanged=True,guard_active_during_import=True,native_extension_execution_stubbed=True,real_native_kernel_calls=0,real_CUDA_calls=0,real_training_steps=0)
try:
 if case in ('missing_modules','missing_version','hash_mismatch','binary_unavailable'):
  try:importlib.import_module('pointnet2_ops')
  except (ValueError,RuntimeError) as error:
   message=str(error)
   if case=='missing_modules':assert 'unbound project Python source' in message and 'pointnet2_modules.py' in message
   elif case=='missing_version':assert 'unbound project Python source' in message and '_version.py' in message
   elif case=='hash_mismatch':assert 'source-only SHA256 mismatch' in message
   else:
    assert 'R1B_POINTNET2_NATIVE_UNAVAILABLE' in message and 'JIT compilation and toy fallback are forbidden' in message
    text=traceback.format_exc()
    with (out/'failure.json').open('x',encoding='utf-8') as f:json.dump(dict(status='ARTIFICIAL_NATIVE_BINARY_REJECTED',traceback=text),f)
   result['expected_rejection']=message
  else:raise AssertionError('invalid provider binding/backend accepted')
 else:
  package=importlib.import_module('pointnet2_ops')
  assert package.__version__=='3.0.0' and not native_access
  modules={name:sys.modules['pointnet2_ops'+('.'+name if name else '')] for name in ('','pointnet2_modules','pointnet2_utils','_version')}
  assert hasattr(modules['pointnet2_modules'],'PointnetSAModule') and hasattr(modules['pointnet2_utils'],'FurthestPointSampling')
  assert modules['pointnet2_utils']._ext is stub
  for name,m in modules.items():
   assert m.__loader__.__class__.__name__=='VerifiedSourceLoader' and m.__spec__.origin==m.__file__
   assert m.__package__=='pointnet2_ops';r=config['all_four_sources'][Path(m.__file__).name]
   assert hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()==r['sha256']
  normal=list(events);assert not any('__pycache__' in e['path'] or e['path'].endswith(('.pyc','.pyo')) for e in normal)
  result.update(actual_provider_modules_loaded=4,normal_cache_accesses=0,package_version=package.__version__,source_metadata_preserved=True)
  if case=='denials':
   denied=[]
   for label,call in [('payload',lambda:Path(config['payload']).read_bytes()),('cache',lambda:Path(config['cache']).read_bytes()),('write',lambda:(out/'not_allowed.txt').write_text('NO')),('unknown_python',lambda:importlib.import_module('provider_rogue'))]:
    try:call()
    except ValueError:denied.append(label)
    else:raise AssertionError('forbidden read/write passed '+label)
   assert len(denied)==4;result['denials']=denied
  if case=='native_call_denied':
   try:getattr(stub,'furthest_point_sampling')
   except AssertionError as error:assert 'CPU_NATIVE_EXECUTION_FORBIDDEN' in str(error)
   else:raise AssertionError('native operation exposed')
   result['forbidden_native_attribute_access_rejected']=True
  result['native_attribute_accesses']=native_access
 result['source_only_summary']=policy.summary()
finally:policy.close();worker._SOURCE_ONLY_POLICY=None
assert not torch.cuda.is_initialized()
try:Path(config['payload']).read_bytes()
except ValueError:result['file_guard_still_active_after_policy_close']=True
else:raise AssertionError('file guard was disabled')
result['events']=events;result['CPU_torch_version']=torch.__version__
print(json.dumps(result))
