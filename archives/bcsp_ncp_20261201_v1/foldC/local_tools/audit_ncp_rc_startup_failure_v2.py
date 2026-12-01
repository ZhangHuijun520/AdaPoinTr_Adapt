"""Formal failed-start freeze and bounded import/guard diagnosis. No repair/rerun."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib,sys
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
V=B/'timm_binding_revision_v2';O=V/'post_training_failure_freeze_audit_v2'
common='''import os,socket,json,hashlib,subprocess,time,stat
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
qp=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_FC780_o1g2ql_20261130_v1/NCP_R_C_FC780_execution_request_v2.json');qb=qp.read_bytes();assert h(qb)=='e914fdcaefe2d8e0dcffd60599ad26f4343da88731b7acf17f73f88b2bf55277';q=json.loads(qb)
def record(p):
 p=clean(p);s=p.stat();assert p.is_file() and s.st_nlink==1;b=p.read_bytes();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns);return dict(path=str(p),bytes=len(b),sha256=h(b)),b
'''
freeze=common+'''
o=clean(q['output']);files=sorted(p.name for p in o.iterdir() if p.is_file());dirs=sorted(p.name for p in o.iterdir() if p.is_dir());assert files==['events.jsonl','failure.json'] and dirs==['HF_HOME','MPLCONFIGDIR','TMPDIR','TRITON_CACHE_DIR','XDG_CACHE_HOME']
for d in dirs:assert clean(o/d).is_dir() and not list((o/d).iterdir())
art=[];raw={}
for n in files:r,b=record(o/n);art.append(r);raw[n]=b
f=json.loads(raw['failure.json']);ev=[json.loads(l) for l in raw['events.jsonl'].decode().splitlines()];assert len(ev)==1 and ev[0]['event']=='failure' and all(ev[0][k]==f[k] for k in f)
assert f['status']=='FAILED_STOP_NO_RETRY' and f['request_sha256']==h(qb) and f['phase']=='setup' and f['counts']=={} and '__pycache__/ncp_training_entry_contract_v1.cpython-310.pyc' in f['traceback']
controls=[];objects=[]
for p in q['control_paths']:r,b=record(p);controls.append(r);objects.append(json.loads(b))
assert controls[1]['sha256']=='00500ddaca1d7edd8d923a2456b5e43180ca2890f61b39951be803620cd6581a' and controls[2]['sha256']=='3add59a27c11b28c520f456e420477a6c68bd84d0f42609684936a682ed43598'
a,r=objects[1:];assert a['explicit_user_authorization'] is True and a['request_sha256']==h(qb) and r==dict(schema='bcsp-development-runtime-v1',request_sha256=h(qb),authorization_sha256=controls[1]['sha256'])
pane=subprocess.check_output(['tmux','list-panes','-t','ncp_R_C_FC780_o1g2ql_v2','-F','#{pane_dead} #{pane_dead_status} #{pane_pid}'],timeout=8).decode().strip();assert pane.startswith('1 1 ')
print(json.dumps(dict(status='PASS_FORMAL_FAILED_START_ARTIFACT_CONTROL_FREEZE',request_sha256=h(qb),artifacts=art,empty_directories=dirs,controls=controls,pane_status=pane,failure=f,events=ev,no_initial_or_final_checkpoint=True,recorded_counts={},no_training_calls_recorded=True,model_or_RNG_restoration='Not recorded; failure precedes model/optimizer setup. No restoration success claimed.',remote_writes=0,model_calls=0)))
'''
installed=common+'''
expected={Path(r['path']).name:r for r in q['bindings'].values()};expected[qp.name]=dict(path=str(qp),bytes=len(qb),sha256=h(qb));expected['NCP_R_C_FC780_execution_request_v1.json']=dict(path=str(qp.parent/'NCP_R_C_FC780_execution_request_v1.json'),bytes=370237,sha256=q['revision']['supersedes_request_sha256'])
for p in q['control_paths'][1:]:r,b=record(p);expected[Path(p).name]=r
assert len(expected)==25 and {p.name for p in qp.parent.iterdir()}==set(expected)
rows=[]
for n,r in expected.items():
 x,b=record(r['path']);assert (x['bytes'],x['sha256'])==(r['bytes'],r['sha256']);rows.append(x)
ps=subprocess.check_output(['ps','-u','1000','-o','pid=,args='],timeout=8).decode();running=[s for s in ps.splitlines() if q['bindings']['worker']['path'] in s or q['bindings']['launcher']['path'] in s];assert not running
gpu=subprocess.check_output(['/usr/bin/nvidia-smi','-i',q['identity']['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used','--format=csv,noheader,nounits'],timeout=8).decode().strip()
print(json.dumps(dict(status='PASS_UNCHANGED23_PLUS_TWO_CONTROLS_NO_TRAINING_PROCESS',files=rows,exact_root_members=25,matching_training_processes=running,GPU_snapshot=gpu,remote_writes=0,model_calls=0)))
'''
runtime=common+'''
import sys,ast,importlib.util,importlib._bootstrap_external as be
assert sys.version.split()[0]=='3.10.20' and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
r=q['bindings']['gate'];x,b=record(r['path']);assert x['sha256']==r['sha256'];cache=importlib.util.cache_from_source(r['path'])
stdlib=Path(be.__file__);x,b=record(stdlib);tree=ast.parse(b);cl=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='SourceLoader');fn=next(n for n in cl.body if isinstance(n,ast.FunctionDef) and n.name=='get_code')
reads=[n.lineno for n in ast.walk(fn) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='get_data' and n.args and isinstance(n.args[0],ast.Name) and n.args[0].id=='bytecode_path']
catches=[ast.unparse(n.type) for n in ast.walk(fn) if isinstance(n,ast.ExceptHandler) and n.type is not None]
assert reads and 'OSError' in catches
source=b.decode().splitlines();snippets=[dict(line=i,text=source[i-1]) for i in range(fn.lineno,fn.end_lineno+1) if any(w in source[i-1] for w in ('get_data(bytecode_path)','except OSError','dont_write_bytecode','_cache_bytecode','get_data(source_path)'))]
print(json.dumps(dict(status='PASS_REAL_PY310_IMPORTLIB_STATIC_CAUSE',python=sys.version,isolated=sys.flags.isolated,no_site=sys.flags.no_site,dont_write_bytecode=sys.dont_write_bytecode,stdlib_source=x,get_code_line=fn.lineno,bytecode_read_lines=reads,caught_exceptions=catches,snippets=snippets,expected_cache_path=cache,cache_file_exists=os.path.lexists(cache),cache_directory_exists=os.path.lexists(Path(cache).parent),source_file_binding=r,remote_writes=0,model_imports=0,CUDA_calls=0)))
'''
chain=common+'''
import ast
def source(r):
 x,b=record(r['path']);assert (x['bytes'],x['sha256'])==(r['bytes'],r['sha256']);return x,ast.parse(b)
w,wt=source(q['bindings']['worker']);loader=next(n for n in wt.body if isinstance(n,ast.FunctionDef) and n.name=='load');guard=next(n for n in wt.body if isinstance(n,ast.FunctionDef) and n.name=='project_file_guard')
h,ht=source(q['parent']['implementation']['preflight_helper']);finder=next(n for n in ht.body if isinstance(n,ast.ClassDef) and n.name=='FiniteProjectImports');find=next(n for n in finder.body if isinstance(n,ast.FunctionDef) and n.name=='find_spec')
s,st=source(q['parent']['p2_support']);direct=next(n for n in st.body if isinstance(n,ast.FunctionDef) and n.name=='source')
scope=json.loads(clean(q['parent']['parent_scope']['path']).read_bytes());project_sources=len(scope['bindings']['candidate'])+len(scope['bindings']['isolated_model_project_sources'])
print(json.dumps(dict(status='PASS_BOUNDED_FROZEN_IMPORT_CHAIN_REVIEW',worker=w,custom_loader_line=loader.lineno,loader_code=ast.unparse(loader),guard_line=guard.lineno,guard_code=ast.unparse(guard),preflight_helper=h,project_finder_line=find.lineno,project_finder_code=ast.unparse(find),frozen_model_python_sources=project_sources,provider_python_files=[r for r in q['parent']['provider'] if r['path'].endswith('.py')],support=s,existing_source_only_loader=ast.unparse(direct),remote_writes=0,model_imports=0,CUDA_calls=0)))
'''
calls=[]
for name,code,python in [('artifacts_controls',freeze,'/usr/bin/python3'),('installed_processes',installed,'/usr/bin/python3'),('real_importlib',runtime,'/home/jovyan/conda/envs/adapointr-mamba/bin/python3.10'),('bounded_chain',chain,'/usr/bin/python3')]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join([python,'-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
if '--static-only' in sys.argv:
 print(json.dumps(dict(status='STATIC_PASS',calls=[dict(phase=n,bytes=len(c.encode())) for n,s,c in calls])));raise SystemExit(0)
O.mkdir(exist_ok=False)
for name,code,cmd in calls:
 (O/(name+'_readonly_source.py')).write_text(code,encoding='utf-8');x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','40','--',cmd],capture_output=True,timeout=50)
 for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
  with (O/(name+'_'+k+'.bin')).open('xb') as f:f.write(b)
 if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
 with (O/(name+'_receipt.json')).open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
 print(name,j['status'])
