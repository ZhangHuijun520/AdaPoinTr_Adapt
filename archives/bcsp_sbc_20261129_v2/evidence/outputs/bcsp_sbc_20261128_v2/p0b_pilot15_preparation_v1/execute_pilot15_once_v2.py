"""Single explicitly authorized frozen SBC15 pilot; no retries or resume."""
from pathlib import Path
import base64,hashlib,json,shlex,subprocess,time,zlib
HERE=Path(__file__).resolve().parent
OUT=HERE/'constructor_request_v2/pilot_execution_attempt_v2'
H='c785139a4cde429ecabfcd9287e5f616127a8ed70ef2d47cb1908c12e2c61892'
WSL=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']
def digest(b):return hashlib.sha256(b).hexdigest()
def save(name,v):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False)
def call(cmd,name,timeout=25):
    assert len(cmd.encode())<=2048
    save(name+'_dispatch.json',dict(command_bytes=len(cmd.encode()),command_sha256=digest(cmd.encode()),timeout=timeout))
    p=subprocess.run(WSL+['exec','--timeout',str(timeout),'--',cmd],capture_output=True,timeout=timeout+10)
    stdout=p.stdout.decode('utf-8','replace');stderr=p.stderr.decode('utf-8','replace')
    save(name+'_return.json',dict(returncode=p.returncode,stdout=stdout,stderr=stderr))
    if p.returncode:raise RuntimeError(name+' failed with returncode '+str(p.returncode))
    return stdout
def encoded(code):
    compile(code,'<pilot-start-once>','exec')
    payload=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    return '/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+payload+'\')))"'
def main():
    request=HERE/'constructor_request_v2/SBC_P0b_pilot15_execution_request_mt93wz_v2.json';assert digest(request.read_bytes())==H
    q=json.loads(request.read_bytes());mapping_path=HERE/'constructor_request_v2/transport_mt93wz_v2/SBC_P0b_constructor_request_mt93wz_install_mapping_v2.json'
    assert digest(mapping_path.read_bytes())=='1185624b738fbd9c0ed28023c4c34cc6575f79649b6bbec4ece08c316a116cc8'
    audit=json.loads((HERE/'constructor_request_v2/post_installation_freeze_audit_v2/post_installation_freeze_receipt_v2.json').read_bytes())
    assert audit['status']=='FORMAL_READONLY_POST_INSTALLATION_FREEZE_AUDIT_PASS' and audit['request_sha256']==H
    phases=HERE/'constructor_request_v2/installation_short_calls_v1/rendered_calls_v1.json'
    assert digest(phases.read_bytes())=='74623cad3eb6851516af397fce44e68c81708837e045cc67f6403d104444b244'
    a=json.loads(phases.read_bytes())[0];assert a['phase']=='A_reused88_readonly'
    assert a['command_bytes']<=2048
    OUT.mkdir(exist_ok=False)
    save('execution_authorization_context_v1.json',dict(request_sha256=H,
        explicit_user_authorization=True,user_message='下一步单独授权以下完整请求哈希，重验启动条件后执行一次15次完整forward＋15次缓存FC回放、零更新试点，失败即停',
        interpreted_reference='Immediately preceding assistant message supplied exact full SHA256; authorization is for that request only.',
        counts=q['counts'],retry=False,resume=False))
    stage='A_reused88';start=time.monotonic()
    try:
        assert json.loads(call(a['command'],stage))==dict(stage='all88_assets_verified')
        code='''import json,hashlib,os,socket,types
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-mt93wz-0' and os.getuid()==1000
p=Path(REQ);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==HASH
q=json.loads(b);r=q['parent']['p2_support'];p=Path(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
s=types.ModuleType('sbc_start_resources');exec(compile(b,str(p),'exec'),s.__dict__)
files=list(q['bindings'].values())+[c['labels'] for c in q['cases']]+[dict(path=REQ,bytes=len(Path(REQ).read_bytes()),sha256=HASH)]
for r in files:s.exact(r)
root=s.clean(q['install_root'])
assert sorted(str(p) for p in root.iterdir() if p.is_file())==sorted([q['bindings']['prefix']['path'],q['control_paths'][0]])
assert not [p for p in root.iterdir() if p.is_dir()]
for p in [q['output']]+q['control_paths'][1:]:assert not os.path.lexists(s.clean(p))
assert Path(q['output']).parent.resolve(strict=True)==Path(q['output']).parent
print(json.dumps(dict(files_verified=21,resources=s.resources(dict(identity=q['identity'],resources=q['resources']),Path(q['output']),initial=True))))
'''.replace('REQ',repr(q['control_paths'][0])).replace('HASH',repr(H))
        stage='B_startup';startup=json.loads(call(encoded(code),stage));assert startup['files_verified']==21
        auth=dict(schema='bcsp-development-authorization-v1',request_sha256=H,explicit_user_authorization=True,
            user_authorization_text='用户明确授权上述请求单次15例零更新试点；上下文完整请求SHA256='+H+'；失败即停，不自动重试。')
        auth_bytes=(json.dumps(auth,ensure_ascii=False,indent=2)+'\n').encode()
        ah=digest(auth_bytes)
        runtime=dict(schema='bcsp-development-runtime-v1',request_sha256=H,authorization_sha256=ah)
        rt_bytes=(json.dumps(runtime,ensure_ascii=False,indent=2)+'\n').encode();rh=digest(rt_bytes)
        for name,b in [('authorization_v2.json',auth_bytes),('runtime_v2.json',rt_bytes)]:
            (OUT/name).open('xb').write(b)
        code='''import os,json,hashlib,base64,socket
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
q=Path(REQ);assert not any(p.is_symlink() for p in (q,*q.parents)) and hashlib.sha256(q.read_bytes()).hexdigest()==HASH
pairs=PAIRS
for name,b64,h in pairs:
 p=Path(name);assert p.parent.resolve(strict=True)==p.parent and not os.path.lexists(p)
for name,b64,h in pairs:
 p=Path(name);b=base64.b64decode(b64);assert hashlib.sha256(b).hexdigest()==h
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h
print(json.dumps(dict(materialized=2)))
'''
        pairs=[(q['control_paths'][1],base64.b64encode(auth_bytes).decode(),ah),(q['control_paths'][2],base64.b64encode(rt_bytes).decode(),rh)]
        code=code.replace('REQ',repr(q['control_paths'][0])).replace('HASH',repr(H)).replace('PAIRS',repr(pairs))
        stage='C_materialize';assert time.monotonic()-start<=60
        assert json.loads(call(encoded(code),stage))==dict(materialized=2)
        argv=[q['identity']['python_realpath'],'-I','-S','-B',q['bindings']['worker']['path'],
          '--request',q['control_paths'][0],'--request-sha256',H,
          '--authorization',q['control_paths'][1],'--authorization-sha256',ah,
          '--runtime',q['control_paths'][2],'--runtime-sha256',rh]
        cmd='cd '+shlex.quote(q['parent']['project'])+' && '+shlex.join(['env','CUDA_VISIBLE_DEVICES='+q['identity']['gpu_uuid']]+argv)
        stage='D_unique_foreground_execution'
        call(cmd,stage,timeout=1800)
        save('execution_call_receipt_v1.json',dict(status='UNIQUE_PILOT_CALL_EXIT_ZERO_AWAITING_FORMAL_FREEZE_AUDIT',
            request_sha256=H,retry=False,real_training_updates=0,formal_post_diagnostic_audit=False))
        print('UNIQUE_PILOT_CALL_EXIT_ZERO')
    except Exception as exc:
        save('failure_receipt_v1.json',dict(status='FAILED_STOP_NO_RETRY',stage=stage,error=repr(exc),request_sha256=H,
            automatic_retry=False,formal_post_diagnostic_audit=False))
        raise
if __name__=='__main__':main()
