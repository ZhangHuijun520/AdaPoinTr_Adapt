"""Read-only full668-file precheck then one authorized reference materialization launch."""
from pathlib import Path
import ast,base64,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent;O=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/reference550_materialization_preparation_v1/materialization_execution_attempt_v1'
common='''import socket,os,json,hashlib,subprocess,time,shutil,shlex
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
qp=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_reference550_o1g2ql_20261130_v1/NCP_reference550_execution_request_v1.json');b=qp.read_bytes();qh=hashlib.sha256(b).hexdigest();assert qh=='17f6beaed2690a29067bdf28071ad905f77122297ac87f3e373a7ff2f2f825af';q=json.loads(b)
'''
assets=common+'''
mr=q['manifest'];b=clean(mr['path']).read_bytes();assert len(b)==mr['bytes'] and hashlib.sha256(b).hexdigest()==mr['sha256'];m=json.loads(b)
rr=list(q['sources'].values())+q['dependencies']+[mr]
for f in m['folds'].values():rr += [f['N_FC']]+[r['file'] for r in f['reused_references'].values()]+[r['input'] for cid,r in f['cases'].items() if cid not in f['reused_references']]
rr=list({r['path']:r for r in rr}.values());assert len(rr)==668
t=time.monotonic()
for r in rr:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];h=hashlib.sha256()
 with p.open('rb') as fp:
  for b in iter(lambda:fp.read(8388608),b''):h.update(b);assert time.monotonic()-t<45
 assert h.hexdigest()==r['sha256'] and (s.st_size,s.st_mtime_ns)==(p.stat().st_size,p.stat().st_mtime_ns)
print(json.dumps(dict(status='PASS_ALL668_ASSETS_CODE_INPUTS',files=668,request_sha256=qh)))
'''
device=common+'''
i=q['identity'];v=subprocess.run([i['python_realpath'],'-I','-S','-B','--version'],capture_output=True,text=True,timeout=5);assert v.returncode==0 and v.stdout.strip()=='Python '+i['python_version'] and str(clean(i['python_realpath']).resolve())==i['python_realpath']
x=subprocess.run(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8);assert x.returncode==0,x.stderr
g=[v.strip() for v in x.stdout.strip().split(',')];assert g[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(g[4])<=256 and int(g[3])-int(g[4])>=20480
assert shutil.disk_usage(qp.parent).free>=q['staged_storage']['required_staged_start_free_bytes'] and time.time()+72000<q['deadline_epoch']
assert int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024>=8589934592
for k in ('authorization_path','output'):assert not os.path.lexists(clean(q[k])) and Path(q[k]).parent.is_dir()
assert not os.environ.get('LD_PRELOAD') and shutil.which('tmux')
x=subprocess.run(['tmux','has-session','-t','=ncp_reference550_o1g2ql_v1'],capture_output=True);assert x.returncode!=0
print(json.dumps(dict(status='PASS_DEVICE_RESOURCE_FRESH_CONTROLS',gpu=g,free_disk_bytes=shutil.disk_usage(qp.parent).free)))
'''
launch=common+'''
for k in ('authorization_path','output'):assert not os.path.lexists(clean(q[k]))
assert time.time()<q['deadline_epoch']
a=dict(action='NCP_REFERENCE550_ONCE',request_sha256=qh,counts=q['counts'],automatic_retry=False,training=False);b=json.dumps(a,sort_keys=True,indent=2).encode();ah=hashlib.sha256(b).hexdigest()
with clean(q['authorization_path']).open('xb') as fp:fp.write(b);fp.flush();os.fsync(fp.fileno())
cmd=['env']+[k+'='+str(v) for k,v in q['environment'].items()]+[q['identity']['python_realpath'],'-I','-S','-B',q['sources']['entry']['path'],'--request',str(qp),'--request-sha256',qh,'--authorization',q['authorization_path'],'--authorization-sha256',ah]
x=subprocess.run(['tmux','new-session','-d','-s','ncp_reference550_o1g2ql_v1','-c',str(qp.parent),shlex.join(cmd),';','set-option','-t','ncp_reference550_o1g2ql_v1','remain-on-exit','on'],capture_output=True,text=True,timeout=10);assert x.returncode==0,x.stderr
print(json.dumps(dict(status='SINGLE_REFERENCE550_LAUNCH_SUBMITTED',request_sha256=qh,authorization_sha256=ah,session='ncp_reference550_o1g2ql_v1',automatic_retry=False,output=q['output'])))
'''
calls=[]
for name,code in [('readonly668_assets',assets),('readonly_device_resources',device),('single_launch',launch)]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
O.mkdir(exist_ok=False)
with (O/'claim.json').open('x') as fp:json.dump(dict(action='USER_AUTHORIZED_REFERENCE550_ONCE',request_sha256='17f6beaed2690a29067bdf28071ad905f77122297ac87f3e373a7ff2f2f825af',automatic_retry=False),fp)
for name,code,cmd in calls:
 (O/(name+'_source.py')).write_text(code,encoding='utf-8');x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','50','--',cmd],capture_output=True,timeout=60)
 for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
  with (O/(name+'_'+k+'.bin')).open('xb') as fp:fp.write(b)
 if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
 with (O/(name+'_receipt.json')).open('x') as fp:json.dump(j,fp,indent=2)
 print(json.dumps(j))
