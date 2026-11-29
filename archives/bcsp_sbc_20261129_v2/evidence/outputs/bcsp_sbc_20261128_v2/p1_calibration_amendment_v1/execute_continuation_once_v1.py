"""One authorized P1 zero-update execution, no automatic retry or resume."""
from pathlib import Path
import base64,hashlib,json,shlex,subprocess,time,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'CUDA_execution_attempt_v1'
H='3e875892714b6fef8beb15e7f153c48c69251da56d53a4c3fe63a5a8191186eb'
WSL=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']
def digest(b):return hashlib.sha256(b).hexdigest()
def save(n,v):
    with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False)
def call(cmd,name,timeout=25):
    assert len(cmd.encode())<=2048
    save(name+'_dispatch.json',dict(command_bytes=len(cmd.encode()),command_sha256=digest(cmd.encode()),timeout=timeout))
    p=subprocess.run(WSL+['exec','--timeout',str(timeout),'--',cmd],capture_output=True,timeout=timeout+10)
    stdout=p.stdout.decode('utf-8','replace');save(name+'_return.json',dict(returncode=p.returncode,stdout=stdout,stderr=p.stderr.decode('utf-8','replace')))
    if p.returncode:raise RuntimeError(name+' returncode '+str(p.returncode))
    return stdout
def encoded(code):
    compile(code,'<P1-start-once>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    return '/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"'
def main():
    request=HERE/'SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json';assert digest(request.read_bytes())==H;q=json.loads(request.read_bytes())
    m=HERE/'transport_mt93wz_v1/SBC_P1_pcap_continuation_mt93wz_install_mapping_v1.json';assert digest(m.read_bytes())=='b838129441bc1a4848daeaa679721e0f5d96ada52a4762e08bfb954a44194959'
    audit=json.loads((HERE/'post_installation_freeze_audit_v1/post_installation_freeze_receipt_v1.json').read_bytes())
    assert audit['status']=='FORMAL_READONLY_POST_INSTALLATION_FREEZE_AUDIT_PASS' and audit['request_sha256']==H
    p=HERE/'installation_short_calls_v1/rendered_calls_v1.json';assert digest(p.read_bytes())=='38826399f4c795ca56e891395bc2e3e0920c674a0390ed1154247eaa7841eacb'
    phase=json.loads(p.read_bytes())[0];assert phase['phase']=='A_reused94_readonly'
    code='''import json,hashlib,os,socket,types
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
p=Path(REQ);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==HASH
q=json.loads(b);r=q['parent']['p2_support'];p=Path(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
s=types.ModuleType('P1_start_resources');exec(compile(b,str(p),'exec'),s.__dict__)
files=[q['bindings'][k] for k in ('worker','core','loss','budget','calibration')]+[dict(path=REQ,bytes=len(Path(REQ).read_bytes()),sha256=HASH)]
for r in files:s.exact(r)
root=s.clean(q['install_root']);entries=list(root.iterdir())
assert len(entries)==6 and sorted(str(p) for p in entries if p.is_file())==sorted(r['path'] for r in files)
for p in [q['output']]+q['control_paths'][1:]:assert not os.path.lexists(s.clean(p))
assert Path(q['output']).parent.resolve(strict=True)==Path(q['output']).parent
assert q['parent']['environment']['CUDA_VISIBLE_DEVICES']==q['identity']['gpu_uuid']
print(json.dumps(dict(files_verified=6,resources=s.resources(dict(identity=q['identity'],resources=q['resources']),Path(q['output']),initial=True))))
'''.replace('REQ',repr(q['control_paths'][0])).replace('HASH',repr(H))
    startup=encoded(code);assert len(startup.encode())<=2048
    auth=dict(schema='bcsp-development-authorization-v1',request_sha256=H,explicit_user_authorization=True,
        user_authorization_text='用户授权上一条完整SHA256对应的修订P1单次缓存零更新验证；请求SHA256='+H+'；失败即停，不自动重试，不训练。')
    ab=(json.dumps(auth,ensure_ascii=False,indent=2)+'\n').encode();ah=digest(ab)
    runtime=dict(schema='bcsp-development-runtime-v1',request_sha256=H,authorization_sha256=ah)
    rb=(json.dumps(runtime,ensure_ascii=False,indent=2)+'\n').encode();rh=digest(rb)
    pairs=[(q['control_paths'][1],base64.b64encode(ab).decode(),ah),(q['control_paths'][2],base64.b64encode(rb).decode(),rh)]
    code='''import os,json,hashlib,base64,socket
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
p=Path(REQ);assert not any(x.is_symlink() for x in (p,*p.parents)) and hashlib.sha256(p.read_bytes()).hexdigest()==HASH
pairs=PAIRS
for name,b64,h in pairs:
 p=Path(name);assert p.parent.resolve(strict=True)==p.parent and not os.path.lexists(p)
for name,b64,h in pairs:
 p=Path(name);b=base64.b64decode(b64);assert hashlib.sha256(b).hexdigest()==h
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h
print(json.dumps(dict(materialized=2)))
'''.replace('REQ',repr(q['control_paths'][0])).replace('HASH',repr(H)).replace('PAIRS',repr(pairs))
    materialize=encoded(code);assert len(materialize.encode())<=2048
    argv=[q['identity']['python_realpath'],'-I','-S','-B',q['bindings']['launcher']['path'],
        '--request',q['control_paths'][0],'--request-sha256',H,'--authorization',q['control_paths'][1],'--authorization-sha256',ah,
        '--runtime',q['control_paths'][2],'--runtime-sha256',rh]
    execution='cd '+shlex.quote(q['parent']['project'])+' && '+shlex.join(['env','CUDA_VISIBLE_DEVICES='+q['identity']['gpu_uuid']]+argv)
    assert len(execution.encode())<=2048
    OUT.mkdir();save('authorization_context_v1.json',dict(request_sha256=H,explicit_user_authorization=True,user_message='下一步单独授权以下完整请求SHA256，执行一次限定的零更新验证',
        interpreted_reference='Immediately preceding reply supplied this exact full SHA256.',counts=q['counts'],retry=False,resume=False))
    for n,b in [('authorization_v1.json',ab),('runtime_v1.json',rb)]:
        with (OUT/n).open('xb') as f:f.write(b)
    started=time.monotonic();stage='A_reused94'
    try:
        assert json.loads(call(phase['command'],stage))==dict(stage='all94_assets_verified')
        stage='B_startup';assert json.loads(call(startup,stage))['files_verified']==6
        assert time.monotonic()-started<=60;stage='C_materialize';assert json.loads(call(materialize,stage))==dict(materialized=2)
        stage='D_unique_foreground_P1';print('STARTING_UNIQUE_P1_PCAP_ZERO_UPDATE',flush=True);call(execution,stage,timeout=1800)
        save('execution_call_receipt_v1.json',dict(status='UNIQUE_P1_PCAP_CALL_EXIT_ZERO_AWAITING_FORMAL_FREEZE_AUDIT',request_sha256=H,optimizer_steps=0,formal_post_CUDA_audit=False))
        print('UNIQUE_P1_PCAP_CALL_EXIT_ZERO',flush=True)
    except Exception as exc:
        save('failure_receipt_v1.json',dict(status='FAILED_STOP_NO_RETRY',stage=stage,error=repr(exc),request_sha256=H,automatic_retry=False));raise
if __name__=='__main__':main()
