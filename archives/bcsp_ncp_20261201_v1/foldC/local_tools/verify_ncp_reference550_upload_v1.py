"""Read-only exact554 upload verification; no extraction, imports or installation."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent;B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/reference550_materialization_preparation_v1';T=B/'transport_o1g2ql_v1';O=B/'upload_readonly_verification_v1'
receipt=json.loads((T/'transport_freeze_receipt_v1.json').read_bytes());mapping=json.loads((T/'NCP_reference550_o1g2ql_install_mapping_v1.json').read_bytes())
records=[]
for k in ('archive','checksum','sizefile','members'):
 r=receipt[k];p=Path(r['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];records.append(dict(name=p.name,bytes=r['bytes'],sha256=r['sha256']))
code='''import socket,os,json,hashlib,tarfile,io,time
from pathlib import Path,PurePosixPath
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
t=time.monotonic();records=RECORDS
def clean(p):
 p=Path(p);assert not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
def h(b):return hashlib.sha256(b).hexdigest()
data=[]
for r in records:
 p=clean(Path('/home/jovyan')/r['name']);s=p.stat();b=p.read_bytes();assert p.is_file() and len(b)==s.st_size==r['bytes'] and h(b)==r['sha256']
 assert (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns);data.append(b)
assert data[1].decode().strip()==records[0]['sha256']+'  '+records[0]['name'] and int(data[2])==records[0]['bytes']
inv=json.loads(data[3]);e={r['member']:r for r in inv['members']};assert len(e)==554
members=[];seen=set();q=None;manifest=None
with tarfile.open(fileobj=io.BytesIO(data[0]),mode='r:gz') as tf:
 for z in tf:
  n=PurePosixPath(z.name);assert z.isfile() and not n.is_absolute() and '..' not in n.parts and z.name in e and z.name not in seen and len(seen)<554
  b=tf.extractfile(z).read();r=e[z.name];assert len(b)==z.size==r['bytes'] and h(b)==r['sha256'] and time.monotonic()-t<40
  seen.add(z.name);members.append(dict(member=z.name,bytes=len(b),sha256=h(b)))
  if z.name=='NCP_reference550_execution_request_v1.json':
   assert h(b)=='17f6beaed2690a29067bdf28071ad905f77122297ac87f3e373a7ff2f2f825af';q=json.loads(b)
  if z.name=='NCP_reference550_full630_binding_manifest_v1.json':manifest=json.loads(b)
assert len(seen)==554 and sum(n.startswith('inputs550/') for n in seen)==550 and q is not None and manifest is not None and not q['execution_authorized']
root=clean(Path(q['request_path']).parent);assert str(root)=='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_reference550_o1g2ql_20261130_v1'
assert all(len(f['cases'])==315 and len(f['reused_references'])==40 and len(f['batches'])==35 for f in manifest['folds'].values())
absent=[root,root/'inputs550',Path(q['authorization_path']),Path(q['output'])]
for p in absent+[root/n for n in seen]:assert not os.path.lexists(clean(p)),str(p)
assert root.parent.is_dir() and Path(q['output']).parent.is_dir()
print(json.dumps(dict(status='PASS_READONLY_REFERENCE550_EXACT554_UPLOAD',hostname=socket.gethostname(),uploads=records,members=members,request_sha256=inv['request_sha256'],absent_paths=[str(p) for p in absent],full_manifest_cases=630,new_inputs=550,reused_references=80,seconds=time.monotonic()-t,remote_writes=0,reference_materializations=0)))
'''.replace('RECORDS',repr(records))
ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,len(cmd.encode())
O.mkdir(exist_ok=False);(O/'readonly_source.py').write_text(code,encoding='utf-8')
x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','45','--',cmd],capture_output=True,timeout=55)
for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
 with (O/(k+'.bin')).open('xb') as f:f.write(b)
if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')));assert len(j['members'])==554 and j['request_sha256']==mapping['request_sha256']
expected={r['member']:r for r in mapping['files']}
for r in j['members']:assert (r['bytes'],r['sha256'])==(expected[r['member']]['bytes'],expected[r['member']]['sha256'])
j['independent_local_mapping_matched']=True
with (O/'upload_verification_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps({k:j[k] for k in ('status','hostname','request_sha256','full_manifest_cases','new_inputs','reused_references','remote_writes','reference_materializations','seconds')}))
