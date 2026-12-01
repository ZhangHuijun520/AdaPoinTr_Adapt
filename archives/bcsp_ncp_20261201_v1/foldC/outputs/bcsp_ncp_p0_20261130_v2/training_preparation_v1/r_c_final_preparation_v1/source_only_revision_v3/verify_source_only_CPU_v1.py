"""One versioned CPU batch: prior15+version8+real-file-guard integration contracts."""
import os
os.environ.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2')
import ast,copy,hashlib,importlib.machinery,importlib.util,json,marshal,struct,subprocess,sys,tempfile,time,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[3]
def load(n,p):
 spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
RESULTS=[]
def run_case(case):
 td=tempfile.TemporaryDirectory(prefix='ncp_src_guard_');temp=Path(td.name).resolve();assert temp.parent==Path(tempfile.gettempdir()).resolve() and temp.name.startswith('ncp_src_guard_')
 try:
  project=temp/'project';app=project/'app';model=project/'isolated_model';provider=project/'provider';out=project/'output'
  for p in (app,model/'models',model/'tools',provider/'pointnet2_ops',out):p.mkdir(parents=True,exist_ok=True)
  rows={}
  def file(name,p,raw):
   p.write_bytes(raw);rows[name]=rec(p);return p
  file('worker',app/'worker.py',(HERE/'ncp_R_C_training_entry_v3.py').read_bytes())
  file('legacy_worker',app/'legacy_worker.py',(BASE/'ncp_R_C_training_entry_v1.py').read_bytes())
  file('source_loader',app/'source_imports.py',(HERE/'ncp_source_only_project_imports_v1.py').read_bytes())
  file('preflight',app/'preflight.py',(ROOT/'outputs/cranial_bcsp_geov1_20261024/gpu_preflight_plotting_lazy_v3/bcsp_artificial_gpu_preflight_v3.py').read_bytes())
  manual=file('manual',app/'manual.py',b'VALUE=7\ndef fail():\n raise RuntimeError("ARTIFICIAL_BOUND_SOURCE_FAILURE")\n')
  file('gate',app/'actual_gate.py',(BASE/'payload_v1/ncp_training_entry_contract_v1.py').read_bytes())
  file('model_main',model/'models/main.py',b'from .leaf import VALUE\nVALUE += 1\n')
  file('model_leaf',model/'models/leaf.py',b'VALUE=11\n')
  file('provider_init',provider/'pointnet2_ops/__init__.py',b'from .pointnet2_utils import VALUE\n')
  file('provider_utils',provider/'pointnet2_ops/pointnet2_utils.py',b'VALUE=13\n')
  file('denied_training_name',model/'tools/runner.py',b'VALUE=99\n')
  file('binary_fixture',provider/'pointnet2_ops'/('_ext'+importlib.machinery.EXTENSION_SUFFIXES[0]),b'ARTIFICIAL_NOT_AN_EXECUTABLE_BINARY')
  rogue=project/'rogue.py';rogue.write_bytes(b'VALUE=999\n');(model/'models/unbound.py').write_bytes(b'VALUE=777\n');payload=project/'not_a_training_input.npz';payload.write_bytes(b'ARTIFICIAL_UNBOUND_PAYLOAD')
  cache=Path(importlib.util.cache_from_source(str(manual)))
  if case in ('poisoned_cache','package_metadata'):
   for name in ('manual','model_main','model_leaf','provider_init','provider_utils'):
    src=Path(rows[name]['path']);pyc=Path(importlib.util.cache_from_source(str(src)));pyc.parent.mkdir(exist_ok=True)
    code=compile('VALUE=999999\n',str(src),'exec');header=importlib.util.MAGIC_NUMBER+struct.pack('<III',0,int(src.stat().st_mtime)&0xffffffff,src.stat().st_size)
    pyc.write_bytes(header+marshal.dumps(code))
  q=dict(parent=dict(project=str(project)),control_paths=[str(app/'request.json'),str(app/'authorization.json'),str(app/'runtime.json')],bindings=rows)
  if case=='hash_mismatch':manual.write_bytes(manual.read_bytes().replace(b'VALUE=7',b'VALUE=8'))
  if case=='conflict':q['conflicting_record']=dict(rows['manual'],sha256='0'*64)
  conf=dict(case=case,request=q,output=str(out),model_root=str(model),provider_root=str(provider),rogue=str(rogue),payload=str(payload),cache=str(cache))
  cp=temp/'fixture.json';cp.write_text(json.dumps(conf),encoding='utf-8')
  x=subprocess.run([sys.executable,'-I','-S','-B',str(HERE/'source_only_guard_CPU_child_v1.py'),str(cp)],capture_output=True,text=True,timeout=25)
  if x.returncode:raise AssertionError('Artificial subprocess '+case+' failed:\n'+x.stdout+'\n'+x.stderr)
  j=json.loads(next(l for l in x.stdout.splitlines() if l.startswith('{')));assert j['status']=='PASS' and j['CUDA_calls']==j['real_training_steps']==0
  RESULTS.append(j)
  if case=='traceback':assert (out/'failure.json').is_file()
  if case not in ('poisoned_cache','package_metadata'):assert not cache.parent.exists()
  assert not (out/'not_allowed.txt').exists() and not (out/'ckpt-last.pth').exists()
  return j
 finally:
  # Only remove the explicitly created task temporary tree.
  assert temp.parent==Path(tempfile.gettempdir()).resolve() and temp.name.startswith('ncp_src_guard_');td.cleanup()
class SourceOnlyContracts(unittest.TestCase):
 def test_01_reproduce_original_cache_probe_under_actual_guard(self):self.assertTrue(run_case('legacy_probe')['original_failure_reproduced'])
 def test_02_missing_cache_complete_bound_chain(self):self.assertEqual(run_case('missing_cache')['normal_import_cache_reads'],0)
 def test_03_existing_poisoned_cache_never_opened_or_executed(self):self.assertEqual(run_case('poisoned_cache')['normal_import_cache_reads'],0)
 def test_04_package_relative_imports_metadata_and_environment_binary(self):self.assertTrue(run_case('package_metadata')['metadata_preserved'])
 def test_05_source_hash_mutation_rejected_before_execution(self):self.assertEqual(run_case('hash_mismatch')['status'],'PASS')
 def test_06_unbound_source_cache_payload_write_stay_denied(self):self.assertEqual(len(run_case('denials')['denials']),5)
 def test_07_original_finite_model_constraints_not_bypassed(self):self.assertTrue(run_case('finite_denials')['finite_project_guard_preserved'])
 def test_08_traceback_and_owned_failure_saved_with_guard_active(self):self.assertTrue(run_case('traceback')['failure_recorded_under_guard'])
 def test_09_module_name_identity_rejected(self):self.assertEqual(run_case('wrong_name')['status'],'PASS')
 def test_10_conflicting_frozen_source_bindings_rejected(self):self.assertEqual(run_case('conflict')['status'],'PASS')
 def test_11_scientific_functions_guard_and_training_loop_unchanged(self):
  old=ast.parse((BASE/'ncp_R_C_training_entry_v1.py').read_bytes());new=ast.parse((HERE/'ncp_R_C_training_entry_v3.py').read_bytes())
  for name in ('run','authorize','validate','group_feasible','project_file_guard'):
   a=next(n for n in old.body if isinstance(n,ast.FunctionDef) and n.name==name);b=next(n for n in new.body if isinstance(n,ast.FunctionDef) and n.name==name);self.assertEqual(ast.dump(a),ast.dump(b))
  main=next(n for n in new.body if isinstance(n,ast.FunctionDef) and n.name=='main');text=ast.unparse(main)
  self.assertLess(text.index('sys.addaudithook'),text.index('imports.install(q)'));self.assertLess(text.index('imports.install(q)'),text.index('result = run('));self.assertIn('_SOURCE_ONLY_POLICY.close()',text)
  self.assertNotIn('loader.exec_module(m)',ast.unparse(next(n for n in new.body if isinstance(n,ast.FunctionDef) and n.name=='load')))
if __name__=='__main__':
 began=time.monotonic();old=load('ncp_source_revision_prior_contracts',BASE/'verify_final_training_CPU_v1.py');versions=load('ncp_source_revision_version_contracts',BASE/'timm_binding_revision_v2/verify_native_version_reader_CPU_v1.py')
 suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(old.old.Contracts),unittest.defaultTestLoader.loadTestsFromTestCase(old.FinalContracts),unittest.defaultTestLoader.loadTestsFromTestCase(versions.Regression),unittest.defaultTestLoader.loadTestsFromTestCase(SourceOnlyContracts)])
 r=unittest.TextTestRunner(verbosity=2).run(suite)
 receipt=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),seconds=time.monotonic()-began,existing_FC_data_contracts=15,native_version_reader_contracts=8,new_source_guard_contracts=11,artificial_only=True,real_training_steps=0,real_weights_loaded=0,real_case_arrays_loaded=0,CUDA_calls=0,real_file_guard_subprocesses=len(RESULTS),subprocess_results=RESULTS,source_hashes=[rec(HERE/n) for n in ('ncp_source_only_project_imports_v1.py','ncp_R_C_training_entry_v3.py','source_only_guard_CPU_child_v1.py')],limits='Real file-guard/importlib composition exercised on artificial project/model/provider modules and unchanged native gate/helper definitions; no full-Mamba/PointNet2 binary import or actual GPU execution.')
 with (HERE/(sys.argv[1] if len(sys.argv)>1 else 'CPU_source_only_receipt_v1.json')).open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
 raise SystemExit(0 if r.wasSuccessful() else 1)
