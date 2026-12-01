"""Independent post-install audit of the T_D installation. Server operations are read-only."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import shlex
import subprocess
import sys
import zlib

BASE=Path(__file__).resolve().parents[1]/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/t_d_pair_preparation_v1'
OUT=BASE/'post_installation_freeze_audit_v1'
MAP=BASE/'transport_o1g2ql_v1/NCP_T_D_FC780_o1g2ql_install_mapping_v1.json'
MP='fae45e011aeff6affd0be1aa8ff57eb7d31f4b92f36041e65fc2ae2676c6e5a5'
RQ='ddfa792e63f65f800904c4ec40c05002d4791c4ca048d8cb7b6375a9036135d1'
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
root=m['existing_install_root']
assert m['directories_to_create']==[] and q['install_root']==root
assert not q['execution_authorized'] and not m['install_policy']['overwrite']
assert (q['arm'],q['fold'],q['counts']['optimizer_step'])==('T','D',780)
assert q['reused_assets']==m['reused_assets'] and len(q['reused_assets'])==1346
prior=read(BASE/'installation_attempt_v1/installation_immediate_receipt_v1.json')
assert prior['status']=='PASS_INSTALLED_T_D_THREE_FILES_IMMEDIATE_READBACK'
assert (prior['mapping_sha256'],prior['request_sha256'])==(MP,RQ)
cpu=json.loads(exact(m['evidence']['CPU']))
p3=json.loads(exact(m['evidence']['P3']))
assert cpu['status']=='PASS' and cpu['worker_sha256']==q['bindings']['worker']['sha256']
assert cpu['exact_joint_objective'] and cpu['positive_band_gradient']
assert cpu['fold_D_EJ_masks_exact_2_3_mm'] and cpu['positive_keep_gradient'] and cpu['mismatched_reference_order_rejected']
assert p3['status']=='PASS_P3_T_D_PENDING_AUTHORIZATION' and p3['request']==m['evidence']['request']
assert m['evidence']['CPU']==q['evidence']['T_D_CPU']==p3['CPU']
for arm in ('R_D','S_D','K_D'):
    key=arm+'_freeze'
    b=exact(p3[key]);pair=json.loads(b)
    assert sha(b)==q['bindings'][key]['sha256']
    assert pair['status']=='PASS_FORMAL_NCP_'+arm+'_POST_TRAINING_FREEZE'
    assert pair['request_sha256']==q['revision']['paired_'+arm+'_request_sha256']
assert m['reused_R_D_freeze']==q['bindings']['R_D_freeze'] and m['reused_R_D_freeze'] in q['reused_assets']
assert m['reused_S_D_freeze']==q['bindings']['S_D_freeze'] and m['reused_S_D_freeze'] in q['reused_assets']
prior_bindings={PurePosixPath(r['path']).name:r for r in q['reused_assets']
                if str(PurePosixPath(r['path']).parent)==root}
assert len(prior_bindings)==20 and sorted(prior_bindings)==m['expected_existing_root_members']
bindings={PurePosixPath(q['bindings'][k]['path']).name:q['bindings'][k] for k in ('worker','K_D_freeze')}
rp=PurePosixPath(q['control_paths'][0])
bindings[rp.name]=dict(path=str(rp),bytes=len(request),sha256=RQ)
assert len(bindings)==3 and not set(prior_bindings).intersection(bindings)
assert m['expected_root_members_after_install']==sorted(prior_bindings|bindings)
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
keys=('worker','K_D_freeze')
tree=prefix+f'''
rows=[q['bindings'][k] for k in {keys!r}]+[dict(path=str(rp),bytes=len(b),sha256=h(b))]
prior=[r for r in q['reused_assets'] if Path(r['path']).parent==root];assert len(prior)==20
e={{Path(r['path']).name:r for r in prior+rows}}
d=root.stat();assert root.is_dir() and d.st_uid==1000 and stat.S_IMODE(d.st_mode)==493
assert len(e)==23 and {{p.name for p in root.iterdir()}}==set(e)
files=[]
for n,r in sorted(e.items()):
 p=root/n;assert str(p)==r['path']
 s=sha_file(p,r);assert s.st_uid==1000 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==420
 files.append(dict(member=n,target=str(p),bytes=s.st_size,sha256=r['sha256'],uid=s.st_uid,mode='0644'))
paths=q['control_paths'][1:]+[q['output']]
assert all(not os.path.lexists(clean(p)) for p in paths)
assert (q['fold'],q['arm'],q['execution_authorized'])==('D','T',False)
print(json.dumps(dict(status='PASS_EXACT_D_TREE',request_sha256=h(b),directory=dict(path=str(root),mode='0755',uid=d.st_uid),files=files,absent_execution_paths=paths)))
'''
reuse=prefix+'''
rr=q['reused_assets']
assert len(rr)==len({r['path'] for r in rr})==1346
for r in rr:sha_file(r['path'],r)
index=h(json.dumps(sorted((r['path'],r['bytes'],r['sha256']) for r in rr),separators=(',',':')).encode())
print(json.dumps(dict(status='PASS_REUSED_1346',verified=len(rr),verified_bytes=sum(r['bytes'] for r in rr),index_sha256=index)))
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

pair_check=prefix+'''
def J(k):
 r=q['bindings'][k];p=clean(r['path']);sha_file(p,r);return json.loads(p.read_bytes())
rng=J('initial')['starting_RNG_sha256'];o=J('order')
key=h(json.dumps(o['batch_content_sha256_by_step'],separators=(',',':')).encode());pairs={}
for arm in ('R_D','S_D','K_D'):
 k=arm+'_freeze';a=J(k);rr=a['results'];rh=q['revision']['paired_'+arm+'_request_sha256']
 assert a['status']=='PASS_FORMAL_NCP_'+arm+'_POST_TRAINING_FREEZE' and a['request_sha256']==rh
 p=clean(root/('NCP_'+arm+'_FC780_execution_request_v1.json'));v=p.read_bytes();assert h(v)==rh;r=json.loads(v)
 for k2 in ('fold','mother_seed','refinement_seed','checkpoint','identity','resources','lambda_band','lambda_NCP','D_source_order_sha256'):assert r[k2]==q[k2]
 for k2,x in r['bindings'].items():
  if k2!='worker':assert q['bindings'][k2]==x
 assert q['counts']==dict(r['counts'],autograd_grad=10) and rr['outputs']['counts']==r['counts']
 assert rr['initial_and_rng']['starting_rng_sha256']==rng and rr['order_and_counts']['batch_content_keys_sha256']==key and rr['order_and_counts']['steps']==780
 if arm=='S_D':assert rr['R_D_pair']['R_D_request_sha256']==q['revision']['paired_R_D_request_sha256']
 if arm=='K_D':
  for prior_arm in ('R_D','S_D'):
   assert rr[prior_arm+'_pair']['prior_request_sha256']==q['revision']['paired_'+prior_arm+'_request_sha256']
 pairs[arm]=q['bindings'][k]['sha256']
print(json.dumps(dict(status='PASS_TD_PAIRING_CONTRACT',pair_sha256=pairs,starting_rng_sha256=rng,batch_content_keys_sha256=key,paired_steps=780)))
'''


def render(code):
    compile(code,'<read-only-audit>','exec')
    blob=base64.b85encode(zlib.compress(code.encode(),9)).decode()
    cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c',f'import base64,zlib;exec(zlib.decompress(base64.b85decode({blob!r})))'])
    assert len(cmd.encode())<=2048,len(cmd.encode())
    return cmd


calls=[(label,code,render(code),status) for label,code,status in (
    ('exact_twenty_three_file_tree',tree,'PASS_EXACT_D_TREE'),
    ('reused_asset_rehash',reuse,'PASS_REUSED_1346'),
    ('reference_order_handoff',contract,'PASS_D_REFERENCE_ORDER_AND_HANDOFF'),
    ('R_D_S_D_K_D_pairing_contract',pair_check,'PASS_TD_PAIRING_CONTRACT'))]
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
r=results['exact_twenty_three_file_tree']
assert r['request_sha256']==RQ and r['directory']['path']==root
expected_tree=[dict(member=n,target=r['path'],bytes=r['bytes'],sha256=r['sha256'],uid=1000,mode='0644')
               for n,r in sorted((prior_bindings|bindings).items())]
assert r['files']==expected_tree
assert r['absent_execution_paths']==q['control_paths'][1:]+[q['output']]
reused=results['reused_asset_rehash']
expected=sha(json.dumps(sorted((r['path'],r['bytes'],r['sha256']) for r in q['reused_assets']),separators=(',',':')).encode())
assert reused['index_sha256']==expected and reused['verified']==1346
co=results['reference_order_handoff']
rd_local=BASE.parent/'r_d_preparation_v1/payload_v1/NCP_D_shared_order_with_content_keys_v1.json'
local_order=json.loads(exact(dict(q['bindings']['order'],path=str(rd_local))))
assert co['keys_sha256']==sha(json.dumps(local_order['batch_content_sha256_by_step'],separators=(',',':')).encode())
assert co['mother_sha256']==q['checkpoint']['sha256'] and co['C_cleanup']==q['bindings']['C_cleanup_receipt']['sha256']
assert co['source_order_sha256']==q['D_source_order_sha256']
paired=results['R_D_S_D_K_D_pairing_contract']
assert paired['pair_sha256']=={a:p3[a+'_freeze']['sha256'] for a in ('R_D','S_D','K_D')}
assert paired['batch_content_keys_sha256']==co['keys_sha256']
receipt=dict(status='PASS_FORMAL_NCP_T_D_POST_INSTALLATION_FREEZE',mapping_sha256=MP,request_sha256=RQ,
    exact_installed_files=23,new_files=3,new_directories=0,results=results,
    fresh_prelaunch_resource_and_asset_revalidation_required=True,training_execution_authorized=False,
    remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0)
put(OUT/'formal_post_installation_freeze_receipt_v1.json',receipt)
print(receipt['status'])
