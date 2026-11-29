"""One separately authorized first-two zero-update attempt. No retry/resume."""
from pathlib import Path
import ast
import base64
import hashlib
import json
import shlex
import subprocess
import sys
import time
import zlib

D=Path(__file__).resolve().parent
E=D/'native6_execution_attempt_v1'
H='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0'
WSL=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']
sha=lambda b:hashlib.sha256(b).hexdigest()
def put(name,obj):
    with (E/name).open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False)

def render(q,code):
    compile(code,'<LGCS-authorized-once>','exec')
    blob=base64.b85encode(zlib.compress(code.encode(),9)).decode()
    expr='exec(__import__("zlib").decompress(__import__("base64").b85decode("'+blob+'")))'
    assert "'" not in expr
    cmd=q['identity']['python_realpath']+" -I -S -B -c '"+expr+"'"
    assert len(cmd.encode())<=2048,len(cmd.encode())
    assert shlex.split(cmd)[-1]==expr and zlib.decompress(base64.b85decode(blob))==code.encode()
    return cmd

def main():
    qp=D/'final_freeze_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json'
    assert sha(qp.read_bytes())==H;q=json.loads(qp.read_bytes())
    audit=json.loads((D/'post_installation_freeze_audit_v1/formal_post_installation_freeze_receipt_v1.json').read_bytes())
    assert audit['status']=='FORMAL_READONLY_POST_INSTALLATION_FREEZE_AUDIT_PASS' and audit['request_sha256']==H
    assert q['counts']==dict(complete_forward=6,loss=0,backward=0,optimizer_step=0)
    prefix="import os,socket,sys,json,hashlib\nfrom pathlib import Path\nassert (socket.gethostname(),os.getuid())=="+repr((q['identity']['hostname'],1000))+"\np=Path("+repr(q['controls']['request'])+");b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=="+repr(H)+"\nq=json.loads(b)\n"
    calls=[]
    for start in range(0,69,8):
        code=prefix+'''rows=q['reused_assets']+q['payload_assets']+[dict(path=str(p),bytes=len(b),sha256=HASH)]
assert len(rows)==68
rows=rows[START:STOP]
for r in rows:
 p=Path(r['path']);assert p.resolve(strict=True)==p and not any(x.is_symlink() for x in (p,*p.parents))
 a=p.stat();h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 z=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
 assert z.st_size==r['bytes'] and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=len(rows))))
'''
        code=code.replace('HASH',repr(H)).replace('START',str(start)).replace('STOP',str(start+8))
        calls.append(dict(name='assets_'+str(start//8+1).zfill(2),source=code,command=render(q,code),expected=dict(verified=len((q['reused_assets']+q['payload_assets']+[{}])[start:start+8]))))
    code=prefix+'''from datetime import datetime
import time
i=q['identity'];assert (str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['python_realpath'],i['python_version'])
r=q['parent']['p2_support'];p=Path(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
scope=dict(__name__='lgcs_start_resource');exec(compile(b,str(p),'exec'),scope)
root=scope['clean'](q['install_root']);entries=list(root.rglob('*'));assert len(entries)==12
expected={r['path'] for r in q['payload_assets']}|{q['controls']['request'],str(root/'raw')}
assert {str(p) for p in entries}==expected and all(not p.is_symlink() for p in entries)
for name in [q['output'],q['launcher_evidence_root'],q['controls']['authorization'],q['controls']['runtime']]:
 p=scope['clean'](name);assert not os.path.lexists(p)
for name in (q['output'],q['launcher_evidence_root']):
 p=Path(name).parent;assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
assert time.time()+q['resources']['wall_seconds']<=datetime.fromisoformat(q['deadline']).timestamp()
print(json.dumps(dict(resources=scope['resources'](dict(identity=i,resources=q['resources']),Path(q['output']),initial=True),targets_absent=True)))
'''
    startup=render(q,code)
    auth=dict(schema='lgcs-p0-authorization-v1',request_sha256=H,explicit_user_authorization=True,user_authorization_text='用户本次单独授权紧接前条完整请求SHA256='+H+'对应的唯一一次两例、最多6次完整Native forward、0loss/0backward/0optimizer step试点；重验启动条件，失败即停、不自动重试、不resume。')
    ab=(json.dumps(auth,ensure_ascii=False,indent=2)+'\n').encode();ah=sha(ab)
    runtime=dict(schema='lgcs-p0-runtime-v1',request_sha256=H,authorization_sha256=ah)
    rb=(json.dumps(runtime,ensure_ascii=False,indent=2)+'\n').encode();rh=sha(rb)
    pairs=[(q['controls']['authorization'],base64.b64encode(ab).decode(),ah),(q['controls']['runtime'],base64.b64encode(rb).decode(),rh)]
    code=prefix+'''import base64
pairs=PAIRS
for name,blob,h in pairs:
 p=Path(name);assert p.parent.resolve(strict=True)==p.parent and not os.path.lexists(p) and not any(x.is_symlink() for x in (p,*p.parents))
for name,blob,h in pairs:
 p=Path(name);b=base64.b64decode(blob);assert hashlib.sha256(b).hexdigest()==h
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h
print(json.dumps(dict(materialized=2)))
'''.replace('PAIRS',repr(pairs))
    materialize=render(q,code)
    argv=[q['identity']['python_realpath'],'-I','-S','-B',q['bindings']['launcher']['path']]
    for k,v in [('request',q['controls']['request']),('request-sha256',H),('authorization',q['controls']['authorization']),('authorization-sha256',ah),('runtime',q['controls']['runtime']),('runtime-sha256',rh)]:argv+=['--'+k,v]
    execution=shlex.join(['env','CUDA_VISIBLE_DEVICES='+q['identity']['gpu_uuid']]+argv)
    assert len(execution.encode())<=2048
    if sys.argv[1:]==['--render-only']:
        print(json.dumps(dict(status='STATIC_RENDER_PASS_NO_REMOTE_CALLS',asset_calls=len(calls),startup_bytes=len(startup.encode()),materialization_bytes=len(materialize.encode()),execution_bytes=len(execution.encode()),assets=68)));return
    E.mkdir(exist_ok=False)
    put('authorization_context_v1.json',dict(request_sha256=H,user_message='下一步单独授权完整请求SHA256',reference='Immediately preceding assistant supplied this full hash and exact two-case6-forward zero-update scope.',counts=q['counts'],automatic_retry=False))
    for name,b in [('authorization.json',ab),('runtime.json',rb)]:
        with (E/name).open('xb') as f:f.write(b)
    def call(cmd,name,timeout=25):
        put(name+'_dispatch.json',dict(command_bytes=len(cmd.encode()),command_sha256=sha(cmd.encode()),timeout=timeout))
        r=subprocess.run(WSL+['exec','--timeout',str(timeout),'--',cmd],capture_output=True,timeout=timeout+10)
        v=dict(returncode=r.returncode,stdout=r.stdout.decode('utf-8','replace'),stderr=r.stderr.decode('utf-8','replace'))
        put(name+'_return.json',v)
        if r.returncode:raise RuntimeError(name+' returncode '+str(r.returncode))
        return v['stdout']
    begun=time.monotonic();stage='initial'
    try:
        total=0
        for phase in calls:
            stage=phase['name'];got=json.loads(call(phase['command'],stage));assert got==phase['expected'];total+=got['verified']
        assert total==68;stage='startup';assert json.loads(call(startup,stage))['targets_absent']
        assert time.monotonic()-begun<=60
        stage='materialize_controls';assert json.loads(call(materialize,stage))==dict(materialized=2)
        stage='unique_native6_foreground';print('STARTING_UNIQUE_NATIVE6_ZERO_UPDATE_PILOT',flush=True)
        call(execution,stage,timeout=q['resources']['wall_seconds']+60)
        put('execution_call_receipt_v1.json',dict(status='SINGLE_CALL_EXIT_ZERO_PENDING_FORMAL_FREEZE_AUDIT',request_sha256=H,counts_expected=q['counts'],formal_post_diagnostic_audit=False))
        print('SINGLE_NATIVE6_CALL_EXIT_ZERO',flush=True)
    except BaseException as e:
        put('failure_receipt_v1.json',dict(status='FAILED_STOP_NO_RETRY',stage=stage,error=repr(e),request_sha256=H,automatic_retry=False));raise

if __name__=='__main__':main()
