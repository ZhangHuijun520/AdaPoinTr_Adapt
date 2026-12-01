"""Read-only supplemental three-file upload check; no extraction/installation."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,sys,zlib
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/k_d_pair_preparation_v1'
T=B/'transport_o1g2ql_v1';O=B/'upload_readonly_verification_v1'
receipt=json.loads((T/'transport_freeze_receipt_v1.json').read_bytes());mp=T/'NCP_K_D_FC780_o1g2ql_install_mapping_v1.json'
assert hashlib.sha256(mp.read_bytes()).hexdigest()==receipt['mapping']['sha256']=='03f2dcb6a9a67f455fabde11b23659817686318326153f936b98f63e5e5780e5';mapping=json.loads(mp.read_bytes())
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
em={r['member']:r for r in inv['members']};assert len(em)==len(inv['members'])==inv['regular_members']==3 and inv['directory_members']==inv['link_members']==0
payload={}
with tarfile.open(fileobj=io.BytesIO(data[0]),mode='r:gz') as tf:
 ms=tf.getmembers();assert len(ms)==3 and {z.name for z in ms}==set(em)
 for z in ms:
  assert z.isreg() and not z.pax_headers and '/' not in z.name and chr(92) not in z.name and z.name not in ('','.','..')
  e=em[z.name];b=tf.extractfile(z).read();assert z.size==len(b)==e['bytes'] and h(b)==e['sha256'];payload[z.name]=b
b=payload['NCP_K_D_FC780_execution_request_v1.json'];assert h(b)==inv['request_sha256'];q=json.loads(b)
files=[q['bindings'][k] for k in ('worker','S_D_freeze')]
for r in files:
 e=em[Path(r['path']).name];assert (e['bytes'],e['sha256'])==(r['bytes'],r['sha256'])
assert not q['execution_authorized'] and (q['arm'],q['fold'])==('K','D')
root=clean(q['install_root']);expected={Path(r['path']).name:r for r in q['reused_assets'] if Path(r['path']).parent==root};assert len(expected)==15
pair=json.loads(payload[Path(q['bindings']['S_D_freeze']['path']).name])
assert pair['status']=='PASS_FORMAL_NCP_S_D_POST_TRAINING_FREEZE' and pair['request_sha256']==q['revision']['paired_S_D_request_sha256']
rd=q['bindings']['R_D_freeze'];assert expected[Path(rd['path']).name]==rd
for r in expected.values():exact(r['path'],r['bytes'],r['sha256'])
assert root.is_dir() and {p.name for p in root.iterdir()}==set(expected)
absent=[*[r['path'] for r in files],*q['control_paths'],q['output']]
for p in absent:assert not os.path.lexists(clean(p)),p
print(json.dumps(dict(status='PASS_READONLY_K_D_EXACT3_UPLOAD',hostname=socket.gethostname(),uploads=records,members=inv['members'],existing_members=sorted(expected),request_sha256=inv['request_sha256'],existing_root=str(root),absent_paths=absent,remote_writes=0,model_imports=0,new_request_installed=False,training_steps=0)))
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
assert j['request_sha256']==mapping['request_sha256']=='3c86a048a111fb696f2a44a05451310de0edd4b21c5f8f5a2322407204258400' and j['absent_paths']==mapping['paths_must_remain_absent']
assert j['existing_members']==mapping['expected_existing_root_members'] and j['existing_root']==mapping['existing_install_root']
assert mapping['reused_R_D_freeze'] in mapping['reused_assets']
assert Path(mapping['reused_R_D_freeze']['path']).name in j['existing_members']
assert j['members']==[{k:r[k] for k in ('member','bytes','sha256')} for r in mapping['files']]
j.update(mapping_sha256=receipt['mapping']['sha256'],independent_local_mapping_match=True,full1337_reused_assets_and_resources_not_revalidated=True,installation_and_training_not_authorized_by_this_check=True)
with (O/'upload_verification_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps({k:j[k] for k in ('status','hostname','request_sha256','existing_members','absent_paths','remote_writes','new_request_installed','training_steps')}))
