"""One CPU batch: retained34 contracts plus actual-four-source provider regressions."""
import os
os.environ.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2')
import ast,copy,hashlib,importlib.machinery,importlib.util,json,marshal,struct,subprocess,sys,tempfile,time,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;V3=BASE/'source_only_revision_v3';AUDIT=V3/'post_training_failure_provider_audit_v3'
RESULTS=[]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
inventory=json.loads((AUDIT/'provider_package_inventory_receipt.json').read_bytes());sources={r['relative']:r for r in inventory['inventory'] if r['relative'].endswith('.py')};assert len(sources)==4
def run_case(case):
 td=tempfile.TemporaryDirectory(prefix='ncp_actual_provider_');temp=Path(td.name).resolve();assert temp.parent==Path(tempfile.gettempdir()).resolve() and temp.name.startswith('ncp_actual_provider_')
 try:
  project=temp/'project';app=project/'app';provider=project/'provider';package=provider/'pointnet2_ops';out=project/'output'
  for p in (app,package,out):p.mkdir(parents=True,exist_ok=True)
  bindings={}
  for key,name in [('worker','ncp_R_C_training_entry_v3.py'),('source_loader','ncp_source_only_project_imports_v1.py')]:
   p=app/name;p.write_bytes((V3/name).read_bytes());bindings[key]=rec(p)
  actual={}
  for rel,r in sources.items():
   raw=(AUDIT/'provider_source_evidence_v1'/rel).read_bytes();assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']
   p=package/rel;p.write_bytes(raw);actual[rel]=rec(p)
  binary=package/('_ext'+importlib.machinery.EXTENSION_SUFFIXES[0]);binary.write_bytes(b'CPU_NATIVE_EXECUTION_MUST_BE_STUBBED')
  wheel=provider/'frozen_wheel_metadata_fixture.whl';wheel.write_bytes(b'ARTIFICIAL_NO_INSTALLATION')
  rows=[actual['__init__.py'],actual['pointnet2_utils.py'],rec(binary),rec(wheel),actual['_version.py'],actual['pointnet2_modules.py']]
  if case=='missing_modules':rows=[r for r in rows if not r['path'].endswith('pointnet2_modules.py')]
  if case=='missing_version':rows=[r for r in rows if not r['path'].endswith('_version.py')]
  if case=='hash_mismatch':
   p=package/'pointnet2_modules.py';raw=p.read_bytes();p.write_bytes(raw[:-1]+(b' ' if raw[-1:]==b'\n' else b'\n'))
  cache=Path(importlib.util.cache_from_source(str(package/'__init__.py')))
  if case=='poisoned_cache':
   for rel in sources:
    p=package/rel;cp=Path(importlib.util.cache_from_source(str(p)));cp.parent.mkdir(exist_ok=True)
    cp.write_bytes(importlib.util.MAGIC_NUMBER+struct.pack('<III',0,int(p.stat().st_mtime)&0xffffffff,p.stat().st_size)+marshal.dumps(compile('__version__="EVIL"\nraise RuntimeError("POISONED_CACHE_EXECUTED")\n',str(p),'exec')))
  payload=project/'unbound_data.npz';payload.write_bytes(b'ARTIFICIAL_PAYLOAD');(provider/'provider_rogue.py').write_bytes(b'VALUE=999\n')
  q=dict(parent=dict(project=str(project),provider=rows),bindings=bindings,control_paths=[str(app/'request.json'),str(app/'authorization.json'),str(app/'runtime.json')])
  import torch
  site_packages=str(Path(torch.__file__).parent.parent)
  conf=dict(case=case,request=q,output=str(out),CPU_site_packages=site_packages,provider_root=str(provider),all_four_sources=actual,payload=str(payload),cache=str(cache));cp=temp/'fixture.json';cp.write_text(json.dumps(conf),encoding='utf-8')
  x=subprocess.run([sys.executable,'-I','-S','-B',str(HERE/'provider_real_sources_CPU_child_v1.py'),str(cp)],capture_output=True,text=True,timeout=45)
  if x.returncode:raise AssertionError('actual-provider CPU case '+case+' failed:\n'+x.stdout+'\n'+x.stderr)
  j=json.loads(next(l for l in x.stdout.splitlines() if l.startswith('{')));assert j['status']=='PASS' and j['real_CUDA_calls']==j['real_native_kernel_calls']==j['real_training_steps']==0
  RESULTS.append(j)
  if case!='poisoned_cache':assert not cache.parent.exists()
  if case=='binary_unavailable':assert (out/'failure.json').is_file()
  assert not (out/'not_allowed.txt').exists() and not (out/'ckpt-last.pth').exists()
  return j
 finally:
  assert temp.parent==Path(tempfile.gettempdir()).resolve() and temp.name.startswith('ncp_actual_provider_');td.cleanup()
class ActualProviderContracts(unittest.TestCase):
 def test_01_actual_four_sources_complete_under_guard(self):self.assertEqual(run_case('complete')['actual_provider_modules_loaded'],4)
 def test_02_omitted_modules_exact_failure_reproduced(self):self.assertIn('pointnet2_modules.py',run_case('missing_modules')['expected_rejection'])
 def test_03_omitted_version_followon_failure_rejected(self):self.assertIn('_version.py',run_case('missing_version')['expected_rejection'])
 def test_04_source_hash_mismatch_rejected(self):self.assertIn('SHA256 mismatch',run_case('hash_mismatch')['expected_rejection'])
 def test_05_all_four_poisoned_caches_ignored(self):self.assertEqual(run_case('poisoned_cache')['normal_cache_accesses'],0)
 def test_06_payload_cache_write_unknown_source_remain_denied(self):self.assertEqual(len(run_case('denials')['denials']),4)
 def test_07_binary_unavailable_retains_frozen_no_fallback_error(self):self.assertIn('R1B_POINTNET2_NATIVE_UNAVAILABLE',run_case('binary_unavailable')['expected_rejection'])
 def test_08_native_kernel_attribute_never_exposed(self):self.assertTrue(run_case('native_call_denied')['forbidden_native_attribute_access_rejected'])
 def test_09_existing_loader_worker_and_actual_sources_exact(self):
  old=json.loads((V3/'pending_request_v3/NCP_R_C_FC780_execution_request_v3.json').read_bytes())
  for k in ('worker','source_loader'):
   p=V3/Path(old['bindings'][k]['path']).name;self.assertEqual(rec(p)['sha256'],old['bindings'][k]['sha256'])
  for rel,r in sources.items():self.assertEqual(rec(AUDIT/'provider_source_evidence_v1'/rel)['sha256'],r['sha256']);self.assertTrue(r['matches_frozen_wheel'])
 def test_10_provider_order_and_two_additions_preserve_binary_and_wheel(self):
  old=json.loads((V3/'pending_request_v3/NCP_R_C_FC780_execution_request_v3.json').read_bytes());new=copy.deepcopy(old)
  missing=[{k:r[k] for k in ('path','bytes','sha256')} for r in inventory['inventory'] if r['relative'] in inventory['unbound_Python_sources']]
  self.assertEqual(len(missing),2);new['parent']['provider']+=missing
  self.assertEqual(new['parent']['provider'][:4],old['parent']['provider']);self.assertEqual(len(new['parent']['provider']),6);self.assertEqual(new['parent']['provider'][2],old['parent']['provider'][2]);self.assertEqual(new['parent']['provider'][3],old['parent']['provider'][3])
if __name__=='__main__':
 begun=time.monotonic();prior=load('ncp_provider_prior_source_suite',V3/'verify_source_only_CPU_v1.py');old=load('ncp_provider_prior_entry_suite',BASE/'verify_final_training_CPU_v1.py');ver=load('ncp_provider_prior_version_suite',BASE/'timm_binding_revision_v2/verify_native_version_reader_CPU_v1.py')
 suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(old.old.Contracts),unittest.defaultTestLoader.loadTestsFromTestCase(old.FinalContracts),unittest.defaultTestLoader.loadTestsFromTestCase(ver.Regression),unittest.defaultTestLoader.loadTestsFromTestCase(prior.SourceOnlyContracts),unittest.defaultTestLoader.loadTestsFromTestCase(ActualProviderContracts)])
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),seconds=time.monotonic()-begun,retained_contracts=34,actual_provider_contracts=10,actual_provider_guard_subprocesses=len(RESULTS),actual_provider_python_files=4,actual_source_bytes_match_frozen_wheel=True,provider_subprocess_results=RESULTS,prior_source_guard_subprocesses=len(prior.RESULTS),real_native_extension_execution_stubbed=True,real_CUDA_calls=0,real_training_steps=0,real_weights_loaded=0,real_case_arrays_loaded=0,server_operations=0,production_loader_and_worker_changed=False,source_evidence=[rec(AUDIT/'provider_source_evidence_v1'/r) for r in sources],limits='Actual four unchanged provider Python sources imported under real file guard with realCPUtorch; only the Linux native extension module is explicitly stubbed. No native extension ABI/kernel,full-Mamba construction orGPU/training qualification is claimed.')
 with (HERE/(sys.argv[1] if len(sys.argv)>1 else 'CPU_actual_provider_receipt_v1.json')).open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
 raise SystemExit(0 if result.wasSuccessful() else 1)
