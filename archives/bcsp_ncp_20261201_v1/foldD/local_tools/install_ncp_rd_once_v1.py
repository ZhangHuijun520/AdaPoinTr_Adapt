"""Four bounded phases to exclusively install the eight authorized R_D files."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import shlex
import subprocess
import sys
import zlib

ROOT=Path(__file__).resolve().parents[1]
B=ROOT/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_d_preparation_v1'
T=B/'transport_o1g2ql_v1'
O=B/'installation_attempt_v1'
MAP=T/'NCP_R_D_FC780_o1g2ql_install_mapping_v1.json'
MH='3f920ca5080412364525bd1851535e1819e22dac7e98dc0ca57a840dab5e8d23'
RH='f1a35c12accf368d115eba685ca7866f389e6bf720ae76c07ed2728f5f62ffad'
W=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def put(path,data):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(data,f,indent=2,ensure_ascii=False);f.write('\n')


def render(code):
    compile(code,'<bounded-installation>','exec')
    z=base64.b85encode(zlib.compress(code.encode(),9)).decode()
    cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c',f'import base64,zlib;exec(zlib.decompress(base64.b85decode({z!r})))'])
    assert len(cmd.encode())<=2048,len(cmd.encode())
    return cmd


mapping_raw=MAP.read_bytes()
assert sha(mapping_raw)==MH
m=json.loads(mapping_raw)
verify_path=B/'upload_readonly_verification_v1/upload_verification_receipt_v1.json'
check=json.loads(verify_path.read_bytes())
assert check['status']=='PASS_READONLY_R_D_EXACT8_UPLOAD_AND_ABSENCE' and check['mapping_sha256']==MH and check['request_sha256']==m['request_sha256']==RH
assert check['uploads']==m['upload_files'] and check['absent_paths']==m['paths_must_remain_absent']
assert m['install_policy']['files']==8 and m['install_policy']['new_directories']==1 and not m['install_policy']['overwrite']
assert m['execution_separate_authorization_required'] and not m['install_policy']['run_training']
root=m['new_install_root']
assert m['directories_to_create']==[root] and m['existing_install_root'] is None
assert {str(PurePosixPath(r['target']).parent) for r in m['files']}=={root}
assert check['members']==[{k:r[k] for k in ('member','bytes','sha256')} for r in m['files']]
q_local=B/'NCP_R_D_FC780_execution_request_v1.json'
assert sha(q_local.read_bytes())==RH
q=json.loads(q_local.read_bytes())
keys=('worker','constructor','contract','order','initial','initial_rng','C_cleanup_receipt')
wanted=[q['bindings'][k] for k in keys]+[dict(path=q['control_paths'][0],bytes=q_local.stat().st_size,sha256=RH)]
by_name={PurePosixPath(r['path']).name:r for r in wanted}
for r in m['files']:
    assert by_name[r['member']]==dict(path=r['target'],bytes=r['bytes'],sha256=r['sha256'])
assert len(by_name)==len(m['files'])==8 and q['reused_assets']==m['reused_assets']
assert m['minimum_free_before_install_bytes']==q['readiness']['required_group_free_bytes']+sum(r['bytes'] for r in m['files'])
for r in m['upload_files']:
    p=T/PurePosixPath(r['path']).name
    b=p.read_bytes()
    assert (len(b),sha(b))==(r['bytes'],r['sha256'])
assert m['upload_files'][0]==m['upload']
assert q['identity']==m['identity'] and q['resources']==m['resources']
assert not q['execution_authorized'] and m['required_existing_writable_parents']==[str(PurePosixPath(root).parent),str(PurePosixPath(q['output']).parent)]
paths=[root,*sorted(r['target'] for r in m['files']),*q['control_paths'][1:],q['output']]
assert paths==m['paths_must_remain_absent']

prefix=f'''
import os,socket,hashlib,json
from pathlib import Path
assert (socket.gethostname(),os.getuid())==({m['identity']['hostname']!r},1000)
def h(b):return hashlib.sha256(b).hexdigest()
def clean(x):
 p=Path(x);assert p.is_absolute() and p.resolve()==p,x
 return p
def get(x,n,hv):
 p=clean(x);s=p.stat();assert p.is_file() and s.st_nlink==1 and s.st_size==n,x
 b=p.read_bytes();t=p.stat()
 assert len(b)==n and h(b)==hv and (s.st_ino,s.st_mtime_ns,s.st_size)==(t.st_ino,t.st_mtime_ns,t.st_size),x
 return b
'''
up=m['upload']
items=[(r['path'],r['bytes'],r['sha256']) for r in m['upload_files']]
uploads=prefix+f'items={items!r}\n'+'''
a,b,c,d=[get(*x) for x in items];p,n,hv=items[0]
assert b.decode().split()==[hv,Path(p).name] and int(c)==n
j=json.loads(d)
assert (j['archive_name'],j['archive_bytes'],j['archive_sha256'])==(Path(p).name,n,hv)
assert len(j['members'])==j['regular_members']==8 and j['directory_members']==j['link_members']==0
print(json.dumps(dict(status='PASS_FOUR_HPC_UPLOADS',files=items,members=j['members'],request_sha256=j['request_sha256'])))
'''
common=prefix+f'''
import io,tarfile
raw=get({items[0][0]!r},{items[0][1]},{items[0][2]!r})
tf=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz')
qr=tf.extractfile('NCP_R_D_FC780_execution_request_v1.json').read()
assert h(qr)=={RH!r}
q=json.loads(qr)
assert (q['arm'],q['fold'],q['counts']['optimizer_step'],q['execution_authorized'])==('R','D',780,False)
'''
assets=common+'''
import time
start=time.monotonic();total=0
rr=q['reused_assets'];assert len(rr)==len({r['path'] for r in rr})==1314
for r in rr:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'],str(p)
 d=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):d.update(b);total+=len(b);assert time.monotonic()-start<45
 t=p.stat();assert d.hexdigest()==r['sha256'] and (s.st_size,s.st_ino,s.st_mtime_ns)==(t.st_size,t.st_ino,t.st_mtime_ns),str(p)
print(json.dumps(dict(status='PASS_1314_REUSED_ASSETS',assets=len(rr),hashed_bytes=total,remote_writes=0)))
'''
target_checks=f'''
root=clean(q['install_root']);out=clean(q['output'])
assert str(root)=={root!r}
for p in (root.parent,out.parent):assert p.is_dir() and os.access(p,os.W_OK),str(p)
assert all(not os.path.lexists(clean(p)) for p in [root,out,*q['control_paths'],*[q['bindings'][k]['path'] for k in {keys!r}]])
free=shutil.disk_usage(root.parent).free
assert free>={m['minimum_free_before_install_bytes']} and time.time()+72000<1796227140
'''
device=common+'''
import subprocess,shutil,time
i=q['identity'];p=clean(i['python_realpath'])
assert p.resolve(strict=True)==p and subprocess.check_output([str(p),'-I','-S','-B','--version'],text=True,timeout=5).strip()=='Python '+i['python_version']
sm=['/usr/bin/nvidia-smi','-i',i['gpu_uuid']]
g=[s.strip() for s in subprocess.check_output(sm+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free','--format=csv,noheader,nounits'],text=True,timeout=8).strip().split(',')]
assert g[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(g[4])<=256 and int(g[5])>=20480,g
assert not subprocess.check_output(sm+['--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True,timeout=8).strip()
mem=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024;assert mem>=8589934592
assert not os.environ.get('LD_PRELOAD') and shutil.which('tmux') and subprocess.run(['tmux','has-session','-t','='+q['tmux_session']],capture_output=True).returncode!=0
'''+target_checks+'''
print(json.dumps(dict(status='PASS_DEVICE_RESOURCES_AND_ABSENT_TARGETS',gpu=g,free_bytes=free,memory_bytes=mem,root=str(root),remote_writes=0)))
'''
install=common+'''
import stat,shutil,time
'''+target_checks+f'''
rs=[q['bindings'][k] for k in {keys!r}]+[dict(path=q['control_paths'][0],bytes=len(qr),sha256=h(qr))]
e={{Path(r['path']).name:r for r in rs}}
assert len(e)==8 and all(str(root/n)==r['path'] for n,r in e.items())
data={{}}
for z in tf.getmembers():
 n=z.name;assert z.isreg() and z.mode==420 and not z.pax_headers and n in e and n not in data
 b=tf.extractfile(z).read();assert len(b)==z.size==e[n]['bytes'] and h(b)==e[n]['sha256'];data[n]=b
assert set(data)==set(e) and not os.path.lexists(root)
print('EXCLUSIVE_INSTALL_BEGIN',flush=True)
os.mkdir(root,0o755)
os.chmod(root,0o755)
observed=[]
for n,b in sorted(data.items()):
 p=clean(root/n)
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644),'wb') as f:
  os.fchmod(f.fileno(),0o644);f.write(b);f.flush();os.fsync(f.fileno())
 s=p.stat();assert stat.S_IMODE(s.st_mode)==420;get(str(p),e[n]['bytes'],e[n]['sha256'])
 observed.append(dict(member=n,target=str(p),bytes=s.st_size,sha256=e[n]['sha256'],mode='0644'))
assert {{p.name for p in root.iterdir()}}==set(e) and stat.S_IMODE(root.stat().st_mode)==0o755
assert not any(os.path.lexists(p) for p in [out,*q['control_paths'][1:]])
print(json.dumps(dict(status='PASS_INSTALLED_R_D_EXACT8_IMMEDIATE_READBACK',files=observed,directories=[str(root)],training_steps=0)))
'''
calls=[(name,code,render(code),expected) for name,code,expected in (
    ('readonly_uploads',uploads,'PASS_FOUR_HPC_UPLOADS'),
    ('readonly_assets',assets,'PASS_1314_REUSED_ASSETS'),
    ('readonly_resources_targets',device,'PASS_DEVICE_RESOURCES_AND_ABSENT_TARGETS'),
    ('exclusive_install',install,'PASS_INSTALLED_R_D_EXACT8_IMMEDIATE_READBACK'))]
if '--static-only' in sys.argv:
    print(json.dumps({name:len(cmd.encode()) for name,_,cmd,_ in calls}));raise SystemExit(0)
O.mkdir()
put(O/'claim.json',dict(action='USER_AUTHORIZED_EXACT8_INSTALL_ONE_NEW_DIRECTORY',mapping_sha256=MH,request_sha256=RH,
                       files=8,new_directories=1,overwrite=False,automatic_retry=False,training_authorized=False))
for name,code,cmd,expected in calls:
    (O/(name+'_source.py')).write_text(code,encoding='utf-8')
    try:
        p=subprocess.run(W+['exec','--timeout','55','--',cmd],capture_output=True,timeout=65)
        (O/(name+'_stdout.bin')).write_bytes(p.stdout)
        (O/(name+'_stderr.bin')).write_bytes(p.stderr)
        if p.returncode:
            raise RuntimeError((p.stdout+p.stderr).decode('utf-8','replace'))
        j=json.loads(p.stdout.splitlines()[-1])
        assert j['status']==expected
        if name=='readonly_uploads':
            assert j['files']==list(map(list,items)) and j['members']==check['members'] and j['request_sha256']==RH
        if name=='exclusive_install':
            assert j['directories']==m['directories_to_create'] and j['files']==[dict(r,mode='0644') for r in m['files']]
        put(O/(name+'_receipt.json'),j)
        print(j['status'],flush=True)
    except BaseException as error:
        put(O/'failure.json',dict(status='FAILED_STOP_NO_RETRY',phase=name,error=repr(error)))
        raise
put(O/'installation_immediate_receipt_v1.json',dict(j,mapping_sha256=MH,request_sha256=RH,
    prewrite_1314_reused_assets_verified=True,prewrite_resources_and_absence_verified=True,
    authorization_created=False,runtime_created=False,model_imports=0,formal_post_installation_audit=False))
