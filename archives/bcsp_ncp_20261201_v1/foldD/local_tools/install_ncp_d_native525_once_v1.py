"""Four bounded phases; install four Native525 files and one directory."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib,sys
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/d_native525_preparation_v1'
O=B/'installation_attempt_v1';M=B/'transport_o1g2ql_v1/NCP_NRSKT_D_native525_o1g2ql_install_mapping_v1.json'
MH='151848f15090f25c2ed69999071b64c916ebdd2fd74ff77e8dc1485952a3ff19'
assert hashlib.sha256(M.read_bytes()).hexdigest()==MH;mapping=json.loads(M.read_bytes())
receipt=json.loads((B/'transport_o1g2ql_v1/transport_freeze_receipt_v1.json').read_bytes())
upload_records=[]
for k in ('archive','checksum','sizefile','members'):
 r=receipt[k];p=Path(r['path']);assert p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];upload_records.append(dict(path='/home/jovyan/'+p.name,bytes=r['bytes'],sha256=r['sha256']))
verify=B/'upload_readonly_verification_v1/upload_verification_receipt_v1.json'
checked=json.loads(verify.read_bytes())
assert checked['status']=='PASS_READONLY_D_NATIVE525_EXACT4_UPLOAD' and checked['mapping_sha256']==MH
assert upload_records==mapping['upload_files'] and mapping['install_policy']['overwrite'] is False
assert checked['request_sha256']==mapping['request_sha256'] and set(checked['absent_paths'])==set(mapping['paths_must_remain_absent'])
assert checked['members']==[{k:r[k] for k in ('member','bytes','sha256')} for r in mapping['files']]
rq=Path(mapping['evidence']['request']['path']).read_bytes();q=json.loads(rq)
assert hashlib.sha256(rq).hexdigest()==mapping['request_sha256'] and not q['execution_authorized']
assert q['reused_assets']==mapping['reused_assets'] and len(q['reused_assets'])==176
ents=[q['bindings'][k] for k in ('worker','scope','matrix')]+[dict(path=q['control_paths'][0],bytes=len(rq),sha256=mapping['request_sha256'])]
assert {r['path']:(r['bytes'],r['sha256']) for r in ents}=={r['target']:(r['bytes'],r['sha256']) for r in mapping['files']}
assert q['install_root']==mapping['install_root'] and not mapping['install_policy']['run_prediction']
assert mapping['directories_to_create']==[mapping['install_root']]
assert mapping['install_policy']['files']==4 and mapping['install_policy']['new_directories']==1 and mapping['minimum_free_before_install_bytes']==20132876780
common='''import os,socket,json,hashlib,tarfile,io,time,subprocess,shutil,stat
from pathlib import Path
t=time.monotonic();assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
a=clean('/home/jovyan/NCP_NRSKT_D_native525_o1g2ql_transport_v1.tar.gz');raw=a.read_bytes();assert len(raw)==38097 and h(raw)=='e88282574723fd9461a77374e64cdb622b7bd395a4ddf9cc647a0e0d7a2dc99c'
tf=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz');b=tf.extractfile('NCP_NRSKT_D_native525_execution_request_v1.json').read();assert h(b)=='09dc894592b2fd1762cfbb9cae251e4c7ca0057a3537029bc5f5957feebc0d2e';q=json.loads(b);assert not q['execution_authorized'] and q['fold']=='D' and q['arms']==list('NRSKT') and q['counts']['forward']==525
root=clean(q['install_root']);assert str(root)=='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_D_native525_20261201_v1'
'''
uploads=common+'\nrecords='+repr(upload_records)+'''
for r in records:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];b=p.read_bytes();assert len(b)==r['bytes'] and h(b)==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
print(json.dumps(dict(status='PASS_FOUR_EXACT_UPLOADS',files=records,request_sha256=h(tf.extractfile('NCP_NRSKT_D_native525_execution_request_v1.json').read()),remote_writes=0)))
'''
assets=common+'''
rr=q['reused_assets'];assert len(rr)==len({r['path'] for r in rr})==176;total=0
for r in rr:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];hh=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):hh.update(b);total+=len(b);assert time.monotonic()-t<45
 assert hh.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
print(json.dumps(dict(status='PASS_PREWRITE176_ASSETS',assets=176,hashed_bytes=total,remote_writes=0)))
'''
device=common+'''
i=q['identity'];v=subprocess.run([i['python_realpath'],'-I','-S','-B','--version'],capture_output=True,text=True,timeout=5);assert v.returncode==0 and v.stdout.strip()=='Python '+i['python_version'] and str(clean(i['python_realpath']).resolve())==i['python_realpath']
g=[s.strip() for s in subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free','--format=csv,noheader,nounits'],timeout=8).decode().strip().split(',')];assert g[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(g[4])<=256 and int(g[5])>=20480
assert not subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-compute-apps=pid','--format=csv,noheader,nounits'],timeout=8).decode().strip()
free=shutil.disk_usage(root.parent).free;assert free>=20132876780 and time.time()+72000<1796227140
mem=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))*1024;assert mem>=8589934592
for p in [str(root),q['output']]+[q['bindings'][k]['path'] for k in ('worker','scope','matrix')]+q['control_paths']:assert not os.path.lexists(clean(p)),p
for p in (root.parent,Path(q['output']).parent):assert p.is_dir() and os.access(p,os.W_OK)
print(json.dumps(dict(status='PASS_IDENTITY_RESOURCES_TARGETS',GPU=g,free_bytes=free,available_memory_bytes=mem,epoch=time.time(),remote_writes=0)))
'''
write=common+'''
entries=[q['bindings'][k] for k in ('worker','scope','matrix')]+[dict(path=q['control_paths'][0],bytes=len(b),sha256=h(b))]
e={Path(r['path']).name:r for r in entries};assert len(e)==4 and all(str(root/n)==r['path'] for n,r in e.items())
ms=tf.getmembers();assert len(ms)==len({z.name for z in ms})==4;data={}
for z in ms:
 assert z.isreg() and not z.pax_headers and z.name in e
 b=tf.extractfile(z).read();assert len(b)==z.size==e[z.name]['bytes'] and h(b)==e[z.name]['sha256'];data[z.name]=b
assert set(data)==set(e) and shutil.disk_usage(root.parent).free>=20132876780 and time.time()+72000<1796227140
for p in [str(root),q['output']]+[r['path'] for r in entries]+q['control_paths'][1:]:assert not os.path.lexists(clean(p)),str(p)
assert all(p.is_dir() and os.access(p,os.W_OK|os.X_OK) for p in (root.parent,clean(q['output']).parent))
print(json.dumps(dict(event='INSTALL_BEGIN')),flush=True);observed=[]
root.mkdir(mode=0o755,exist_ok=False)
assert stat.S_IMODE(root.stat().st_mode)==0o755
for n in sorted(e):
 p=clean(root/n)
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644),'wb') as f:os.fchmod(f.fileno(),0o644);f.write(data[n]);f.flush();os.fsync(f.fileno())
 s=p.stat();assert s.st_size==e[n]['bytes'] and h(p.read_bytes())==e[n]['sha256'] and stat.S_IMODE(s.st_mode)==0o644
 observed.append(dict(member=n,target=str(p),bytes=s.st_size,sha256=e[n]['sha256'],mode='0644'))
assert {p.name for p in root.iterdir()}==set(e)
assert not any(os.path.lexists(k) for k in [q['output'],*q['control_paths'][1:]])
print(json.dumps(dict(status='PASS_INSTALLED_D_NATIVE525_FOUR_FILES_IMMEDIATE_READBACK',files=observed,directories=[str(root)],reused_assets=176,model_imports=0,CUDA_calls=0,training_steps=0,authorization_created=False,formal_post_installation_audit=False)))
'''
calls=[]
assert f"len(raw)=={mapping['upload']['bytes']}" in common
for name,code in [('readonly_uploads',uploads),('readonly176_assets',assets),('readonly_device_resources',device),('exclusive_install4',write)]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
if '--static-only' in sys.argv:
 print(json.dumps(dict(status='STATIC_PASS',calls=[dict(phase=n,bytes=len(c.encode())) for n,s,c in calls])));raise SystemExit(0)
O.mkdir(exist_ok=False)
with (O/'claim.json').open('x',encoding='utf-8') as f:json.dump(dict(action='USER_AUTHORIZED_NONOVERWRITE_INSTALL4_ONE_DIRECTORY',mapping_sha256=MH,files=4,new_directories=1,automatic_retry=False,calls=[dict(phase=n,bytes=len(c.encode())) for n,s,c in calls]),f,indent=2)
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
expected={r['target']:r for r in mapping['files']};assert len(j['files'])==4 and j['directories']==mapping['directories_to_create']
for r in j['files']:assert all(r[k]==expected[r['target']][k] for k in ('member','bytes','sha256'))
j.update(mapping_sha256=MH,request_sha256=mapping['request_sha256'],all176_assets_rehashed_before_write=True,prewrite_device_resources_pass=True,old_failures_and_installed_files_not_modified=True)
with (O/'installation_immediate_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
