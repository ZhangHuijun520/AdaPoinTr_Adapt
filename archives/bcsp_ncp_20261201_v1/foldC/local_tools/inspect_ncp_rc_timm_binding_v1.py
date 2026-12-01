"""Bounded read-only field investigation after independent installation audit."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
O=B/'timm_binding_readonly_investigation_v1'
audit=B/'post_installation_freeze_audit_v1/formal_post_installation_freeze_receipt_v1.json'
assert json.loads(audit.read_bytes())['status']=='PASS_FORMAL_R_C_POST_INSTALLATION_BYTE_FREEZE'
code='''import os,socket,json,hashlib,ast,email.parser,time
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def exact(r):
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents));b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'];return p,b
root=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_FC780_o1g2ql_20261130_v1');b=(root/'NCP_R_C_FC780_execution_request_v1.json').read_bytes();assert hashlib.sha256(b).hexdigest()=='b6f1220a7dd5b8d194a1180e98307c04d085c70c92330a762c9a22c3f6b1d2b2';q=json.loads(b)
p,b=exact(q['bindings']['native']);tree=ast.parse(b);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='prepare_models');fields=[];line=None
for n in ast.walk(fn):
 if isinstance(n,ast.GeneratorExp) and isinstance(n.elt,ast.Subscript) and isinstance(n.elt.value,ast.Name) and n.elt.value.id=='device_identity':fields=[x.value for x in n.generators[0].iter.elts];line=n.lineno
assert fields==['torch_version','numpy_version','timm_version','torch_cuda_version']
worker,wb=exact(q['bindings']['worker']);wt=ast.parse(wb);call=[n.lineno for n in ast.walk(wt) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='prepare_models']
missing=sorted(set(fields)-set(q['parent']['identity']));failure=None
try:tuple(q['parent']['identity'][k] for k in fields)
except KeyError as e:failure=repr(e)
metadata=next(r for r in q['parent']['dependencies'] if '/timm-' in r['path'] and r['path'].endswith('/METADATA'));mp,mb=exact(metadata);msg=email.parser.Parser().parsestr(mb.decode());assert msg['Name']=='timm'
versionfiles=[]
for name in ('version.py','_version.py'):
 vp=Path(q['parent']['site_packages'])/'timm'/name
 if vp.is_file():
  assert not any(x.is_symlink() for x in (vp,*vp.parents));v=vp.read_bytes();values=[n.value.value for n in ast.parse(v).body if isinstance(n,ast.Assign) and isinstance(n.value,ast.Constant) and any(isinstance(t,ast.Name) and t.id=='__version__' for t in n.targets)]
  versionfiles.append(dict(path=str(vp),bytes=len(v),sha256=hashlib.sha256(v).hexdigest(),literal_versions=values))
assert len(versionfiles)==1 and versionfiles[0]['literal_versions']==[msg['Version']]
for x in q['control_paths'][1:]+[q['output']]:assert not os.path.lexists(x)
print(json.dumps(dict(status='CONFIRMED_REQUEST_BINDING_OMISSION_NO_RUNTIME_EXECUTION',required_fields=fields,missing_parent_fields=missing,missing_top_level_fields=sorted(set(fields)-set(q['identity'])),native_source=q['bindings']['native'],native_version_check_line=line,worker_source=q['bindings']['worker'],worker_prepare_models_call_lines=call,pure_dictionary_lookup_failure=failure,timm_metadata=dict(metadata,name=msg['Name'],version=msg['Version']),version_source=versionfiles,torch_version_bound=q['identity']['torch_version'],numpy_version_bound=q['identity']['numpy_version'],CUDA_version_bound=q['identity']['torch_cuda_version'],remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0,epoch=time.time())))
'''
ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,len(cmd.encode())
O.mkdir(exist_ok=False);(O/'readonly_source.py').write_text(code,encoding='utf-8')
x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','30','--',cmd],capture_output=True,timeout=40)
for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
 with (O/(k+'.bin')).open('xb') as f:f.write(b)
if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
assert j['missing_parent_fields']==j['missing_top_level_fields']==['timm_version'] and j['timm_metadata']['version']=='1.0.27'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
oldp=R/'outputs/bcsp_sbc_20261128_v2/c1_training_preparation_v1/SBC_R_C_FC780_execution_request_vtsubp_v1.json'
old=json.loads(oldp.read_bytes());prep=R/'local_tools/prepare_ncp_rc_candidate_v1.py';test=B/'verify_final_training_CPU_v1.py'
assert old['parent']['identity']['timm_version']=='1.0.27'
source=prep.read_text(encoding='utf-8');testsource=test.read_text(encoding='utf-8')
assert "parent['identity']=rq['identity']" in source and "prepare_models=lambda" in testsource
j.update(installation_audit=rec(audit),root_cause=dict(kind='Narrower_FC_numerical_identity_replaced_full_model_bootstrap_identity',historical_parent_timm_version='1.0.27',historical_request=rec(oldp),local_request_preparation=rec(prep),replacement_line=next(i for i,s in enumerate(source.splitlines(),1) if "parent['identity']=rq['identity']" in s)),test_coverage_gap=dict(CPU_test=rec(test),bootstrap_was_stubbed_in_artificial_entry_test=True,version_field_reads_not_exercised=True),old_request_executable=False,request_modified=False,installed_sources_modified=False,scientific_parameters_modified=False,recommendation='Only after separate authorization: explicitly bind timm_version1.0.27 in top-level and parent identities; test the actual native version-field reader and missing/wrong-version failures; create new request/hash and non-overwrite supplemental mapping. Preserve installed22-file freeze and old request; no environment/model/lambda/count changes, no GPU preflight repetition.')
with (O/'field_binding_investigation_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps({k:j[k] for k in ('status','missing_parent_fields','pure_dictionary_lookup_failure','native_version_check_line','worker_prepare_models_call_lines','old_request_executable','remote_writes','training_steps')}))
