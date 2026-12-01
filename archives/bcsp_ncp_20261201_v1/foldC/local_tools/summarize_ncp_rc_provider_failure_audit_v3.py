"""Offline provider AST closure and formal failure synthesis from frozen observations."""
from pathlib import Path
import ast,hashlib,json
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/source_only_revision_v3'
O=B/'post_training_failure_provider_audit_v3'
def J(n):return json.loads((O/n).read_bytes())
def rec(p):return dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,x):
 with p.open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False,allow_nan=False)
failure=J('failure_outputs_receipt.json');controls=J('controls_and_process_receipt.json');inventory=J('provider_package_inventory_receipt.json')
q=json.loads((B/'pending_request_v3/NCP_R_C_FC780_execution_request_v3.json').read_bytes())
assert failure['status']=='PASS_FORMAL_V3_FAILED_START_OUTPUT_FREEZE' and controls['status']=='PASS_V3_CONTROLS_AND_FIVE_FILE_TREE_DEAD_PROCESS'
assert controls['pane_status'].startswith('1 1 ') and not controls['matching_training_processes']
assert all(r['matches_frozen_wheel'] for r in inventory['inventory'])
files={};python={};binary={};trees={};source_out=O/'provider_source_evidence_v1';source_out.mkdir(exist_ok=False)
for r in inventory['inventory']:
 rel=r['relative']
 if rel.endswith('.py'):
  bits=rel[:-3].split('/');package=bits[-1]=='__init__';bits=bits[:-1] if package else bits
  name='.'.join(['pointnet2_ops']+bits);files[name]=r;python[name]=r;trees[name]=ast.parse(r['source'])
  b=r['source'].encode('utf-8');assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
  target=source_out/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
 elif rel.endswith('.so'):
  name='pointnet2_ops.'+Path(rel).name.split('.')[0];files[name]=r;binary[name]=r
assert len(python)==4 and set(binary)=={'pointnet2_ops._ext'}
edges=[];external=[];unresolved=[];dynamic=[]
for name,t in trees.items():
 for n in ast.walk(t):
  if isinstance(n,ast.Import):
   for a in n.names:
    if a.name=='pointnet2_ops' or a.name.startswith('pointnet2_ops.'):
     (edges if a.name in files else unresolved).append(dict(source=name,target=a.name,line=n.lineno,statement=ast.unparse(n)))
    else:external.append(dict(source=name,target=a.name,line=n.lineno))
  elif isinstance(n,ast.ImportFrom):
   module=n.module or ''
   if n.level:
    base=name if Path(python[name]['relative']).name=='__init__.py' else name.rpartition('.')[0]
    parts=base.split('.')[:len(base.split('.'))-n.level+1];module='.'.join(parts+([module] if module else []))
   if module=='pointnet2_ops':
    for a in n.names:
     target=module+'.'+a.name
     (edges if target in files else unresolved).append(dict(source=name,target=target,line=n.lineno,statement=ast.unparse(n)))
   elif module.startswith('pointnet2_ops.'):
    (edges if module in files else unresolved).append(dict(source=name,target=module,line=n.lineno,statement=ast.unparse(n)))
   else:external.append(dict(source=name,target=module,line=n.lineno))
  elif isinstance(n,ast.Call):
   f=n.func
   if isinstance(f,ast.Name) and f.id in ('__import__','exec','eval') or isinstance(f,ast.Attribute) and f.attr in ('import_module','load_library','spec_from_file_location'):
    dynamic.append(dict(source=name,line=n.lineno,call=ast.unparse(n)))
visited=set();todo=['pointnet2_ops']
while todo:
 name=todo.pop()
 if name in visited:continue
 visited.add(name);todo.extend(e['target'] for e in edges if e['source']==name and e['target'] not in visited)
assert not unresolved and not dynamic and visited==set(files)
missing=[r for r in inventory['inventory'] if r['relative'] in inventory['unbound_Python_sources']]
assert sorted(r['relative'] for r in missing)==['_version.py','pointnet2_modules.py']
version=next(n.value.value for n in trees['pointnet2_ops._version'].body if isinstance(n,ast.Assign) and isinstance(n.value,ast.Constant) and any(isinstance(t,ast.Name) and t.id=='__version__' for t in n.targets))
graph=dict(status='PASS_COMPLETE_STATIC_PACKAGE_LOCAL_IMPORT_CLOSURE',entry='pointnet2_ops',package=inventory['package'],Python_modules=[dict(module=n,path=r['path'],bytes=r['bytes'],sha256=r['sha256'],matches_frozen_wheel=True) for n,r in python.items()],binary_modules=[dict(module=n,path=r['path'],bytes=r['bytes'],sha256=r['sha256'],matches_frozen_wheel=True) for n,r in binary.items()],edges=edges,reachable_modules=sorted(visited),external_imports=external,unresolved_package_local_imports=unresolved,dynamic_import_calls=dynamic,package_version_literal=version,missing_exact_source_bindings=[{k:r[k] for k in ('path','bytes','sha256','relative','wheel_member','matches_frozen_wheel')} for r in missing],inventory_files=len(inventory['inventory']),inventory_total_bytes=sum(r['bytes'] for r in inventory['inventory']),unused_cpp_or_header_files=[r['relative'] for r in inventory['inventory'] if r['source'] is None and not r['relative'].endswith('.so')],no_JIT_build_path_in_Python_sources=True,native_extension_import_failure_path='Existing frozen pointnet2_utils.py raises RuntimeError; JIT and toy fallback remain forbidden.',source_evidence=[rec(p) for p in source_out.rglob('*.py')],package_imported=False,forward=0,training_steps=0,limits='Complete static closure within bounded installed pointnet2_ops package. External torch/stdlib dependency graphs and binary ABI are not executed or expanded.')
save(O/'provider_complete_static_import_closure_v3.json',graph)
old_tests=(B/'verify_source_only_CPU_v1.py').read_text(encoding='utf-8')
assert "b'from .pointnet2_utils import VALUE\\n'" in old_tests
compiled=failure['source_policy']['compiled_sources'];known={r['path']:r for r in q['reused_assets']+list(q['bindings'].values())};assert len(compiled)==7 and all(p in known for p in compiled)
summary=dict(status='PASS_FORMAL_V3_FAILURE_FREEZE_AND_BOUNDED_PROVIDER_CLOSURE_AUDIT',request_sha256=failure['request_sha256'],exit_code=1,phase='setup',artifacts=failure['artifacts'],controls=controls['controls'],process_status=controls['pane_status'],matching_training_processes=[],recorded_counts={},training_updates=0,zero_update_basis='Verified failure occurs in native.prepare_models backend imports before model construction, checkpoint load andcore.run; no call events or initial/final checkpoints.',no_initial_or_final_checkpoint=True,model_or_RNG_restoration_verified=False,no_state_snapshot_success_claim=True,source_only_compiled_bound_files=7,source_only_bytecode_permission_added=False,installed_root_files=5,installed_v3_payload_unchanged=True,resource_samples=failure['resource_samples'],max_recorded_RSS=failure['max_recorded_RSS'],max_recorded_GPU_MiB=failure['max_recorded_GPU_MiB'],torch_peak_recorded=failure['torch_peak_recorded'],provider_Python_modules=4,provider_native_extensions=1,static_package_local_closure_complete=True,missing_bindings=graph['missing_exact_source_bindings'],missing_sources_match_already_frozen_wheel=True,provider_version=version,CPU_coverage_gap=dict(test=rec(B/'verify_source_only_CPU_v1.py'),artificial_provider_initializer_imported_only_utils=True,real_initializer_also_imports_modules_and_version=True,previous34_tests_pass_only_within_their_tested_scope=True),recommended_single_revision_scope=dict(request_binding='Append both missing exact provider Python bindings together; preserve existing provider indices,especially provider[2] native extension and provider[3] frozenwheel.',source_import_adapter='Reuse existing source-only adapter if no contrary regression evidence; no cache wildcard,exception weakening or environment/project source edits.',CPU='One CPU batch replaying the actual unchangedfour provider Python sources and complete import graph under the real file guard; only nativeextension execution may be explicitly stubbed to prevent GPU operations. Test missing eitherbinding,source hash mismatch,cache denial andexistingfinite guards. Do not claim binary/GPU admission from this CPU test.',then='NewP3 and new request/hash with fresh controls/output; preserve consumedv3 failure andall prior requests. No new installation or training authorization inferred.'),production_source_modified=False,request_modified=False,server_writes=0,new_model_imports=0,new_CUDA_calls=0,new_training_steps=0,automatic_retry=False,revision_implemented=False,evidence=[rec(O/n) for n in ('failure_outputs_receipt.json','controls_and_process_receipt.json','provider_package_inventory_receipt.json','provider_complete_static_import_closure_v3.json')])
save(O/'formal_failure_and_complete_provider_review_receipt_v3.json',summary)
print(json.dumps(dict(status=summary['status'],training_updates=0,provider_python_modules=4,provider_extensions=1,missing_bindings=[r['relative'] for r in missing],all_provider_files_match_frozen_wheel=True,provider_version=version,server_writes=0,revision_implemented=False)))
