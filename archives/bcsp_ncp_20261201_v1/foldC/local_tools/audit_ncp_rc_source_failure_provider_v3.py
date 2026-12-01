"""Formal v3 failure freeze and bounded provider-package source inventory; read-only."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib,sys
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/source_only_revision_v3'
O=B/'post_training_failure_provider_audit_v3'
launch=json.loads((B/'training_execution_attempt_v3/single_launch_receipt.json').read_bytes())
common='''import os,socket,json,hashlib,time,stat,subprocess
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
qp=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3/NCP_R_C_FC780_execution_request_v3.json');qb=qp.read_bytes();assert h(qb)=='0fcf758bb16309a8c5924eb28ca468bdf106ca1a2157c31078db14febbfadbd8';q=json.loads(qb)
def record(p):
 p=clean(p);s=p.stat();assert p.is_file();b=p.read_bytes();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns);return dict(path=str(p),bytes=len(b),sha256=h(b)),b
'''
freeze=common+'''
o=clean(q['output']);files=sorted(p.name for p in o.iterdir() if p.is_file());dirs=sorted(p.name for p in o.iterdir() if p.is_dir());assert files==['events.jsonl','failure.json'] and dirs==['HF_HOME','MPLCONFIGDIR','TMPDIR','TRITON_CACHE_DIR','XDG_CACHE_HOME']
for d in dirs:assert not list(clean(o/d).iterdir())
art=[];raw={}
for n in files:r,b=record(o/n);art.append(r);raw[n]=b
f=json.loads(raw['failure.json']);ev=[json.loads(s) for s in raw['events.jsonl'].decode().splitlines()];ff=[e for e in ev if e['event']=='failure'];assert len(ff)==1 and all(ff[0][k]==f[k] for k in f)
assert f['status']=='FAILED_STOP_NO_RETRY' and f['request_sha256']==h(qb) and f['phase']=='setup' and f['counts']=={} and 'pointnet2_modules.py' in f['traceback']
assert not any(e['event'] in ('call','step_complete','initial_checkpoint','training_complete') for e in ev)
pol=[e for e in ev if e['event']=='source_only_import_policy_installed'];summ=[e for e in ev if e['event']=='source_only_import_summary'];assert len(pol)==len(summ)==1 and pol[0]['bound_python_sources']==summ[0]['bound_python_sources']==49 and not summ[0]['bytecode_permissions_added']
rs=[e for e in ev if e['event']=='resource'];assert rs and all(e['rss_bytes']<=q['resources']['rss_bytes'] and e['used_MiB']<=q['resources']['device_used_MiB'] for e in rs)
print(json.dumps(dict(status='PASS_FORMAL_V3_FAILED_START_OUTPUT_FREEZE',request_sha256=h(qb),artifacts=art,empty_directories=dirs,failure=f,event_count=len(ev),resource_samples=len(rs),max_recorded_RSS=max(e['rss_bytes'] for e in rs),max_recorded_GPU_MiB=max(e['used_MiB'] for e in rs),torch_peak_recorded=any(e['torch_peak_allocated_bytes'] is not None for e in rs),source_policy=summ[0],recorded_counts={},no_initial_or_final_checkpoint=True,no_training_calls_recorded=True,no_restoration_snapshot_claim=True,remote_writes=0,model_calls=0)))
'''
controls=common+'''
rows=[];objects=[]
for p in q['control_paths']:r,b=record(p);rows.append(r);objects.append(json.loads(b))
assert rows[1]['sha256']=='AUTH' and rows[2]['sha256']=='RUNTIME'
a,r=objects[1:];assert a['explicit_user_authorization'] is True and a['request_sha256']==h(qb) and r==dict(schema='bcsp-development-runtime-v1',request_sha256=h(qb),authorization_sha256=rows[1]['sha256'])
expected={qp.name:rows[0],Path(q['bindings']['worker']['path']).name:q['bindings']['worker'],Path(q['bindings']['source_loader']['path']).name:q['bindings']['source_loader']}
for r in rows[1:]:expected[Path(r['path']).name]=r
assert len(expected)==5 and {p.name for p in qp.parent.iterdir()}==set(expected)
installed=[]
for r in expected.values():
 x,b=record(r['path']);assert (x['bytes'],x['sha256'])==(r['bytes'],r['sha256']);installed.append(x)
pane=subprocess.check_output(['tmux','list-panes','-t','ncp_R_C_FC780_o1g2ql_v3','-F','#{pane_dead} #{pane_dead_status} #{pane_pid}'],timeout=8).decode().strip();assert pane.startswith('1 1 ')
ps=subprocess.check_output(['ps','-u','1000','-o','pid=,args='],timeout=8).decode();running=[s for s in ps.splitlines() if q['bindings']['worker']['path'] in s or q['bindings']['launcher']['path'] in s];assert not running
print(json.dumps(dict(status='PASS_V3_CONTROLS_AND_FIVE_FILE_TREE_DEAD_PROCESS',request_sha256=h(qb),controls=rows,installed=installed,pane_status=pane,matching_training_processes=running,remote_writes=0,model_calls=0)))
'''.replace('AUTH',launch['authorization_sha256']).replace('RUNTIME',launch['runtime_sha256'])
provider=common+'''
import zipfile,ast
pkg=clean(Path(q['parent']['provider'][0]['path']).parent);wheel=q['parent']['provider'][3];wr,wb=record(wheel['path']);assert (wr['bytes'],wr['sha256'])==(wheel['bytes'],wheel['sha256'])
files=[];directories=[]
for base,dd,ff in os.walk(pkg,followlinks=False):
 assert len(Path(base).relative_to(pkg).parts)<=2
 dd[:]=[d for d in dd if d!='__pycache__'];assert len(dd)<=8
 for d in dd:directories.append(str(clean(Path(base)/d)))
 for n in ff:
  p=clean(Path(base)/n)
  if p.suffix in ('.pyc','.pyo'):continue
  files.append(p);assert len(files)<=32
assert sum(p.stat().st_size for p in files)<=2097152
inventory=[]
with zipfile.ZipFile(wheel['path']) as z:
 names=z.namelist();assert len(names)<=64
 for p in sorted(files):
  r,b=record(p);rel=p.relative_to(pkg).as_posix();name='pointnet2_ops/'+rel;match=name in names and z.read(name)==b
  inventory.append(dict(r,relative=rel,wheel_member=name,wheel_member_exists=name in names,matches_frozen_wheel=match,source=b.decode('utf-8') if p.suffix=='.py' else None))
assert len(inventory)>=3
bound={r['path']:r for r in q['reused_assets']+list(q['bindings'].values())};known=[];missing=[]
for r in inventory:
 if r['path'] in bound:assert (r['bytes'],r['sha256'])==(bound[r['path']]['bytes'],bound[r['path']]['sha256']);known.append(r['relative'])
 elif r['relative'].endswith('.py'):missing.append(r['relative'])
print(json.dumps(dict(status='PASS_BOUNDED_PROVIDER_PACKAGE_AND_FROZEN_WHEEL_INVENTORY',package=str(pkg),wheel=wr,inventory=inventory,subdirectories=directories,already_bound=known,unbound_Python_sources=missing,maximum_files=32,maximum_bytes=2097152,maximum_depth=2,cache_contents_read=False,package_imported=False,remote_writes=0,model_calls=0)))
'''
calls=[]
for name,code in [('failure_outputs',freeze),('controls_and_process',controls),('provider_package_inventory',provider)]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
if '--static-only' in sys.argv:
 print(json.dumps(dict(status='STATIC_PASS',calls=[dict(phase=n,bytes=len(c.encode())) for n,s,c in calls])));raise SystemExit(0)
O.mkdir(exist_ok=False)
for name,code,cmd in calls:
 (O/(name+'_readonly_source.py')).write_text(code,encoding='utf-8');x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','45','--',cmd],capture_output=True,timeout=55)
 for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
  with (O/(name+'_'+k+'.bin')).open('xb') as f:f.write(b)
 if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
 with (O/(name+'_receipt.json')).open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
 print(name,j['status'])
