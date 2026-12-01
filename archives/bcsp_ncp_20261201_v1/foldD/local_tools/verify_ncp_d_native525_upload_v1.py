"""Read-only supplemental four-file upload check; no extraction/installation."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,sys,zlib
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/d_native525_preparation_v1'
T=B/'transport_o1g2ql_v1';O=B/'upload_readonly_verification_v1'
receipt=json.loads((T/'transport_freeze_receipt_v1.json').read_bytes());mp=T/'NCP_NRSKT_D_native525_o1g2ql_install_mapping_v1.json'
assert hashlib.sha256(mp.read_bytes()).hexdigest()==receipt['mapping']['sha256']=='151848f15090f25c2ed69999071b64c916ebdd2fd74ff77e8dc1485952a3ff19';mapping=json.loads(mp.read_bytes())
records=[]
for k in ('archive','checksum','sizefile','members'):
 r=receipt[k];p=Path(r['path']);assert p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];records.append(dict(name=p.name,bytes=r['bytes'],sha256=r['sha256']))
code='''import os,socket,json,hashlib,tarfile,io
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
records=RECORDS
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and p.resolve()==p,p;return p
def exact(p,size,digest):
 p=clean(p);s=p.stat();assert p.is_file() and s.st_size==size;b=p.read_bytes();assert len(b)==size and h(b)==digest and s.st_mtime_ns==p.stat().st_mtime_ns;return b
data=[exact(Path('/home/jovyan')/r['name'],r['bytes'],r['sha256']) for r in records]
assert data[1].decode().strip()==records[0]['sha256']+'  '+records[0]['name'] and int(data[2])==records[0]['bytes']
inv=json.loads(data[3]);assert (inv['archive_sha256'],inv['archive_bytes'])==(records[0]['sha256'],records[0]['bytes'])
em={r['member']:r for r in inv['members']};assert len(em)==len(inv['members'])==inv['regular_members']==4 and inv['directory_members']==inv['link_members']==0
payload={}
with tarfile.open(fileobj=io.BytesIO(data[0]),mode='r:gz') as tf:
 ms=tf.getmembers();assert len(ms)==4 and {z.name for z in ms}==set(em)
 for z in ms:
  assert z.isreg() and not z.pax_headers and '/' not in z.name and chr(92) not in z.name and z.name not in ('','.','..')
  e=em[z.name];b=tf.extractfile(z).read();assert z.size==len(b)==e['bytes'] and h(b)==e['sha256'];payload[z.name]=b
b=payload['NCP_NRSKT_D_native525_execution_request_v1.json'];assert h(b)==inv['request_sha256'];q=json.loads(b)
files=[q['bindings'][k] for k in ('worker','scope','matrix')]
for r in files:
 e=em[Path(r['path']).name];assert (e['bytes'],e['sha256'])==(r['bytes'],r['sha256'])
assert not q['execution_authorized'] and q['fold']=='D' and q['arms']==list('NRSKT') and q['counts']['forward']==525
root=clean(q['install_root']);out=clean(q['output'])
assert all(p.parent.is_dir() and os.access(p.parent,os.W_OK|os.X_OK) for p in (root,out))
assert {str(root/n) for n in payload}=={r['path'] for r in files}|{q['control_paths'][0]}
absent=list(dict.fromkeys([str(root),str(out),*q['control_paths'],*(r['path'] for r in files)]))
for p in absent:assert not os.path.lexists(clean(p)),p
print(json.dumps(dict(status='PASS_READONLY_D_NATIVE525_EXACT4_UPLOAD',hostname=socket.gethostname(),uploads=records,members=inv['members'],request_sha256=inv['request_sha256'],install_root=str(root),absent_paths=absent,remote_writes=0)))
'''.replace('RECORDS',repr(records))
ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,len(cmd.encode())
print('Remote command bytes:',len(cmd.encode()))
if '--static-only' in sys.argv:raise SystemExit(0)
O.mkdir(parents=True,exist_ok=False);(O/'readonly_source.py').write_text(code,encoding='utf-8')
x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','40','--',cmd],capture_output=True,timeout=50)
for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
 with (O/(k+'.bin')).open('xb') as f:f.write(b)
if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
assert j['request_sha256']==mapping['request_sha256']=='09dc894592b2fd1762cfbb9cae251e4c7ca0057a3537029bc5f5957feebc0d2e' and set(j['absent_paths'])==set(mapping['paths_must_remain_absent'])
assert [j['install_root']]==mapping['directories_to_create']
assert j['members']==[{k:r[k] for k in ('member','bytes','sha256')} for r in mapping['files']]
j.update(mapping_sha256=receipt['mapping']['sha256'],independent_local_mapping_match=True,full176_reused_assets_and_resources_not_revalidated=True,installation_and_prediction_not_authorized_by_this_check=True)
with (O/'upload_verification_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps(dict(status=j['status'],hostname=j['hostname'],request_sha256=j['request_sha256'],verified_uploads=len(j['uploads']),verified_members=len(j['members']),absent_paths=len(j['absent_paths']),remote_writes=j['remote_writes'])))
