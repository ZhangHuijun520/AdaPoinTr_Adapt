"""Read-only supplemental single-request upload check; no extraction/installation."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/timm_binding_revision_v2'
T=B/'transport_o1g2ql_v2';O=B/'upload_readonly_verification_v2'
receipt=json.loads((T/'transport_freeze_receipt_v2.json').read_bytes());mp=T/'NCP_R_C_FC780_request_o1g2ql_install_mapping_v2.json'
assert hashlib.sha256(mp.read_bytes()).hexdigest()==receipt['mapping']['sha256'];mapping=json.loads(mp.read_bytes())
records=[]
for k in ('archive','checksum','sizefile','members'):
 r=receipt[k];p=Path(r['path']);assert p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];records.append(dict(name=p.name,bytes=r['bytes'],sha256=r['sha256']))
code='''import os,socket,json,hashlib,tarfile,io,time
from pathlib import Path,PurePosixPath
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
t=time.monotonic();records=RECORDS
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
def exact(p,size,digest):
 p=clean(p);s=p.stat();assert p.is_file() and s.st_size==size;b=p.read_bytes();assert len(b)==size and h(b)==digest and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns);return b
data=[exact(Path('/home/jovyan')/r['name'],r['bytes'],r['sha256']) for r in records]
assert data[1].decode().strip()==records[0]['sha256']+'  '+records[0]['name'] and int(data[2])==records[0]['bytes']
inv=json.loads(data[3]);assert inv['archive_sha256']==records[0]['sha256'] and inv['archive_bytes']==records[0]['bytes'] and len(inv['members'])==inv['regular_members']==1
e=inv['members'][0]
with tarfile.open(fileobj=io.BytesIO(data[0]),mode='r:gz') as tf:
 ms=tf.getmembers();assert len(ms)==1;z=ms[0];n=PurePosixPath(z.name);assert z.isfile() and not z.pax_headers and len(n.parts)==1 and not n.is_absolute() and n.name not in ('.','..') and chr(92) not in z.name and z.name==e['member']
 b=tf.extractfile(z).read();assert z.size==len(b)==e['bytes'] and h(b)==e['sha256']==inv['request_sha256']=='e914fdcaefe2d8e0dcffd60599ad26f4343da88731b7acf17f73f88b2bf55277';q=json.loads(b)
assert q['execution_authorized'] is False and q['identity']['timm_version']==q['parent']['identity']['timm_version']=='1.0.27'
root=clean(q['install_root']);old=root/'NCP_R_C_FC780_execution_request_v1.json';b=old.read_bytes();assert h(b)==q['revision']['supersedes_request_sha256'];expected={Path(r['path']).name:r for r in q['bindings'].values()};assert len(expected)==21
for r in expected.values():exact(r['path'],r['bytes'],r['sha256'])
expected[old.name]={};assert root.is_dir() and {p.name for p in root.iterdir()}==set(expected)
absent=q['control_paths']+[q['output']]
for p in absent:assert not os.path.lexists(clean(p)),p
assert time.monotonic()-t<30
print(json.dumps(dict(status='PASS_READONLY_V2_EXACT1_UPLOAD',hostname=socket.gethostname(),uploads=records,member=e,request_sha256=inv['request_sha256'],existing22_hashes_unchanged=True,existing_root=str(root),absent_paths=absent,seconds=time.monotonic()-t,remote_writes=0,model_imports=0,new_request_installed=False,training_steps=0)))
'''.replace('RECORDS',repr(records))
ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,len(cmd.encode())
O.mkdir(exist_ok=False);(O/'readonly_source.py').write_text(code,encoding='utf-8')
x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','40','--',cmd],capture_output=True,timeout=50)
for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
 with (O/(k+'.bin')).open('xb') as f:f.write(b)
if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')));r=mapping['files'][0]
assert j['request_sha256']==mapping['request_sha256'] and all(j['member'][k]==r[k] for k in ('member','bytes','sha256')) and j['absent_paths']==mapping['paths_must_remain_absent']
j.update(mapping_sha256=receipt['mapping']['sha256'],independent_local_mapping_match=True,full1285_reused_assets_and_resources_not_revalidated=True,installation_and_training_not_authorized_by_this_check=True)
with (O/'upload_verification_receipt_v2.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps({k:j[k] for k in ('status','hostname','request_sha256','existing22_hashes_unchanged','absent_paths','seconds','remote_writes','new_request_installed','training_steps')}))
