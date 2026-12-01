"""Four bounded phases; installone supplemental request, no directories."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib,sys
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/metadata_binding_revision_v5'
O=B/'installation_attempt_v5';M=B/'transport_o1g2ql_v5/NCP_R_C_FC780_metadatabound_request_o1g2ql_install_mapping_v5.json'
MH='582eb708c0bd18930ba5c8979f2d948858e8da570645dcaf700d94ab7eb5d004'
assert hashlib.sha256(M.read_bytes()).hexdigest()==MH;mapping=json.loads(M.read_bytes())
receipt=json.loads((B/'transport_o1g2ql_v5/transport_freeze_receipt_v5.json').read_bytes())
upload_records=[]
for k in ('archive','checksum','sizefile','members'):
 r=receipt[k];p=Path(r['path']);assert p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];upload_records.append(dict(path='/home/jovyan/'+p.name,bytes=r['bytes'],sha256=r['sha256']))
assert mapping['install_policy']['files']==1 and mapping['install_policy']['new_directories']==0 and mapping['minimum_free_before_install_bytes']==20133052712
common='''import os,socket,json,hashlib,tarfile,io,time,subprocess,shutil,stat
from pathlib import Path,PurePosixPath
t=time.monotonic();assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
a=clean('/home/jovyan/NCP_R_C_FC780_metadatabound_request_o1g2ql_transport_v5.tar.gz');raw=a.read_bytes();assert len(raw)==75587 and h(raw)=='9b378c6c6315730e8d9d292da4bbdf67ecd41f4e75951ccd36131a039754e70a'
tf=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz');b=tf.extractfile('NCP_R_C_FC780_execution_request_v5.json').read();assert h(b)=='118f8a9c8406e09b6f17ce73913c11d88da85f89f45d21d5a919ade64ca22dbc';q=json.loads(b);assert not q['execution_authorized']
root=clean(q['install_root']);assert str(root)=='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3'
'''
uploads=common+'\nrecords='+repr(upload_records)+'''
for r in records:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];b=p.read_bytes();assert len(b)==r['bytes'] and h(b)==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
print(json.dumps(dict(status='PASS_FOUR_EXACT_UPLOADS',files=records,request_sha256=h(tf.extractfile('NCP_R_C_FC780_execution_request_v5.json').read()),remote_writes=0)))
'''
assets=common+'''
rr=q['reused_assets'];assert len(rr)==len({r['path'] for r in rr})==1308;total=0
for r in rr:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];hh=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):hh.update(b);total+=len(b);assert time.monotonic()-t<45
 assert hh.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
print(json.dumps(dict(status='PASS_PREWRITE1308_ASSETS',assets=1308,hashed_bytes=total,remote_writes=0)))
'''
device=common+'''
i=q['identity'];v=subprocess.run([i['python_realpath'],'-I','-S','-B','--version'],capture_output=True,text=True,timeout=5);assert v.returncode==0 and v.stdout.strip()=='Python '+i['python_version'] and str(clean(i['python_realpath']).resolve())==i['python_realpath']
g=[s.strip() for s in subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used','--format=csv,noheader,nounits'],timeout=8).decode().strip().split(',')];assert g[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(g[4])<=256 and int(g[3])-int(g[4])>=20480
assert not subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-compute-apps=pid','--format=csv,noheader,nounits'],timeout=8).decode().strip()
free=shutil.disk_usage(root.parent).free;assert free>=20133052712 and time.time()+72000<1796227140
mem=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))*1024;assert mem>=8589934592
for p in q['control_paths']+[q['output']]:assert not os.path.lexists(clean(p)),p
for p in (root,root.parent,Path(q['output']).parent):assert p.is_dir() and os.access(p,os.W_OK)
print(json.dumps(dict(status='PASS_IDENTITY_RESOURCES_TARGETS',GPU=g,free_bytes=free,available_memory_bytes=mem,epoch=time.time(),remote_writes=0)))
'''
write=common+'''
b=clean(str(a)+'.members.json').read_bytes();assert len(b)==648 and h(b)=='17a0c617ebea852847719aeabb29f941221cda0a7c49a511d2c4dd52482acf1e';inv=json.loads(b);e={r['member']:r for r in inv['members']};assert len(e)==len(inv['members'])==1
ms=tf.getmembers();assert len(ms)==len({z.name for z in ms})==1;data={}
for z in ms:
 n=PurePosixPath(z.name);assert z.isfile() and not z.pax_headers and not n.is_absolute() and len(n.parts)==1 and n.name not in ('.','..') and chr(92) not in z.name and z.name in e
 b=tf.extractfile(z).read();assert len(b)==z.size==e[z.name]['bytes'] and h(b)==e[z.name]['sha256'];data[z.name]=b
assert set(data)==set(e) and shutil.disk_usage(root.parent).free>=20133052712 and time.time()+72000<1796227140
for p in [*map(Path,q['control_paths']),Path(q['output'])]:assert not os.path.lexists(clean(p)),str(p)
assert root.is_dir() and os.access(root,os.W_OK)
oldnames={Path(r['path']).name for r in q['reused_assets'] if Path(r['path']).parent==root};assert len(oldnames)==8 and {p.name for p in root.iterdir()}==oldnames
print(json.dumps(dict(event='INSTALL_BEGIN')),flush=True);observed=[]
for n in sorted(e):
 p=clean(root/n)
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644),'wb') as f:os.fchmod(f.fileno(),0o644);f.write(data[n]);f.flush();os.fsync(f.fileno())
 s=p.stat();assert s.st_size==e[n]['bytes'] and h(p.read_bytes())==e[n]['sha256'] and stat.S_IMODE(s.st_mode)==0o644
 observed.append(dict(member=n,target=str(p),bytes=s.st_size,sha256=e[n]['sha256'],mode='0644'))
assert {p.name for p in root.iterdir()}==oldnames|set(e)
print(json.dumps(dict(status='PASS_INSTALLED_V5_REQUEST_IMMEDIATE_READBACK',files=observed,directories=[],reused_assets=1308,model_imports=0,CUDA_calls=0,training_steps=0,authorization_created=False,formal_post_installation_audit=False)))
'''
calls=[]
for name,code in [('readonly_uploads',uploads),('readonly1308_assets',assets),('readonly_device_resources',device),('exclusive_install1',write)]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
if '--static-only' in sys.argv:
 print(json.dumps(dict(status='STATIC_PASS',calls=[dict(phase=n,bytes=len(c.encode())) for n,s,c in calls])));raise SystemExit(0)
O.mkdir(exist_ok=False)
with (O/'claim.json').open('x',encoding='utf-8') as f:json.dump(dict(action='USER_AUTHORIZED_NONOVERWRITE_INSTALL1_NO_DIRECTORY',mapping_sha256=MH,files=1,new_directories=0,automatic_retry=False,calls=[dict(phase=n,bytes=len(c.encode())) for n,s,c in calls]),f,indent=2)
for name,code,cmd in calls:
 (O/(name+'_source.py')).write_text(code,encoding='utf-8')
 try:x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','55','--',cmd],capture_output=True,timeout=60)
 except BaseException as e:
  with (O/'failure.json').open('x') as f:json.dump(dict(status='FAILED_STOP_NO_RETRY',phase=name,error=repr(e)),f)
  raise
 for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
  with (O/(name+'_'+k+'.bin')).open('xb') as f:f.write(b)
 if x.returncode:
  with (O/'failure.json').open('x') as f:json.dump(dict(status='FAILED_STOP_NO_RETRY',phase=name,returncode=x.returncode),f)
  raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{') and 'status' in l))
 with (O/(name+'_receipt.json')).open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
 print(name,j['status'])
expected={r['target']:r for r in mapping['files']};assert len(j['files'])==1 and j['directories']==mapping['directories_to_create']
for r in j['files']:assert all(r[k]==expected[r['target']][k] for k in ('member','bytes','sha256'))
j.update(mapping_sha256=MH,request_sha256=mapping['request_sha256'],all1308_assets_rehashed_before_write=True,prewrite_device_resources_pass=True,old_failures_and_installed_files_not_modified=True)
with (O/'installation_immediate_receipt_v5.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
