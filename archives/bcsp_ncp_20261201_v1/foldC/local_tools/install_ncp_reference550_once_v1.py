"""Three bounded phases; only final phase can exclusively create554 files/two dirs."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent;B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/reference550_materialization_preparation_v1';O=B/'installation_attempt_v1'
mp=B/'transport_o1g2ql_v1/NCP_reference550_o1g2ql_install_mapping_v1.json';assert hashlib.sha256(mp.read_bytes()).hexdigest()=='3b9400453f0ac577ea761ec5d963165f56d2b49153a1d9ba73d1912a88612c31';mapping=json.loads(mp.read_bytes())
common='''import os,socket,json,hashlib,tarfile,io,time,subprocess,shutil,stat
from pathlib import Path,PurePosixPath
t=time.monotonic()
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
a=clean('/home/jovyan/NCP_reference550_o1g2ql_transport_v1.tar.gz');raw=a.read_bytes();assert len(raw)==294990762 and h(raw)=='531b28ca9f437114a8c497ec16b7d9de42119f2700033a44ff442dee51284fc2'
assert clean(str(a)+'.sha256').read_text().strip()==h(raw)+'  '+a.name and int(clean(str(a)+'.size').read_text())==len(raw)
b=clean(str(a)+'.members.json').read_bytes();assert h(b)=='9462d6148054f819cee146d43d60bf233c42e0f8ccc7d9c8b58ddff54addcdb9';inv=json.loads(b);e={r['member']:r for r in inv['members']};assert len(e)==554
tf=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz');b=tf.extractfile('NCP_reference550_execution_request_v1.json').read();assert h(b)=='17f6beaed2690a29067bdf28071ad905f77122297ac87f3e373a7ff2f2f825af';q=json.loads(b)
root=clean(Path(q['request_path']).parent);assert str(root)=='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_reference550_o1g2ql_20261130_v1'
'''
assets=common+'''
b=tf.extractfile(Path(q['manifest']['path']).name).read();assert len(b)==q['manifest']['bytes'] and h(b)==q['manifest']['sha256'];m=json.loads(b)
rr=q['dependencies']+[r for k,r in q['sources'].items() if k not in ('entry','core')]
for f in m['folds'].values():rr += [f['N_FC']]+[r['file'] for r in f['reused_references'].values()]
rr=list({r['path']:r for r in rr}.values());assert len(rr)==115
for r in rr:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];hh=hashlib.sha256()
 with p.open('rb') as fp:
  for b in iter(lambda:fp.read(8388608),b''):hh.update(b);assert time.monotonic()-t<45
 assert hh.hexdigest()==r['sha256'] and (s.st_size,s.st_mtime_ns)==(p.stat().st_size,p.stat().st_mtime_ns)
print(json.dumps(dict(status='PASS_PREWRITE115_REUSED_ASSETS',assets=115)))
'''
identity=common+'''
i=q['identity'];v=subprocess.run([i['python_realpath'],'-I','-S','-B','--version'],capture_output=True,text=True,timeout=5);assert v.returncode==0 and v.stdout.strip()=='Python '+i['python_version'] and str(clean(i['python_realpath']).resolve())==i['python_realpath']
x=subprocess.run(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8);assert x.returncode==0,x.stderr
gpu=[v.strip() for v in x.stdout.strip().split(',')];assert gpu[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(gpu[4])<=256 and int(gpu[3])-int(gpu[4])>=20480
assert shutil.disk_usage(root.parent).free>=20429246427 and time.time()+72000<q['deadline_epoch']
assert int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024>=8589934592
for p in [root,root/'inputs550']+[root/n for n in e]+[Path(q['authorization_path']),Path(q['output'])]:assert not os.path.lexists(clean(p)),str(p)
for p in (root.parent,Path(q['output']).parent):assert p.is_dir() and os.access(p,os.W_OK)
print(json.dumps(dict(status='PASS_IDENTITY_GPU_STAGED_SPACE_TARGETS',gpu=gpu)))
'''
write=common+'''
ms=tf.getmembers();assert len(ms)==len({m.name for m in ms})==554;data={}
for z in ms:
 n=PurePosixPath(z.name);assert z.isfile() and not n.is_absolute() and '..' not in n.parts and z.name in e
 assert len(n.parts)==1 or len(n.parts)==2 and n.parts[0]=='inputs550'
 b=tf.extractfile(z).read();assert len(b)==z.size==e[z.name]['bytes'] and h(b)==e[z.name]['sha256'];data[z.name]=b
assert sum(n.startswith('inputs550/') for n in data)==550 and set(data)==set(e)
assert shutil.disk_usage(root.parent).free>=20429246427 and time.time()+72000<q['deadline_epoch']
for p in [root,root/'inputs550']+[root/n for n in e]+[Path(q['authorization_path']),Path(q['output'])]:assert not os.path.lexists(clean(p)),str(p)
assert root.parent.is_dir() and os.access(root.parent,os.W_OK)
print(json.dumps(dict(event='EXCLUSIVE_INSTALL554_BEGIN')),flush=True)
os.mkdir(root,0o755);os.mkdir(root/'inputs550',0o755);observed=[]
for n in sorted(e):
 p=clean(root/n)
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644),'wb') as fp:
  os.fchmod(fp.fileno(),0o644);fp.write(data[n]);fp.flush();os.fsync(fp.fileno())
 s=p.stat();assert s.st_size==e[n]['bytes'] and h(p.read_bytes())==e[n]['sha256'] and stat.S_IMODE(s.st_mode)==0o644
 observed.append(dict(member=n,target=str(p),bytes=s.st_size,sha256=e[n]['sha256'],mode='0644'))
print(json.dumps(dict(status='PASS_INSTALLED554_IMMEDIATE_READBACK',files=observed,directories=[str(root),str(root/'inputs550')],reference_materializations=0,CUDA_calls=0,training_steps=0,formal_post_installation_audit=False)))
'''
calls=[]
for name,code in [('readonly115_assets',assets),('readonly_device_resources',identity),('exclusive_install',write)]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
assert mapping['minimum_free_before_install_bytes']==20429246427
O.mkdir(exist_ok=False)
with (O/'claim.json').open('x') as f:json.dump(dict(action='USER_AUTHORIZED_INSTALL554_ONCE',mapping_sha256=hashlib.sha256(mp.read_bytes()).hexdigest(),automatic_retry=False,files=554,directories=2,calls=[dict(phase=n,command_bytes=len(c.encode())) for n,s,c in calls]),f,indent=2)
for name,code,cmd in calls:
 (O/(name+'_source.py')).write_text(code,encoding='utf-8');x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','55','--',cmd],capture_output=True,timeout=60)
 for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
  with (O/(name+'_'+k+'.bin')).open('xb') as f:f.write(b)
 if x.returncode:
  with (O/'failure.json').open('x') as f:json.dump(dict(status='FAILED_STOP_NO_RETRY',phase=name,returncode=x.returncode),f)
  raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{') and 'status' in l));print(name,j['status'])
expected={r['target']:r for r in mapping['files']};assert len(j['files'])==554 and j['directories']==mapping['directories_to_create']
for r in j['files']:assert all(r[k]==expected[r['target']][k] for k in ('member','bytes','sha256'))
j['prewrite115_assets_pass']=True;j['prewrite_device_resources_pass']=True
with (O/'installation_immediate_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
