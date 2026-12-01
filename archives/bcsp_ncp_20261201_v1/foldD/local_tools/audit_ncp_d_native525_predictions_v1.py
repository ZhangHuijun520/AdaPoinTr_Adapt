"""Independently freeze the finished Fold D Native525 outputs, read-only."""
import ast
import base64
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import zlib

BASE=Path(__file__).resolve().parents[1]/(
    'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/d_native525_preparation_v1'
)
OUT=BASE/'post_prediction_freeze_audit_v1'
HASH='09dc894592b2fd1762cfbb9cae251e4c7ca0057a3537029bc5f5957feebc0d2e'
COMMON='''
import hashlib as H,json,os,socket
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-o1g2ql-0',1000)
def h(b):return H.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents));return p
def raw(p):
 p=clean(p);assert p.is_file();return p.read_bytes()
def J(p):return json.loads(raw(p))
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_D_native525_20261201_v1/NCP_NRSKT_D_native525_execution_request_v1.json')
b=raw(p);qh=h(b);assert qh=='REQUEST_HASH';q=json.loads(b);o=clean(q['output'])
def bound(k):
 r=q['bindings'][k];b=raw(r['path']);assert len(b)==r['bytes'] and h(b)==r['sha256'];return json.loads(b)
'''.replace('REQUEST_HASH',HASH)

ARCHIVE='''
import subprocess
pane=subprocess.check_output(['tmux','list-panes','-t','=ncp_D_Native525_o1g2ql_v1','-F','#{pane_dead} #{pane_dead_status}'],timeout=8).decode().strip()
assert pane=='1 0',pane
assert not os.path.lexists(o/'failure.json')
c=J(o/'completion.json');assert c['status']=='PREDICTIONS_ARCHIVED_AWAITING_FREEZE_AUDIT' and c['counts']==q['counts'] and c['request_sha256']==qh
a=c['archive'];assert a['name']=='NCP_NRSKT_D_native525.tar.gz' and a['member_listing']=='archive_members.json' and a['members']==530
rows=[]
for name,n,d in [(a['name'],a['bytes'],a['sha256']),(a['member_listing'],None,a['member_listing_sha256'])]:
 b=raw(o/name);assert h(b)==d and (n is None or len(b)==n)
 side=raw(o/(name+'.sha256'));assert side.decode().split()==[d,name]
 rows.extend([dict(name=name,bytes=len(b),sha256=d),dict(name=name+'.sha256',bytes=len(side),sha256=h(side))])
files=[raw(v) for v in q['control_paths']]
a1,r=map(json.loads,files[1:]);ctrl=list(map(h,files))
assert a1['request_sha256']==r['request_sha256']==qh and a1['explicit_user_authorization'] is True and r['authorization_sha256']==ctrl[1]
print(json.dumps(dict(exit_code=0,download_files=rows,controls_sha256=ctrl,completion_sha256=h(raw(o/'completion.json')),seconds=c['seconds'],counts=c['counts'])))
'''
MEMBERS='''
import tarfile
c=J(o/'completion.json')['archive'];manifest=raw(o/'manifest.jsonl')
rows=[json.loads(x) for x in manifest.splitlines()];assert len(rows)==525
pred={r['member']:r for r in rows};assert len(pred)==525
listed=raw(o/'archive_members.json');assert h(listed)==c['member_listing_sha256']
lst=json.loads(listed);exp={r['name']:r for r in lst}
evidence={'started.json','events.jsonl','manifest.jsonl','inference_complete.json','resources.jsonl'}
assert len(lst)==len(exp)==530 and set(exp)==set(pred)|evidence
for n,r in pred.items():
 p=Path(n);assert len(p.parts)==2 and p.parts[0]=='predictions' and p.suffix=='.npz'
 assert (r['bytes'],r['sha256'])==(exp[n]['bytes'],exp[n]['sha256'])
assert {str(p.relative_to(o)) for p in (o/'predictions').iterdir()}==set(pred)
seen=set()
with tarfile.open(clean(o/c['name']),'r:gz') as t:
 for m in t:
  assert m.isreg() and m.name in exp and m.name not in seen
  seen.add(m.name);r=exp[m.name];a=t.extractfile(m).read();b=raw(o/m.name)
  assert m.size==len(a)==len(b)==r['bytes'] and h(a)==h(b)==r['sha256']
assert seen==set(exp)
print(json.dumps(dict(members=len(seen),predictions=len(pred),listing_sha256=h(listed),manifest_sha256=h(manifest),evidence_sha256={k:exp[k]['sha256'] for k in evidence})))
'''
PAIR='''
s=bound('scope');arms=list('NRSKT');ids=s['case_ids'];assert s['arms']==q['arms']==arms and len(ids)==len(set(ids))==105
manifest=raw(o/'manifest.jsonl');events=raw(o/'events.jsonl')
m=[json.loads(x) for x in manifest.splitlines()];e=[json.loads(x) for x in events.splitlines()]
expected=[dict(index=i*105+j+1,arm=a,case_id=c) for i,a in enumerate(arms) for j,c in enumerate(ids)]
assert len(m)==len(e)==len(expected)==525 and expected==s['schedule']
inputs={r['case_id']:r for r in s['inputs']};assert len(inputs)==105 and set(inputs)==set(ids)
for v,r,x in zip(expected,m,e):
 c=v['case_id'];a=v['arm'];u=inputs[c]
 assert x==dict(v,event='forward_claim',counts=dict(forward=v['index']))
 assert all(r[k]==v[k] for k in v) and r['fold']=='D'
 assert r['member']=='predictions/'+a+'_D__'+c+'.npz'
 assert all(r[k]==u[k] for k in ('source_id','normalization','partial_array_sha256')) and r['input_sha256']==u['input']['sha256']
 assert r['checkpoint_sha256']==s['checkpoints'][a]['sha256'] and r['donor_seed']==s['donor_seed']
 assert r['refinement_seed']==(None if a=='N' else s['refinement_seed'])
 assert (r['FC_input_shape'],r['FC_calls'],r['SSM_calls'],r['MultiheadAttention_calls'])==([1,256,384],1,36,0)
h_same=sum(len({m[i*105+j]['FC_input_sha256'] for i in range(5)})==1 for j in range(105))
print(json.dumps(dict(arms=arms,cases=105,sources=len({r['source_id'] for r in m}),paired=525,claims=525,common_FC_input_cases=h_same,manifest_sha256=h(manifest),events_sha256=h(events))))
'''
STATE='''
s=bound('scope');a=raw(o/'inference_complete.json');v=json.loads(a)
start=J(o/'started.json');c=J(o/'completion.json')
assert start['request_sha256']==v['request_sha256']==c['request_sha256']==qh
assert start['counts']==v['counts']==c['counts']==q['counts'] and v['paired_cases']==105
assert v['status']=='NCP_NATIVE525_COMPLETE' and [r['arm'] for r in v['states']]==q['arms']
rows=[]
for r in v['states']:
 b=r['before'];assert b==r['after'] and r['forwards']==105
 assert set(b)=={'state','buffers','modes','requires_grad','rng'} and all(not x for x in b['modes'].values()) and all(not x for x in b['requires_grad'].values())
 d=h(json.dumps(b['state'],sort_keys=True,separators=(',',':')).encode())
 assert d==s['full_state_map_sha256'][r['arm']] and len(b['rng'])==64
 rows.append(dict(arm=r['arm'],forwards=105,state_map_sha256=d,rng_sha256=b['rng'],before_after_match=True))
z=raw(o/'resources.jsonl');r=[json.loads(l) for l in z.splitlines()];lim=q['resources']
assert r and all(x['seconds']<=lim['wall_seconds'] and x['rss_bytes']<=lim['rss_bytes'] and x['used_MiB']<=lim['device_used_MiB'] and x['disk_free_bytes']>=lim['minimum_disk_bytes'] and x['output_bytes']<=lim['output_bytes'] for x in r)
peaks=[x['torch_peak_allocated_bytes'] for x in r if x['torch_peak_allocated_bytes'] is not None]
assert len(peaks)==525 and max(peaks)<=lim['torch_peak_bytes']
print(json.dumps(dict(state_rng=rows,inference_sha256=h(a),resources_sha256=h(z),resource_samples=len(r),peak_bytes=max(peaks))))
'''


def main():
    launch=json.loads((BASE/'prediction_execution_attempt_v1'/'single_launch_receipt.json').read_bytes())
    assert launch['request_sha256']==HASH
    commands={}
    for name,body in [('archive',ARCHIVE),('members',MEMBERS),('case_pairing',PAIR),('state_rng',STATE)]:
        source=COMMON+body
        ast.parse(source)
        packed=base64.b85encode(zlib.compress(source.encode(),9)).decode()
        cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c',
                         'import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(packed)+')))'])
        assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
        commands[name]=(source,cmd)
    if '--static-only' in sys.argv:
        print({n:len(cmd.encode()) for n,(_,cmd) in commands.items()})
        return
    OUT.mkdir(exist_ok=False)
    results={}
    for name,(source,cmd) in commands.items():
        (OUT/(name+'.py')).write_text(source,encoding='utf-8')
        call=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000',
                            'exec','--timeout','45','--',cmd],capture_output=True,timeout=55)
        (OUT/(name+'_stdout.bin')).write_bytes(call.stdout)
        (OUT/(name+'_stderr.bin')).write_bytes(call.stderr)
        if call.returncode:
            raise RuntimeError(name+': '+call.stdout.decode(errors='replace')+call.stderr.decode(errors='replace'))
        results[name]=json.loads(next(l for l in call.stdout.decode().splitlines() if l.startswith('{')))
    a,m,p,s=(results[k] for k in commands)
    assert a['controls_sha256']==[HASH,launch['authorization_sha256'],launch['runtime_sha256']]
    assert a['download_files'][2]['sha256']==m['listing_sha256']
    assert m['manifest_sha256']==p['manifest_sha256']
    assert p['events_sha256']==m['evidence_sha256']['events.jsonl']
    assert s['inference_sha256']==m['evidence_sha256']['inference_complete.json']
    assert s['resources_sha256']==m['evidence_sha256']['resources.jsonl']
    assert p['sources']==21
    receipt=dict(status='PASS_FORMAL_NCP_D_NATIVE525_POST_PREDICTION_FREEZE',request_sha256=HASH,
                 output=launch['output'],results=results,remote_writes=0,forward_calls_during_audit=0)
    with (OUT/'formal_post_prediction_freeze_receipt_v1.json').open('x',encoding='utf-8') as f:
        json.dump(receipt,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=receipt['status'],download_files=a['download_files'],
                          members=m['members'],cases=p['cases'],paired=p['paired'],
                          common_FC_input_cases=p['common_FC_input_cases'],
                          state_rng_arms=len(s['state_rng']),counts=a['counts'])))


if __name__=='__main__':
    main()
