"""Read-only server verification of the eight-member R_D upload."""
from pathlib import Path
import base64
import hashlib
import json
import shlex
import subprocess
import zlib

ROOT=Path(__file__).resolve().parents[1]
B=ROOT/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_d_preparation_v1'
T=B/'transport_o1g2ql_v1'
OUT=B/'upload_readonly_verification_v1'
MAPPING_SHA='3f920ca5080412364525bd1851535e1819e22dac7e98dc0ca57a840dab5e8d23'
HOST='shu-common-25721452-notebook-o1g2ql-0'
W=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def load(path):
    return json.loads(path.read_bytes())

freeze=load(T/'transport_freeze_receipt_v1.json')
raw=Path(freeze['mapping']['path']).read_bytes()
assert sha(raw)==freeze['mapping']['sha256']==MAPPING_SHA
m=json.loads(raw)
records=[]
for key,r in zip(('archive','checksum','sizefile','members'),m['upload_files'],strict=True):
    local=freeze[key]
    p=Path(local['path'])
    b=p.read_bytes()
    assert str(p.parent)==str(T) and r['path']=='/home/jovyan/'+p.name
    assert (len(b),sha(b))==(r['bytes'],r['sha256'])==(local['bytes'],local['sha256'])
    records.append((r['path'],r['bytes'],r['sha256']))
prefix=f'''
import os,socket,json,hashlib
from pathlib import Path
assert (socket.gethostname(),os.getuid())==({HOST!r},1000)
def sha(b):return hashlib.sha256(b).hexdigest()
def clean(x):
 p=Path(x);assert p.is_absolute() and '..' not in p.parts and not any(t.is_symlink() for t in (p,*p.parents)),x
 return p
'''
upload=prefix+f'records={records!r}\n'+'''
import io,tarfile
def exact(x,n,h):
 p=clean(x);s=p.stat();assert p.is_file() and s.st_nlink==1 and s.st_size==n,x
 b=p.read_bytes();t=p.stat()
 assert len(b)==n and sha(b)==h and (s.st_ino,s.st_mtime_ns,s.st_size)==(t.st_ino,t.st_mtime_ns,t.st_size),x
 return b
a,c,z,i=[exact(*r) for r in records];p,n,h=records[0]
assert c.decode().split()==[h,Path(p).name] and int(z)==n
j=json.loads(i);assert (j['archive_sha256'],j['archive_bytes'],j['archive_name'])==(h,n,Path(p).name)
cells=j['members'];e={r['member']:r for r in cells}
assert len(e)==len(cells)==j['regular_members']==8 and j['directory_members']==j['link_members']==0
got=[];request=None
with tarfile.open(fileobj=io.BytesIO(a),mode='r:gz') as t:
 for m in t:
  k=m.name
  assert m.isreg() and m.mode==420 and not m.pax_headers and k==Path(k).name and k not in ('','.','..') and chr(92) not in k and k in e
  b=t.extractfile(m).read();r=e.pop(k)
  assert m.size==len(b)==r['bytes'] and sha(b)==r['sha256']
  if k=='NCP_R_D_FC780_execution_request_v1.json':
   assert r['sha256']==j['request_sha256'];q=json.loads(b)
   assert (q['arm'],q['fold'],q['counts']['optimizer_step'],q['execution_authorized'])==('R','D',780,False)
   request=r['sha256']
  got.append(r)
assert not e and len(got)==8 and request and sum(r['bytes'] for r in got)==j['unpacked_bytes']
print(json.dumps(dict(status='PASS',uploads=records,members=got,request_sha256=request)))
'''
targets=prefix+f"root={m['new_install_root']!r}\npaths={m['paths_must_remain_absent']!r}\nparents={m['required_existing_writable_parents']!r}\n"+'''
assert all(clean(p).is_dir() for p in parents)
for p in paths:assert not os.path.lexists(clean(p)),p
print(json.dumps(dict(status='PASS',install_root=root,absent_paths=paths,verified_parent_directories=parents)))
'''

def render(code):
    compile(code,'<read-only-upload>', 'exec')
    blob=base64.b85encode(zlib.compress(code.encode(),9)).decode()
    cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c',f'import base64,zlib;exec(zlib.decompress(base64.b85decode({blob!r})))'])
    assert len(cmd.encode())<=2048,len(cmd.encode())
    return cmd

commands={name:(code,render(code)) for name,code in (('uploads_and_members',upload),('destination_absence',targets))}
OUT.mkdir()
results={}
for name,(code,cmd) in commands.items():
    (OUT/(name+'_readonly_source.py')).write_text(code,encoding='utf-8')
    x=subprocess.run(W+['exec','--timeout','40','--',cmd],capture_output=True,timeout=50)
    (OUT/(name+'_stdout.bin')).write_bytes(x.stdout)
    (OUT/(name+'_stderr.bin')).write_bytes(x.stderr)
    if x.returncode:
        raise RuntimeError((x.stdout+x.stderr).decode('utf-8','replace'))
    results[name]=json.loads(x.stdout)
    assert results[name]['status']=='PASS'
r=results['uploads_and_members']
assert r['request_sha256']==m['request_sha256']==freeze['request']['sha256']
assert r['uploads']==list(map(list,records))
assert r['members']==[{k:f[k] for k in ('member','bytes','sha256')} for f in m['files']]
p=results['destination_absence']
assert p['absent_paths']==m['paths_must_remain_absent'] and p['install_root']==m['new_install_root']
assert p['verified_parent_directories']==m['required_existing_writable_parents']
receipt=dict(status='PASS_READONLY_R_D_EXACT8_UPLOAD_AND_ABSENCE',hostname=HOST,
    mapping_sha256=MAPPING_SHA,request_sha256=r['request_sha256'],uploads=m['upload_files'],members=r['members'],
    absent_paths=p['absent_paths'],verified_parent_directories=p['verified_parent_directories'],
    uploaded_files=4,archive_members=8,full_reused_asset_rehash_required_before_install=1314,
    remote_writes=0,installed=False,training_steps=0)
with (OUT/'upload_verification_receipt_v1.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump(receipt,f,indent=2);f.write('\n')
print(json.dumps({k:receipt[k] for k in ('status','hostname','request_sha256','uploaded_files','archive_members','remote_writes')}))
