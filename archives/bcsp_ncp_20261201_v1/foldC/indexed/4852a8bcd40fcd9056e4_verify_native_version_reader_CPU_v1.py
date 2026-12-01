"""Execute unchanged prepare_models AST through its real version reader on CPU stubs.

No torch/timm import, actual CUDA call, model construction, weight or case loading.
The stub CUDA availability gate raises immediately after the real software check.
"""
import ast,copy,hashlib,json,sys,time,unittest
from pathlib import Path,PurePosixPath
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent;BASE=HERE.parent
OLD_HASH='b6f1220a7dd5b8d194a1180e98307c04d085c70c92330a762c9a22c3f6b1d2b2'
SOURCE_HASH='0d1f30ac43fb6b5002429100bafd54e117156f9a40989e153aaf3da4c7c9a3d5'
VERSION='1.0.27'
class CPUStopBeforeCUDA(RuntimeError):pass
def corrected(q):
 q=copy.deepcopy(q)
 q['identity']['timm_version']=VERSION;q['parent']['identity']['timm_version']=VERSION
 return q
def check_binding(q):
 required=('torch_version','numpy_version','timm_version','torch_cuda_version')
 for scope in (q['identity'],q['parent']['identity']):
  if any(k not in scope or type(scope[k]) is not str for k in required):raise ValueError('complete string version identity required')
 if q['identity']!=q['parent']['identity'] or q['identity']['timm_version']!=VERSION:raise ValueError('top-level and parent identity consistency')
 return True
def actual_reader(parent,runtime=None):
 """Run the unchanged full function body, with infrastructure/imports stubbed only."""
 raw=(BASE/'payload_v1/oasg_sf_native_v2.py').read_bytes()
 assert hashlib.sha256(raw).hexdigest()==SOURCE_HASH
 tree=ast.parse(raw);nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('need','prepare_models')]
 assert len(nodes)==2
 observed=dict(imports=[],exact_bindings=[],gate_reached=False,namespace_calls=0)
 actual=dict(torch_version='2.4.1+cu118',numpy_version='2.2.6',timm_version=VERSION,torch_cuda_version='11.8')
 actual.update(runtime or {})
 def gate():observed['gate_reached']=True;raise CPUStopBeforeCUDA('CPU_STOP_BEFORE_ACTUAL_CUDA')
 modules=dict(importlib=SimpleNamespace(),numpy=SimpleNamespace(__version__=actual['numpy_version']),torch=SimpleNamespace(__version__=actual['torch_version'],version=SimpleNamespace(cuda=actual['torch_cuda_version']),cuda=SimpleNamespace(is_available=gate)),timm=SimpleNamespace(__version__=actual['timm_version']),yaml=SimpleNamespace(),easydict=SimpleNamespace(EasyDict=object))
 def importing(name,*args,**kwargs):
  observed['imports'].append(name)
  if name not in modules:raise AssertionError('unexpected import '+name)
  return modules[name]
 sf=json.loads((BASE/'group_readonly_v1/scope_sources19.json').read_bytes())['sources'];root=PurePosixPath(parent['model_root'])
 sources={str(PurePosixPath(r['path']).relative_to(root)):r for r in sf if not r['path'].endswith('/base_model.yaml')}
 assert len(sources)==18
 cfg=next(r for r in sf if r['path'].endswith('/base_model.yaml'))
 scope=dict(bindings=dict(base_config={k:cfg[k] for k in ('bytes','sha256')}))
 class Blob:
  def read_bytes(self):return json.dumps(scope).encode()
 class Support:
  def exact(self,r):
   assert all(k in r for k in ('path','bytes','sha256'));observed['exact_bindings'].append(r['path']);return Blob()
  def clean(self,p):return PurePosixPath(p)
  def source(self,name,binding):
   assert name=='oasg_p3_preflight' and binding==parent['implementation']['preflight_helper'];return helper
 def namespaces(r):observed['namespace_calls']+=1
 helper=SimpleNamespace(source_map=lambda scope:sources,namespace_packages=namespaces,FiniteProjectImports=lambda root,sources:object())
 fake_sys=SimpleNamespace(path=[],meta_path=[])
 builtins=dict(vars(__import__('builtins')));builtins['__import__']=importing
 env=dict(__builtins__=builtins,sys=fake_sys,json=json,Path=PurePosixPath)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),str(BASE/'payload_v1/oasg_sf_native_v2.py'),'exec'),env)
 try:env['prepare_models'](parent,Support())
 except CPUStopBeforeCUDA:pass
 except BaseException as error:error.observed=observed;raise
 assert observed['gate_reached'] and observed['namespace_calls']==1
 assert observed['imports']==['importlib','numpy','torch','timm','yaml','easydict']
 return observed
class Regression(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.old=json.loads((BASE/'pending_request_v1/NCP_R_C_FC780_execution_request_v1.json').read_bytes());cls.new=corrected(cls.old)
 def test_01_original_request_reproduces_real_reader_keyerror(self):
  with self.assertRaisesRegex(KeyError,'timm_version') as e:actual_reader(self.old['parent'])
  self.assertFalse(e.exception.observed['gate_reached'])
 def test_02_corrected_binding_runs_unchanged_reader_to_CPU_stop(self):
  self.assertTrue(check_binding(self.new));o=actual_reader(self.new['parent']);self.assertTrue(o['gate_reached']);self.assertGreater(len(o['exact_bindings']),30)
 def test_03_each_missing_version_rejected_before_CUDA_gate(self):
  for k in ('torch_version','numpy_version','timm_version','torch_cuda_version'):
   p=copy.deepcopy(self.new['parent']);del p['identity'][k]
   with self.assertRaises(KeyError) as e:actual_reader(p)
   self.assertFalse(e.exception.observed['gate_reached'])
 def test_04_each_wrong_bound_version_rejected(self):
  for k in ('torch_version','numpy_version','timm_version','torch_cuda_version'):
   p=copy.deepcopy(self.new['parent']);p['identity'][k]='WRONG'
   with self.assertRaisesRegex(ValueError,'native software versions') as e:actual_reader(p)
   self.assertFalse(e.exception.observed['gate_reached'])
 def test_05_each_runtime_version_mismatch_rejected(self):
  for k in ('torch_version','numpy_version','timm_version','torch_cuda_version'):
   with self.assertRaisesRegex(ValueError,'native software versions') as e:actual_reader(self.new['parent'],{k:'DIFFERENT'})
   self.assertFalse(e.exception.observed['gate_reached'])
 def test_06_partial_or_inconsistent_request_binding_rejected(self):
  a=copy.deepcopy(self.new);del a['identity']['timm_version']
  b=copy.deepcopy(self.new);b['identity']['timm_version']='1.0.26'
  c=copy.deepcopy(self.new);c['parent']['identity']['timm_version']=1.027
  for q in (a,b,c):
   with self.assertRaises(ValueError):check_binding(q)
 def test_07_version_only_change_preserves_scientific_and_source_bytes(self):
  x=copy.deepcopy(self.new);del x['identity']['timm_version'];del x['parent']['identity']['timm_version'];self.assertEqual(x,self.old)
  self.assertEqual(hashlib.sha256((BASE/'payload_v1/oasg_sf_native_v2.py').read_bytes()).hexdigest(),SOURCE_HASH)
  for r in self.old['bindings'].values():
   p=BASE/'payload_v1'/PurePosixPath(r['path']).name
   self.assertEqual(p.stat().st_size,r['bytes']);self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),r['sha256'])
 def test_08_metadata_and_version_source_evidence_agree(self):
  j=json.loads((BASE/'timm_binding_readonly_investigation_v1/field_binding_investigation_receipt_v1.json').read_bytes())
  self.assertEqual(j['timm_metadata']['version'],VERSION);self.assertEqual(j['version_source'][0]['literal_versions'],[VERSION]);self.assertEqual(j['native_source']['sha256'],SOURCE_HASH)
if __name__=='__main__':
 started=time.monotonic();r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Regression))
 result=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),seconds=time.monotonic()-started,source_sha256=SOURCE_HASH,actual_prepare_models_function_AST_unchanged=True,version_reader_stubbed=False,environment_imports_stubbed=True,dependency_IO_stubbed=True,stops_before_real_CUDA=True,real_model_imports=0,real_CUDA_calls=0,real_training_steps=0,real_weight_loads=0,real_case_array_loads=0,server_operations=0,scope='Unchanged native prepare_models body and need assertion execute actual dictionary lookups/version comparison; only environment/I-O mocked; no qualification of real module import or model/GPU execution.')
 with (HERE/(sys.argv[1] if len(sys.argv)>1 else 'CPU_native_version_reader_receipt_v1.json')).open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
 raise SystemExit(0 if r.wasSuccessful() else 1)
