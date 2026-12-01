"""Independent read-only freeze audit for the installed D Native525 request."""
import ast
import base64
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import zlib

BASE = Path(__file__).resolve().parents[1] / (
    'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/d_native525_preparation_v1'
)
OUT = BASE/'post_installation_freeze_audit_v1'
MAP = BASE/'transport_o1g2ql_v1/NCP_NRSKT_D_native525_o1g2ql_install_mapping_v1.json'
MAP_HASH = '151848f15090f25c2ed69999071b64c916ebdd2fd74ff77e8dc1485952a3ff19'
REQUEST_HASH = '09dc894592b2fd1762cfbb9cae251e4c7ca0057a3537029bc5f5957feebc0d2e'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def save(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value,stream,indent=2,allow_nan=False)


def main():
    mapped = MAP.read_bytes()
    assert sha(mapped)==MAP_HASH
    m = json.loads(mapped)
    assert m['request_sha256']==REQUEST_HASH and not m['install_policy']['overwrite']
    request = Path(m['evidence']['request']['path']).read_bytes()
    assert sha(request)==REQUEST_HASH
    q = json.loads(request)
    assert q['reused_assets']==m['reused_assets'] and len(q['reused_assets'])==176
    assert m['directories_to_create']==[q['install_root']]
    common = f'''
import hashlib as H,json,os,socket,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid())==({q['identity']['hostname']!r},{q['identity']['uid']!r})
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
def h(b):return H.sha256(b).hexdigest()
p=clean({q['control_paths'][0]!r});b=p.read_bytes();assert h(b)=={REQUEST_HASH!r};q=json.loads(b)
def exact(r):
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'],str(p)
 d=H.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):d.update(b)
 t=p.stat();assert d.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns),str(p)
 return p
'''
    tree = '''
root=clean(q['install_root']);st=root.stat();assert root.is_dir() and st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o755
rows=[q['bindings'][k] for k in ('worker','scope','matrix')]+[dict(path=str(p),bytes=len(b),sha256=h(b))]
names={Path(r['path']).name for r in rows};assert len(names)==4 and names=={x.name for x in root.iterdir()}
for r in rows:
 f=exact(r);s=f.stat();assert f.parent==root and s.st_uid==1000 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644
absent=q['control_paths'][1:]+[q['output']]
for p in absent:assert not os.path.lexists(clean(p)),p
assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized']
print(json.dumps(dict(files=rows,root=str(root),members=sorted(names),absent=absent,root_mode='0755',file_mode='0644')))
'''
    assets = '''
rr=q['reused_assets'];assert len(rr)==len({r['path'] for r in rr})==176
for r in rr:exact(r)
print(json.dumps(dict(verified_assets=len(rr),total_bytes=sum(r['bytes'] for r in rr))))
'''
    contract = '''
def load(r):
 b=exact(r).read_bytes();assert h(b)==r['sha256'];return json.loads(b)
s=load(q['bindings']['scope']);m=load(q['bindings']['matrix']);fold=load(q['parent']['fold'])['folds']['D']
ids=fold['dev_case_ids'];assert len(ids)==len(set(ids))==105 and len(fold['dev_sources'])==21
assert not set(ids)&set(fold['train_case_ids']) and not set(fold['dev_sources'])&set(fold['train_sources'])
a=list('NRSKT');assert q['arms']==s['arms']==a and s['case_ids']==ids and q['fold']==s['fold']=='D'
assert q['counts']==s['counts'] and q['counts']['forward']==525 and all(v==0 for k,v in q['counts'].items() if k!='forward')
assert s['schedule']==[dict(index=i*105+j+1,arm=x,case_id=c) for i,x in enumerate(a) for j,c in enumerate(ids)]
assert m['status']=='NCP_FOLD_D_RS_KT_TRAINING_FREEZE_PASS' and set(m['arms'])==set('RSKT')
assert m['counts']['optimizer_step']==3120 and not m['prediction_authorized']
r={x['path']:x for x in q['reused_assets']}
for x in [*(e['input'] for e in s['inputs']),*s['checkpoints'].values()]:assert r[x['path']]==x
assert [e['case_id'] for e in s['inputs']]==ids
for arm,x in m['arms'].items():
 assert x['checkpoint']==s['checkpoints'][arm] and x['counts']==s['training_counts'][arm]
 assert x['request_sha256']==s['training_request_sha256'][arm] and x['final_state_map_sha256']==s['full_state_map_sha256'][arm]
print(json.dumps(dict(cases=105,sources=21,arms=a,forward=525,checkpoints=s['checkpoints'])))
'''
    commands = {}
    for name, body in [('tree',tree),('reused_assets',assets),('contract',contract)]:
        source = common+body
        ast.parse(source)
        packed = base64.b85encode(zlib.compress(source.encode(),9)).decode()
        cmd = shlex.join(['/usr/bin/python3','-I','-S','-B','-c',
                          'import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(packed)+')))'])
        assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
        commands[name]=(source,cmd)
    if '--static-only' in sys.argv:
        print({name:len(cmd.encode()) for name,(_,cmd) in commands.items()})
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
            raise RuntimeError(call.stdout.decode(errors='replace')+call.stderr.decode(errors='replace'))
        results[name]=json.loads(next(line for line in call.stdout.decode().splitlines() if line.startswith('{')))
    found=results['tree']
    assert found['root']==m['install_root'] and found['members']==m['expected_root_members_after_install']
    assert {r['path']:(r['bytes'],r['sha256']) for r in found['files']}=={
        r['target']:(r['bytes'],r['sha256']) for r in m['files']}
    assert found['absent']==q['control_paths'][1:]+[q['output']]
    assert set(m['paths_must_remain_absent']) == {
        found['root'], *found['absent'], *(r['path'] for r in found['files'])
    }
    assert results['reused_assets']['verified_assets']==m['reused_asset_count']
    evidence=m['evidence']['CPU']
    cpu=Path(evidence['path']).read_bytes()
    assert len(cpu)==evidence['bytes'] and sha(cpu)==evidence['sha256']
    worker=Path(q['bindings']['worker']['path']).name
    tested=[r for r in json.loads(cpu)['sources'] if Path(r['path']).name==worker]
    assert len(tested)==1 and tested[0]['sha256']==q['bindings']['worker']['sha256']
    save(OUT/'formal_post_installation_freeze_receipt_v1.json',
         dict(status='PASS_FORMAL_NCP_D_NATIVE525_POST_INSTALLATION_FREEZE',
              request_sha256=REQUEST_HASH,mapping_sha256=MAP_HASH,results=results,
              remote_writes=0,forward_calls=0,prediction_authorized=False))
    print(json.dumps(dict(status='PASS_FORMAL_NCP_D_NATIVE525_POST_INSTALLATION_FREEZE',
                          files=4,reused_assets=176,absent_paths=len(found['absent']),
                          request_sha256=REQUEST_HASH)))


if __name__=='__main__':
    main()
