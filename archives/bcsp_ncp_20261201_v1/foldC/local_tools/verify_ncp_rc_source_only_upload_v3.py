"""Bounded read-only3-member source-only upload check. Never extracts or imports model code."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/source_only_revision_v3'
T=B/'transport_o1g2ql_v3';O=B/'upload_readonly_verification_v3'
receipt=json.loads((T/'transport_freeze_receipt_v3.json').read_bytes())
mp=T/'NCP_R_C_FC780_sourceonly_o1g2ql_install_mapping_v3.json'
assert hashlib.sha256(mp.read_bytes()).hexdigest()==receipt['mapping']['sha256']
mapping=json.loads(mp.read_bytes());records=[]
for k in ('archive','checksum','sizefile','members'):
 r=receipt[k];p=Path(r['path'])
 assert p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
 records.append(dict(name=p.name,bytes=r['bytes'],sha256=r['sha256']))
code='''import socket,os,json,hashlib,tarfile,io,time
from pathlib import Path,PurePosixPath
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
t=time.monotonic();records=RECORDS
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
def h(b):return hashlib.sha256(b).hexdigest()
data=[]
for r in records:
 p=clean(Path('/home/jovyan')/r['name']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];b=p.read_bytes()
 assert len(b)==r['bytes'] and h(b)==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns);data.append(b)
assert data[1].decode().strip()==records[0]['sha256']+'  '+records[0]['name'] and int(data[2])==records[0]['bytes']
inv=json.loads(data[3]);e={r['member']:r for r in inv['members']};assert len(e)==len(inv['members'])==3 and inv['archive_sha256']==records[0]['sha256'] and inv['archive_bytes']==records[0]['bytes']
members=[];seen=set();q=None
with tarfile.open(fileobj=io.BytesIO(data[0]),mode='r:gz') as tf:
 for z in tf:
  n=PurePosixPath(z.name);assert z.isfile() and not z.pax_headers and not n.is_absolute() and len(n.parts)==1 and n.name not in ('.','..') and chr(92) not in z.name and z.name in e and z.name not in seen and len(seen)<3
  r=e[z.name];assert z.size==r['bytes'];b=tf.extractfile(z).read();assert len(b)==r['bytes'] and h(b)==r['sha256'] and time.monotonic()-t<40
  seen.add(z.name);members.append(dict(member=z.name,bytes=len(b),sha256=h(b)))
  if z.name=='NCP_R_C_FC780_execution_request_v3.json':
   assert h(b)=='0fcf758bb16309a8c5924eb28ca468bdf106ca1a2157c31078db14febbfadbd8';q=json.loads(b)
assert len(seen)==3 and seen==set(e) and q is not None and not q['execution_authorized']
assert q['schema']=='bcsp-ncp-R-C-FC780-training-v1' and q['fold']=='C' and q['arm']=='R' and q['counts']['optimizer_step']==780
root=clean(q['install_root']);assert str(root)=='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3'
absent=[root,*map(Path,q['control_paths'][1:]),Path(q['output'])]
for p in absent+[root/n for n in seen]:assert not os.path.lexists(clean(p)),str(p)
assert root.parent.is_dir() and Path(q['output']).parent.is_dir()
print(json.dumps(dict(status='PASS_READONLY_SOURCEONLY_V3_EXACT3_UPLOAD',hostname=socket.gethostname(),uid=os.getuid(),uploads=records,members=members,request_sha256=inv['request_sha256'],absent_paths=list(map(str,absent)),seconds=time.monotonic()-t,remote_writes=0,model_imports=0,installed=False,training_steps=0)))
'''.replace('RECORDS',repr(records))
ast.parse(code)
blob=base64.b85encode(zlib.compress(code.encode(),9)).decode()
cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))'])
assert len(cmd.encode())<=2048,len(cmd.encode())
O.mkdir(exist_ok=False);(O/'readonly_source.py').write_text(code,encoding='utf-8')
x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','45','--',cmd],capture_output=True,timeout=55)
for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
 with (O/(k+'.bin')).open('xb') as f:f.write(b)
if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
expected={r['member']:r for r in mapping['files']}
assert len(j['members'])==3 and j['request_sha256']==mapping['request_sha256']
assert {r['member'] for r in j['members']}==set(expected)
for r in j['members']:assert (r['bytes'],r['sha256'])==(expected[r['member']]['bytes'],expected[r['member']]['sha256'])
j.update(independent_local_mapping_matched=True,full_installation_readiness_not_claimed=True,reused1290_asset_rehash_deferred_until_separately_authorized_installation=True,mapping_sha256=receipt['mapping']['sha256'])
with (O/'upload_verification_receipt_v3.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps({k:j[k] for k in ('status','hostname','request_sha256','absent_paths','seconds','remote_writes','installed','training_steps')}))
