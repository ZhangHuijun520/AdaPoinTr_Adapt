"""One artificial subprocess with the real frozen project guard continuously active."""
import ast,hashlib,importlib,importlib.abc,importlib.util,json,os,sys,traceback,types
from pathlib import Path
config=json.loads(Path(sys.argv[1]).read_bytes());q=config['request'];case=config['case'];root=Path(q['parent']['project']);out=Path(config['output'])
def bootstrap(name,r):
 raw=Path(r['path']).read_bytes();assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']
 spec=importlib.util.spec_from_file_location(name,r['path']);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;exec(compile(raw,r['path'],'exec',dont_inherit=True),m.__dict__);return m
worker=bootstrap('ncp_source_guard_worker_fixture',q['bindings']['worker'])
legacy=bootstrap('ncp_source_guard_legacy_fixture',q['bindings']['legacy_worker'])
helper_binding=q['bindings']['preflight'];raw=Path(helper_binding['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==helper_binding['sha256']
tree=ast.parse(raw);selected=[]
for n in tree.body:
 if isinstance(n,ast.FunctionDef) and n.name in ('require','sha','exact','namespace_packages'):selected.append(n)
 elif isinstance(n,ast.ClassDef) and n.name=='FiniteProjectImports':selected.append(n)
 elif isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id in ('PREFIXES','NEVER_IMPORT') for x in n.targets):selected.append(n)
env=dict(importlib=importlib,sys=sys,types=types,Path=Path,hashlib=hashlib)
exec(compile(ast.Module(body=selected,type_ignores=[]),helper_binding['path'],'exec'),env)
events=[]
def observe(event,args):
 if event!='open' or isinstance(args[0],int):return
 p=os.path.normcase(os.path.abspath(os.fsdecode(args[0])));r=os.path.normcase(str(root))
 if p==r or p.startswith(r+os.sep):events.append(dict(path=p,mode=args[1],flags=args[2]))
sys.addaudithook(observe)
sys.addaudithook(worker.project_file_guard(q,out))
assert sys.dont_write_bytecode and sys.flags.isolated and sys.flags.no_site
original_get_code=importlib.machinery.SourceFileLoader.get_code
result=dict(case=case,status='PASS',real_guard_active=True,CUDA_calls=0,real_training_steps=0)
if case=='legacy_probe':
 try:legacy.load('ncp_legacy_probe',Path(q['bindings']['manual']['path']))
 except ValueError as e:assert 'unbound project read' in str(e) and '.pyc' in str(e);result['original_failure_reproduced']=True
 else:raise AssertionError('original loader should fail under actual guard')
 assert not Path(importlib.util.cache_from_source(q['bindings']['manual']['path'])).exists()
 print(json.dumps(dict(result,events=events)));raise SystemExit(0)
imports=worker.load('ncp_source_policy_fixture',Path(q['bindings']['source_loader']['path']),q['bindings']['source_loader'])
if case=='conflict':
 try:imports.install(q)
 except ValueError as e:assert 'conflicting source binding' in str(e)
 else:raise AssertionError('conflicting source registry accepted')
 print(json.dumps(dict(result,events=events)));raise SystemExit(0)
policy=imports.install(q);worker._SOURCE_ONLY_POLICY=policy
try:
 if case=='hash_mismatch':
  try:worker.load('ncp_changed_source',Path(q['bindings']['manual']['path']))
  except ValueError as e:assert 'SHA256 mismatch' in str(e)
  else:raise AssertionError('modified frozen source executed')
  assert not policy.compiled_paths
 else:
  manual=worker.load('ncp_manual_source',Path(q['bindings']['manual']['path']));assert manual.VALUE==7
  gate=worker.load('ncp_actual_gate_fixture',Path(q['bindings']['gate']['path']));assert callable(gate.validate)
  sys.path[:0]=[config['provider_root'],str(root)]
  env['namespace_packages'](Path(config['model_root']))
  records={name:q['bindings'][binding] for name,binding in [('models/main.py','model_main'),('models/leaf.py','model_leaf')]}
  sys.meta_path.insert(0,env['FiniteProjectImports'](Path(config['model_root']),records))
  model=importlib.import_module('models.main');provider=importlib.import_module('pointnet2_ops')
  assert model.VALUE==12 and provider.VALUE==13
  assert model.__name__=='models.main' and model.__package__=='models'
  assert model.__file__==q['bindings']['model_main']['path'] and model.__spec__.origin==model.__file__
  assert model.__loader__.__class__.__name__=='VerifiedSourceLoader'
  assert provider.__package__=='pointnet2_ops' and list(provider.__path__)==[str(Path(config['provider_root'])/'pointnet2_ops')]
  assert model.__loader__.get_source(model.__name__).strip()=='from .leaf import VALUE\nVALUE += 1'
  assert importlib.machinery.SourceFileLoader.get_code is original_get_code
  import _csv
  assert _csv.__loader__.__class__.__name__!='VerifiedSourceLoader'
  assert policy.finder.find_spec('pointnet2_ops._ext',[str(Path(config['provider_root'])/'pointnet2_ops')]) is None
  normal=list(events);assert not any('__pycache__' in e['path'] or e['path'].endswith(('.pyc','.pyo')) for e in normal)
  result.update(normal_import_cache_reads=0,metadata_preserved=True,model_and_provider_imports_pass=True,unchanged_native_gate_import_pass=True,binary_loader_unchanged=True)
  if case=='denials':
   denied=[]
   attempts=[('unbound_import',lambda:importlib.import_module('rogue')),('unbound_explicit',lambda:worker.load('ncp_rogue_explicit',Path(config['rogue']))),('payload',lambda:Path(config['payload']).read_bytes()),('cache',lambda:Path(config['cache']).read_bytes()),('write',lambda:(out/'not_allowed.txt').write_text('NO'))]
   for label,call in attempts:
    try:call()
    except ValueError:denied.append(label)
    else:raise AssertionError('forbidden operation passed '+label)
   assert len(denied)==5;result['denials']=denied
  if case=='finite_denials':
   try:importlib.import_module('tools.runner')
   except RuntimeError as e:assert 'training import denied' in str(e)
   else:raise AssertionError('legacy finite forbidden name bypassed')
   try:importlib.import_module('models.unbound')
   except RuntimeError as e:assert 'unbound project import' in str(e)
   else:raise AssertionError('legacy finite roster bypassed')
   result['finite_project_guard_preserved']=True
  if case=='traceback':
   try:manual.fail()
   except RuntimeError:
    text=traceback.format_exc();assert 'ARTIFICIAL_BOUND_SOURCE_FAILURE' in text and q['bindings']['manual']['path'] in text
    with (out/'failure.json').open('x',encoding='utf-8') as f:json.dump(dict(status='ARTIFICIAL_FAILURE_FROZEN',traceback=text),f)
   else:raise AssertionError('artificial exception expected')
   assert not (out/'ckpt-last.pth').exists();result['failure_recorded_under_guard']=True
  if case=='wrong_name':
   try:model.__loader__.get_code('wrong.module')
   except ValueError as e:assert 'module name changed' in str(e)
   else:raise AssertionError('wrong module name accepted')
  result['summary']=policy.summary()
finally:
 policy.close();worker._SOURCE_ONLY_POLICY=None
assert importlib.machinery.SourceFileLoader.get_code is original_get_code
assert 'torch' not in sys.modules and 'mamba_ssm' not in sys.modules
try:Path(config['payload']).read_bytes()
except ValueError:result['guard_still_active_after_import_policy_close']=True
else:raise AssertionError('guard was disabled')
result['events']=events
print(json.dumps(result))
