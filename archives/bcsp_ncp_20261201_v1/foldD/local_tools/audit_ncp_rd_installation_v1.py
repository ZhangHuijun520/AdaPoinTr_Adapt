"""Independent post-install audit of the R_D installation. Server operations are read-only."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import shlex
import subprocess
import sys
import zlib

BASE=Path(__file__).resolve().parents[1]/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_d_preparation_v1'
OUT=BASE/'post_installation_freeze_audit_v1'
MAP=BASE/'transport_o1g2ql_v1/NCP_R_D_FC780_o1g2ql_install_mapping_v1.json'
MP='3f920ca5080412364525bd1851535e1819e22dac7e98dc0ca57a840dab5e8d23'
RQ='f1a35c12accf368d115eba685ca7866f389e6bf720ae76c07ed2728f5f62ffad'
W=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(p):
    return json.loads(Path(p).read_bytes())


def exact(r):
    p=Path(r['path'])
    b=p.read_bytes()
    assert (len(b),sha(b))==(r['bytes'],r['sha256']),p
    return b


def put(p,v):
    with p.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(v,f,ensure_ascii=False,indent=2)
        f.write('\n')


raw=MAP.read_bytes()
assert sha(raw)==MP
m=json.loads(raw)
request=exact(m['evidence']['request'])
assert sha(request)==m['request_sha256']==RQ
q=json.loads(request)
root=m['new_install_root']
assert m['directories_to_create']==[root] and q['install_root']==root
assert not q['execution_authorized'] and not m['install_policy']['overwrite']
assert (q['arm'],q['fold'],q['counts']['optimizer_step'])==('R','D',780)
assert q['reused_assets']==m['reused_assets'] and len(q['reused_assets'])==1314
prior=read(BASE/'installation_attempt_v1/installation_immediate_receipt_v1.json')
assert prior['status']=='PASS_INSTALLED_R_D_EXACT8_IMMEDIATE_READBACK'
assert (prior['mapping_sha256'],prior['request_sha256'])==(MP,RQ)
cpu=json.loads(exact(m['evidence']['CPU']))
p3=json.loads(exact(m['evidence']['P3']))
assert cpu['status']=='PASS_TARGETED_D_ENTRY_CPU_CONTRACT' and p3['worker']==q['bindings']['worker']
assert m['evidence']['P3']==q['evidence']['D_P3'] and m['evidence']['CPU']==q['evidence']['D_CPU']
assert cpu['payload']['worker']['remote']==q['bindings']['worker']
bindings={PurePosixPath(v['remote']['path']).name:v['remote'] for v in cpu['payload'].values()}
rp=PurePosixPath(q['control_paths'][0])
bindings[rp.name]=dict(path=str(rp),bytes=len(request),sha256=RQ)
assert len(bindings)==8
assert m['expected_root_members_after_install']==sorted(bindings)
assert [dict(member=n,target=r['path'],bytes=r['bytes'],sha256=r['sha256'])
        for n,r in sorted(bindings.items())]==m['files']

prefix=f'''
import os,socket,stat,json,hashlib
from pathlib import Path
assert (socket.gethostname(),os.getuid())==({q['identity']['hostname']!r},1000)
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and p.resolve()==p,p
 return p
def sha_file(p,r):
 p=clean(p);s=p.stat();assert p.is_file() and s.st_size==r['bytes'],p
 k=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):k.update(b)
 t=p.stat();assert k.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns),p
 return t
root=clean({root!r})
rp=clean({str(rp)!r});b=rp.read_bytes();assert h(b)=={RQ!r}
q=json.loads(b)
'''
keys=tuple(cpu['payload'])
tree=prefix+f'''
rows=[q['bindings'][k] for k in {keys!r}]+[dict(path=str(rp),bytes=len(b),sha256=h(b))]
e={{Path(r['path']).name:r for r in rows}}
d=root.stat();assert root.is_dir() and d.st_uid==1000 and stat.S_IMODE(d.st_mode)==493
assert len(e)==8 and {{p.name for p in root.iterdir()}}==set(e)
files=[]
for n,r in sorted(e.items()):
 p=root/n;assert str(p)==r['path']
 s=sha_file(p,r);assert s.st_uid==1000 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==420
 files.append(dict(member=n,target=str(p),bytes=s.st_size,sha256=r['sha256'],uid=s.st_uid,mode='0644'))
paths=q['control_paths'][1:]+[q['output']]
assert all(not os.path.lexists(clean(p)) for p in paths)
assert (q['fold'],q['arm'],q['execution_authorized'])==('D','R',False)
print(json.dumps(dict(status='PASS_EXACT_D_TREE',request_sha256=h(b),directory=dict(path=str(root),mode='0755',uid=d.st_uid),files=files,absent_execution_paths=paths)))
'''
reuse=prefix+'''
rr=q['reused_assets']
assert len(rr)==len({r['path'] for r in rr})==1314
for r in rr:sha_file(r['path'],r)
index=h(json.dumps(sorted((r['path'],r['bytes'],r['sha256']) for r in rr),separators=(',',':')).encode())
print(json.dumps(dict(status='PASS_REUSED_1314',verified=len(rr),verified_bytes=sum(r['bytes'] for r in rr),index_sha256=index)))
'''
contract=prefix+'''
def J(k):
 r=q['bindings'][k];p=clean(r['path']);sha_file(p,r);return json.loads(p.read_bytes())
order=J('order');manifest=J('manifest');index=J('reference_index');init=J('initial');c=J('contract');handoff=J('C_cleanup_receipt')
for f in ('C','D'):
 i=index['folds'][f];m=manifest['folds'][f];assert i['formal_freeze_pass'] and len(i['cases'])==len(m['cases'])==315 and set(i['cases'])==set(m['cases'])
 for cid,r in i['cases'].items():assert r['fold']==f and r['role']=='train' and r['target_sha256']==m['cases'][cid]['target_sha256']
m=manifest['folds']['D'];assert order['fold']=='D' and order['canonical_case_ids']==m['canonical_ids']
assert q['checkpoint']==init['mother'] and q['checkpoint']['sha256']==m['mother_sha256']
assert (init['model_seed'],c['fold'],c['updates_each'],c['arms'])==(2026112102,'D',780,['R','S','K','T'])
assert handoff['status']=='VERIFIED_EXACT_551_C_FILE_CLEANUP' and handoff['removed_files']==551
assert len(order['steps'])==len(order['batch_content_sha256_by_step'])==780
assert order['source_order_sha256']==q['D_source_order_sha256']
key=h(json.dumps(order['batch_content_sha256_by_step'],separators=(',',':')).encode())
print(json.dumps(dict(status='PASS_D_REFERENCE_ORDER_AND_HANDOFF',cases_C=315,cases_D=315,steps=780,keys_sha256=key,mother_sha256=m['mother_sha256'],source_order_sha256=order['source_order_sha256'],C_cleanup=q['bindings']['C_cleanup_receipt']['sha256'])))
'''


def render(code):
    compile(code,'<read-only-audit>','exec')
    blob=base64.b85encode(zlib.compress(code.encode(),9)).decode()
    cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c',f'import base64,zlib;exec(zlib.decompress(base64.b85decode({blob!r})))'])
    assert len(cmd.encode())<=2048,len(cmd.encode())
    return cmd


calls=[(label,code,render(code),status) for label,code,status in (
    ('exact_eight_file_tree',tree,'PASS_EXACT_D_TREE'),
    ('reused_asset_rehash',reuse,'PASS_REUSED_1314'),
    ('reference_order_handoff',contract,'PASS_D_REFERENCE_ORDER_AND_HANDOFF'))]
if '--static-only' in sys.argv:
    print(json.dumps({label:len(cmd.encode()) for label,_,cmd,_ in calls}));raise SystemExit(0)
OUT.mkdir()
results={}
for label,code,cmd,status in calls:
    (OUT/(label+'_readonly_source.py')).write_text(code,encoding='utf-8')
    p=subprocess.run(W+['exec','--timeout','50','--',cmd],capture_output=True,timeout=60)
    (OUT/(label+'_stdout.bin')).write_bytes(p.stdout)
    (OUT/(label+'_stderr.bin')).write_bytes(p.stderr)
    if p.returncode:
        raise RuntimeError((p.stdout+p.stderr).decode('utf-8','replace'))
    r=json.loads(p.stdout)
    assert r['status']==status
    results[label]=r
    put(OUT/(label+'_receipt.json'),r)
    print(r['status'],flush=True)
r=results['exact_eight_file_tree']
assert r['request_sha256']==RQ and r['directory']['path']==root
assert r['files']==[dict(f,uid=1000,mode='0644') for f in m['files']]
assert r['absent_execution_paths']==q['control_paths'][1:]+[q['output']]
reused=results['reused_asset_rehash']
expected=sha(json.dumps(sorted((r['path'],r['bytes'],r['sha256']) for r in q['reused_assets']),separators=(',',':')).encode())
assert reused['index_sha256']==expected and reused['verified']==1314
co=results['reference_order_handoff']
local_order=json.loads(exact(dict(q['bindings']['order'],path=cpu['payload']['order']['local'])))
assert co['keys_sha256']==sha(json.dumps(local_order['batch_content_sha256_by_step'],separators=(',',':')).encode())
assert co['mother_sha256']==q['checkpoint']['sha256'] and co['C_cleanup']==q['bindings']['C_cleanup_receipt']['sha256']
assert co['source_order_sha256']==q['D_source_order_sha256']
receipt=dict(status='PASS_FORMAL_NCP_R_D_POST_INSTALLATION_FREEZE',mapping_sha256=MP,request_sha256=RQ,
    exact_installed_files=8,installed_directories=1,results=results,
    fresh_prelaunch_resource_and_asset_revalidation_required=True,training_execution_authorized=False,
    remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0)
put(OUT/'formal_post_installation_freeze_receipt_v1.json',receipt)
print(receipt['status'])
