"""Exclusive22-file install. Revalidate all1263 assets and resource guards; no training."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
O=B/'installation_attempt_v1';M=B/'transport_o1g2ql_v1/NCP_R_C_FC780_o1g2ql_install_mapping_v1.json'
MH='9e9d7b39ccf6ba98fcf9fd188c96f9b0264d6a9bacc2f56c186b0c93e3b03268'
assert hashlib.sha256(M.read_bytes()).hexdigest()==MH
mapping=json.loads(M.read_bytes());assert mapping['install_policy']['files']==22 and mapping['install_policy']['new_directories']==1
common='''import os,socket,json,hashlib,tarfile,io,time,subprocess,shutil,stat
from pathlib import Path,PurePosixPath
t=time.monotonic()
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
a=clean('/home/jovyan/NCP_R_C_FC780_o1g2ql_transport_v1.tar.gz');raw=a.read_bytes();assert len(raw)==2388534 and h(raw)=='b1c256ad1c49534de87c3e70ee49b7c6ed6cac8e437d2e1d47fc0c933218afdc'
assert clean(str(a)+'.sha256').read_text().strip()==h(raw)+'  '+a.name and int(clean(str(a)+'.size').read_text())==len(raw)
b=clean(str(a)+'.members.json').read_bytes();assert len(b)==4099 and h(b)=='ea84b49747a9ca3a8f9a383f6a42a8238321c2e749e544d66b86e9f30b3da322'
inv=json.loads(b);e={r['member']:r for r in inv['members']};assert len(e)==len(inv['members'])==22
tf=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz');b=tf.extractfile('NCP_R_C_FC780_execution_request_v1.json').read();assert h(b)=='b6f1220a7dd5b8d194a1180e98307c04d085c70c92330a762c9a22c3f6b1d2b2';q=json.loads(b)
assert q['execution_authorized'] is False
root=clean(q['install_root']);assert str(root)=='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_FC780_o1g2ql_20261130_v1'
'''
checks='''
def assets():
 rr=q['reused_assets'];assert len(rr)==len({r['path'] for r in rr})==1263
 for r in rr:
  p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];hh=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(8388608),b''):hh.update(b);assert time.monotonic()-t<45
  assert hh.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
def ready():
 i=q['identity'];v=subprocess.run([i['python_realpath'],'-I','-S','-B','--version'],capture_output=True,text=True,timeout=5);assert v.returncode==0 and v.stdout.strip()=='Python '+i['python_version'] and str(clean(i['python_realpath']).resolve())==i['python_realpath']
 gpu=[s.strip() for s in subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used','--format=csv,noheader,nounits'],timeout=8).decode().strip().split(',')];assert gpu[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(gpu[4])<=256 and int(gpu[3])-int(gpu[4])>=20480
 assert not subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-compute-apps=pid','--format=csv,noheader,nounits'],timeout=8).decode().strip()
 free=shutil.disk_usage(root.parent).free;assert free>=20138280231 and time.time()+72000<1796227140
 mem=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))*1024;assert mem>=8589934592
 for p in [root,*map(Path,q['control_paths'][1:]),Path(q['output'])]+[root/n for n in e]:assert not os.path.lexists(clean(p)),str(p)
 for p in (root.parent,Path(q['output']).parent):assert p.is_dir() and os.access(p,os.W_OK)
 return dict(GPU=gpu,free_bytes=free,available_memory_bytes=mem,epoch=time.time())
'''
assets_check=checks[:checks.index('def ready():')]
identity_check=checks[checks.index('def ready():'):]
probe_assets=common+assets_check+"\nassets();print(json.dumps(dict(status='PASS_PREWRITE1263_ASSETS',assets=1263,remote_writes=0)))\n"
probe_identity=common+identity_check+"\nr=ready();print(json.dumps(dict(status='PASS_IDENTITY_RESOURCES_TARGETS',resources=r,remote_writes=0)))\n"
write=common+'''
ms=tf.getmembers();assert len(ms)==len({z.name for z in ms})==22;data={}
for z in ms:
 n=PurePosixPath(z.name);assert z.isfile() and not z.pax_headers and not n.is_absolute() and len(n.parts)==1 and n.name not in ('.','..') and chr(92) not in z.name and z.name in e
 b=tf.extractfile(z).read();assert len(b)==z.size==e[z.name]['bytes'] and h(b)==e[z.name]['sha256'];data[z.name]=b
assert set(data)==set(e)
assert shutil.disk_usage(root.parent).free>=20138280231 and time.time()+72000<1796227140
for p in [root,*map(Path,q['control_paths'][1:]),Path(q['output'])]+[root/n for n in e]:assert not os.path.lexists(clean(p)),str(p)
assert root.parent.is_dir() and os.access(root.parent,os.W_OK)
r=dict(free_bytes=shutil.disk_usage(root.parent).free,epoch=time.time())
print(json.dumps(dict(event='INSTALL_BEGIN',resources=r)),flush=True)
os.mkdir(root,0o755);observed=[]
for n in sorted(e):
 p=clean(root/n)
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644),'wb') as fp:
  os.fchmod(fp.fileno(),0o644);fp.write(data[n]);fp.flush();os.fsync(fp.fileno())
 s=p.stat();assert s.st_size==e[n]['bytes'] and h(p.read_bytes())==e[n]['sha256'] and stat.S_IMODE(s.st_mode)==0o644
 observed.append(dict(member=n,target=str(p),bytes=s.st_size,sha256=e[n]['sha256'],mode='0644'))
assert set(p.name for p in root.iterdir())==set(e)
print(json.dumps(dict(status='PASS_INSTALLED22_IMMEDIATE_READBACK',files=observed,directories=[str(root)],reused_assets=1263,prewrite_resources=r,model_imports=0,CUDA_calls=0,training_steps=0,authorization_created=False,formal_post_installation_audit=False)))
'''
calls=[]
for name,code in [('readonly1263_assets',probe_assets),('readonly_device_resources',probe_identity),('exclusive_install22',write)]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))'])
 assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
assert mapping['minimum_free_before_install_bytes']==20138280231
O.mkdir(exist_ok=False)
with (O/'claim.json').open('x',encoding='utf-8') as f:json.dump(dict(action='USER_AUTHORIZED_INSTALL22_ONCE',mapping_sha256=MH,automatic_retry=False,files=22,directories=1,calls=[dict(phase=n,command_bytes=len(c.encode())) for n,s,c in calls]),f,indent=2)
for name,code,cmd in calls:
 (O/(name+'_source.py')).write_text(code,encoding='utf-8')
 try:x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','55','--',cmd],capture_output=True,timeout=60)
 except BaseException as ex:
  with (O/'failure.json').open('x') as f:json.dump(dict(status='FAILED_STOP_NO_RETRY',phase=name,error=repr(ex)),f)
  raise
 for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
  with (O/(name+'_'+k+'.bin')).open('xb') as f:f.write(b)
 if x.returncode:
  with (O/'failure.json').open('x') as f:json.dump(dict(status='FAILED_STOP_NO_RETRY',phase=name,returncode=x.returncode),f)
  raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{') and 'status' in l));print(name,j['status'])
expected={r['target']:r for r in mapping['files']};assert len(j['files'])==22 and j['directories']==mapping['directories_to_create']
for r in j['files']:assert all(r[k]==expected[r['target']][k] for k in ('member','bytes','sha256'))
j.update(mapping_sha256=MH,request_sha256=mapping['request_sha256'],all1263_assets_rehashed_before_write=True,prewrite_device_resources_pass=True)
with (O/'installation_immediate_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
