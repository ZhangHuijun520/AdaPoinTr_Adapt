"""Independent read-only audit of the completed NCP R_D run."""
import ast
import base64
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ('outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/'
               'r_d_preparation_v1')
OUT = BASE / 'post_training_freeze_audit_v1'
HASH = 'f1a35c12accf368d115eba685ca7866f389e6bf720ae76c07ed2728f5f62ffad'
COMMON = '''
import hashlib as H,json,os,socket
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def sha(b):return H.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents));return p
def read(p):
 p=clean(p);assert p.is_file();return p.read_bytes()
def J(p):return json.loads(read(p))
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_D_FC780_o1g2ql_20261201_v1/NCP_R_D_FC780_execution_request_v1.json')
b=read(p);assert sha(b)=='REQUEST_HASH';q=json.loads(b);o=clean(q['output'])
def bound(k):
 r=q['bindings'][k];b=read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'];return b
'''.replace('REQUEST_HASH', HASH)

FILES = '''
import subprocess
pane=subprocess.check_output(['tmux','list-panes','-t','=ncp_R_D_FC780_o1g2ql_v1','-F','#{pane_dead} #{pane_dead_status}'],timeout=8).decode().strip();assert pane=='1 0',pane
names=['ckpt-last.pth','completion.json','events.jsonl','initial-FC-state.pth']
dirs=['HF_HOME','MPLCONFIGDIR','TMPDIR','TRITON_CACHE_DIR','XDG_CACHE_HOME']
assert sorted(x.name for x in o.iterdir())==sorted(names+dirs)
assert all(clean(o/d).is_dir() and not list((o/d).iterdir()) for d in dirs)
def digest(p):
 p=clean(p);s=p.stat();assert p.is_file() and s.st_size<2**31
 h=H.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 t=p.stat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns)
 return dict(file=p.name,bytes=s.st_size,sha256=h.hexdigest())
rows={n:digest(o/n) for n in names}
c=J(o/'completion.json');assert c['request_sha256']==sha(b) and c['checkpoint']==rows['ckpt-last.pth']
e=[json.loads(x) for x in read(o/'events.jsonl').splitlines()]
initial=[x['record'] for x in e if x['event']=='initial_checkpoint'];assert initial==[rows['initial-FC-state.pth']]
assert c['status']=='FC780_TRAINING_COMPLETE_AWAITING_FORMAL_FREEZE_AUDIT'
ctl=[digest(p) for p in q['control_paths']]
a,t=map(J,q['control_paths'][1:]);assert a['explicit_user_authorization'] is True and a['request_sha256']==sha(b)
assert t['authorization_sha256']==ctl[1]['sha256'] and t['request_sha256']==sha(b)
print(json.dumps(dict(files=rows,controls=ctl,empty_directories=dirs,exit_code=0,seconds=c['seconds'],counts=c['counts'])))
'''

ORDER = '''
from collections import Counter
order=json.loads(bound('order'));m=json.loads(bound('manifest'))['folds']['D'];c=J(o/'completion.json')
assert order['fold']=='D' and order['canonical_case_ids']==m['canonical_ids'] and len(order['steps'])==780
raw=read(o/'events.jsonl');events=[json.loads(x) for x in raw.splitlines()]
def E(name):return [x for x in events if x['event']==name]
assert not any(x['event'] in ('failure','training_failure','failure_state') for x in events)
keys=[];steps=E('step_complete');assert len(steps)==780
kinds=('FC_forward','loss','backward','optimizer_step')
calls=E('call');assert len(calls)==3120
seen=Counter()
for i,(s,e) in enumerate(zip(order['steps'],steps),1):
 r=e['record'];assert r['step']==s['step']==i and all(r[k]==s[k] for k in ('epoch','batch_index','case_ids'))
 assert e['arm']=='R' and len(s['case_ids'])==8
 for kind,x in zip(kinds,calls[4*(i-1):4*i]):
  seen[kind]+=1;assert x['phase']=='step_'+str(i) and x['kind']==kind and all(x['counts'][k]==seen[k] for k in kinds)
  assert x['counts']['exposures']==8*(i-1) and x['counts']['dropped_positions']==3*((i-1)//39)
 assert all(r['counts'][k]==i for k in kinds) and r['counts']['exposures']==8*i and r['counts']['dropped_positions']==3*((i-1)//39)
 v=[]
 for cid in s['case_ids']:
  t=m['cases'][cid];h=t['array_hashes']
  assert (t['case_id'],t['fold'],t['role'])==(cid,'D','train')
  v.append(dict(case_id=cid,source_id=t['source_id'],cache=t['cache_sha256'],H=h['H'],Q=h['Q'],G=t['target_sha256'],labels=h['labels']))
 keys.append(sha(json.dumps(v,sort_keys=True,separators=(',',':')).encode()))
assert keys==order['batch_content_sha256_by_step']
ep=E('epoch_complete');assert len(ep)==20 and [x['drops'] for x in ep]==order['drops']
assert [x['counts']['dropped_positions'] for x in ep]==list(range(3,61,3))
done=E('training_complete');assert len(done)==1 and done[0]['counts']==c['counts']==q['counts']==ep[-1]['counts']
assert done[0]['checkpoint']==c['checkpoint']
f=E('formal630_binding');assert len(f)==1 and f[0]['all780_content_keys_verified'] and f[0]['initial_rng_sha256']==q['bindings']['initial_rng']['sha256']
print(json.dumps(dict(events_sha256=sha(raw),steps=len(steps),calls=dict(seen),epochs=len(ep),counts=c['counts'],batch_content_keys_sha256=sha(json.dumps(keys,separators=(',',':')).encode()))))
'''

STATE = '''
import io,pickle,sys
sys.path.insert(0,q['parent']['site_packages'])
import numpy as np
import torch
def load(b):return torch.load(io.BytesIO(b),map_location='cpu',weights_only=True)
f=load(bound('initial_rng'));raw=read(o/'initial-FC-state.pth');s=load(raw)
j=json.loads(bound('initial'));c=J(o/'completion.json')
fp=j['model_fingerprint_before_FC_unfreeze'];assert f['fingerprint']==s['fingerprint']==c['before']==fp
assert s['request_sha256']=='REQUEST_HASH' and s['mother']==f['mother']==q['checkpoint']
assert s['optimizer']['state']==f['optimizer']['state']=={}
assert s['FC'].keys()==f['FC'].keys() and len(s['FC'])==4
for k,t in s['FC'].items():
 assert torch.equal(t,f['FC'][k]) and sha(t.contiguous().numpy().tobytes())==fp['state'][k]
for k in ('python_RNG','numpy_RNG'):assert s[k]==f[k]
assert torch.equal(s['torch_CPU_RNG'],f['torch_CPU_RNG'])
aft=c['after']['state'];old=fp['state'];assert set(aft)==set(old)
changed={k for k in old if old[k]!=aft[k]}
assert changed=={k for k,v in c['FC_changed'].items() if v} and changed and changed<=set(s['FC'])
a=s['torch_CUDA_RNG'];g=f['torch_CUDA_RNG'];assert len(a)==len(g)==1 and torch.equal(a[0],g[0])
n=s['numpy_RNG'];rng=[s['python_RNG'],(n['algorithm'],np.array(n['keys'],dtype=np.uint32),n['position'],n['has_gauss'],n['cached_gaussian']),s['torch_CPU_RNG'].numpy(),a[0].numpy()]
digest=sha(pickle.dumps(rng,protocol=4));assert digest==j['starting_RNG_sha256']==fp['rng']
assert not torch.cuda.is_initialized()
print(json.dumps(dict(initial_sha256=sha(raw),initial_FC_keys=sorted(s['FC']),starting_rng_sha256=digest,RNG_values_match_frozen=True,empty_optimizer_state=True,changed_FC_tensors=sorted(changed),frozen_non_FC_tensors=len(old)-len(s['FC']),CUDA_initialized=False)))
'''.replace('REQUEST_HASH', HASH)


def main():
    local = BASE/'NCP_R_D_FC780_execution_request_v1.json'
    assert hashlib.sha256(local.read_bytes()).hexdigest() == HASH
    q = json.loads(local.read_bytes())
    assert (q['arm'], q['fold'], q['mother_seed'], q['counts']['optimizer_step']) == ('R','D',2026112102,780)
    launch_path = BASE/'training_execution_attempt_v1'/'single_launch_receipt.json'
    launch_raw = launch_path.read_bytes()
    launch = json.loads(launch_raw)
    assert hashlib.sha256(launch_raw).hexdigest()=='2b5fba07b71331c4675b437612a6a116b74171b8d150e3132aa41222ab96bf29'
    assert launch['request_sha256'] == HASH and launch['status']=='SINGLE_R_D_FC780_LAUNCH_SUBMITTED'
    inherited=q['evidence']['D_original_order']
    original=Path(inherited['path']).read_bytes()
    assert len(original)==inherited['bytes'] and hashlib.sha256(original).hexdigest()==inherited['sha256']
    final_order=(BASE/'payload_v1/NCP_D_shared_order_with_content_keys_v1.json').read_bytes()
    assert hashlib.sha256(final_order).hexdigest()==q['bindings']['order']['sha256']
    order=json.loads(final_order)
    assert order['source_order_sha256']==q['D_source_order_sha256']==inherited['sha256']
    assert all(order[k]==v for k,v in json.loads(original).items())
    key_hash=hashlib.sha256(json.dumps(order['batch_content_sha256_by_step'],separators=(',',':')).encode()).hexdigest()
    commands = {}
    for name, body in [('outputs', FILES), ('order_and_counts', ORDER), ('initial_and_rng', STATE)]:
        source = COMMON + body
        ast.parse(source)
        blob = base64.b85encode(zlib.compress(source.encode(), 9)).decode()
        executable = json.loads(local.read_bytes())['identity']['python_realpath'] if name == 'initial_and_rng' else '/usr/bin/python3'
        command = shlex.join([executable, '-I', '-S', '-B', '-c',
                              'import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))'])
        assert len(command.encode()) <= 2048, (name, len(command.encode()))
        commands[name] = (source,command)
    if '--static-only' in sys.argv:
        print({k:len(v[1].encode()) for k,v in commands.items()})
        return
    OUT.mkdir(exist_ok=False)
    results = {}
    for name,(source,command) in commands.items():
        (OUT/(name+'.py')).write_text(source,encoding='utf-8')
        call = subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000',
                               'exec','--timeout','45','--',command],capture_output=True,timeout=55)
        (OUT/(name+'_stdout.bin')).write_bytes(call.stdout)
        (OUT/(name+'_stderr.bin')).write_bytes(call.stderr)
        if call.returncode:
            raise RuntimeError(call.stdout.decode(errors='replace') + call.stderr.decode(errors='replace'))
        results[name] = json.loads(next(line for line in call.stdout.decode().splitlines() if line.startswith('{')))
    files, ledger, initial = (results[k] for k in commands)
    assert [r['sha256'] for r in files['controls']] == [HASH, launch['authorization_sha256'],launch['runtime_sha256']]
    assert files['files']['initial-FC-state.pth']['sha256'] == initial['initial_sha256']
    assert files['files']['events.jsonl']['sha256'] == ledger['events_sha256']
    assert files['counts'] == ledger['counts'] == q['counts']
    assert ledger['batch_content_keys_sha256']==key_hash
    for name, value in files['files'].items():
        value['path']=q['output']+'/'+name
    report = dict(status='PASS_FORMAL_NCP_R_D_POST_TRAINING_FREEZE',request_sha256=HASH,
                  source_order_sha256=inherited['sha256'],remote_writes=0,forward_calls_during_audit=0,results=results)
    (OUT/'formal_post_training_freeze_receipt_v1.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
