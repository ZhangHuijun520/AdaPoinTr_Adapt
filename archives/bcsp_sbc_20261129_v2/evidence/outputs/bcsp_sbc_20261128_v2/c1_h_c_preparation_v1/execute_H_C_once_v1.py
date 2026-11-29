"""One authorized H_C FC780 training execution, no automatic retry or resume."""
from pathlib import Path
import base64,hashlib,json,shlex,subprocess,time,zlib,sys
HERE=Path(__file__).resolve().parent;OUT=HERE/'training_execution_attempt_v1'
H='8a8006c1ebf34d281e8cb58e44601278df2b3d75c733147f2c7b64849367ce55'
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
    request=HERE/'SBC_H_C_FC780_execution_request_vtsubp_v1.json';assert digest(request.read_bytes())==H;q=json.loads(request.read_bytes())
    m=HERE/'transport_vtsubp_v1/SBC_H_C_FC780_vtsubp_install_mapping_v1.json';assert digest(m.read_bytes())=='548ca575a0f279cbf23f1e155341b6020827efa4657a1c740fb7c446f319741d'
    audit=json.loads((HERE/'post_installation_freeze_audit_v1/post_installation_freeze_receipt_v1.json').read_bytes())
    assert audit['status']=='FORMAL_READONLY_POST_INSTALLATION_FREEZE_AUDIT_PASS' and audit['request_sha256']==H
    p=HERE/'installation_short_calls_v1/rendered_calls_v1.json';assert digest(p.read_bytes())=='b2780b1363fd86b840b2d8ac53144bbf0b1c4b98331cb81ed220b6de8436c555'
    phase=json.loads(p.read_bytes())[0];assert phase['phase']=='A_reused1026_readonly'
    code='''import json,hashlib,os,socket,types
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
p=Path(REQ);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==HASH
q=json.loads(b);r=q['parent']['p2_support'];p=Path(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
s=types.ModuleType('P1_start_resources');exec(compile(b,str(p),'exec'),s.__dict__)
files=[q['bindings'][k] for k in ('worker','R_credential')]+[dict(path=REQ,bytes=len(Path(REQ).read_bytes()),sha256=HASH)]
for r in files:s.exact(r)
root=s.clean(q['install_root']);entries=list(root.iterdir())
assert len(entries)==3 and sorted(str(p) for p in entries if p.is_file())==sorted(r['path'] for r in files)
for p in [q['output']]+q['control_paths'][1:]:assert not os.path.lexists(s.clean(p))
assert Path(q['output']).parent.resolve(strict=True)==Path(q['output']).parent
assert q['parent']['environment']['CUDA_VISIBLE_DEVICES']==q['identity']['gpu_uuid']
r=q['bindings']['R_credential'];s.exact(r);c=json.loads(Path(r['path']).read_bytes())
assert c['status']=='R_C_FROZEN_CREDENTIAL_FOR_NEXT_PAIRED_ARM_PREPARATION' and c['next_arm']=='H'
assert q['checkpoint']==c['mother'] and q['checkpoint']!=c['final_checkpoint'] and q['identity']==c['identity']
assert q['paired_R_request_sha256']==c['request_sha256'] and q['paired_R_checkpoint']==c['final_checkpoint']
for k in ('initial','order','lambdas'):assert q['bindings'][k]==c[k]
print(json.dumps(dict(files_verified=3,resources=s.resources(dict(identity=q['identity'],resources=q['resources']),Path(q['output']),initial=True))))
'''.replace('REQ',repr(q['control_paths'][0])).replace('HASH',repr(H))
    startup=encoded(code);assert len(startup.encode())<=2048
    auth=dict(schema='bcsp-development-authorization-v1',request_sha256=H,explicit_user_authorization=True,
        user_authorization_text='用户授权上一条完整SHA256对应的H_C单次780步FC训练；请求SHA256='+H+'；失败即停，不自动重试或resume，不运行评价或BNCal。')
    ab=(json.dumps(auth,ensure_ascii=False,indent=2)+'\n').encode();ah=digest(ab)
    runtime=dict(schema='bcsp-development-runtime-v1',request_sha256=H,authorization_sha256=ah)
    rb=(json.dumps(runtime,ensure_ascii=False,indent=2)+'\n').encode();rh=digest(rb)
    pairs=[(q['control_paths'][1],base64.b64encode(ab).decode(),ah),(q['control_paths'][2],base64.b64encode(rb).decode(),rh)]
    code='''import os,json,hashlib,base64,socket
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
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
    if '--render-only' in sys.argv:
        print(json.dumps(dict(status='STATIC_RENDER_PASS_NO_REMOTE_CALLS',startup_bytes=len(startup.encode()),materialize_bytes=len(materialize.encode()),execution_bytes=len(execution.encode()))));return
    OUT.mkdir();save('authorization_context_v1.json',dict(request_sha256=H,explicit_user_authorization=True,user_message='下一步单独授权以下完整SHA256，重验启动条件后执行唯一一次H_C、780步FC训练',
        interpreted_reference='Immediately preceding reply supplied this exact full SHA256.',counts=q['counts'],retry=False,resume=False,four_arm_same_GPU_window_confirmed_by_user=True,window_scope='R/H/B/S on frozen GPU;7200s total training ceilings, prediction and other phase budgets remain separately guarded'))
    for n,b in [(Path(q['control_paths'][1]).name,ab),(Path(q['control_paths'][2]).name,rb)]:
        with (OUT/n).open('xb') as f:f.write(b)
    started=time.monotonic();stage='A_reused1026'
    try:
        assert json.loads(call(phase['command'],stage))==dict(stage='all1026_assets_verified')
        stage='B_startup';assert json.loads(call(startup,stage))['files_verified']==3
        group_source=json.loads(p.read_bytes())[1]['source'].replace('assert not os.path.lexists(root)','assert root.is_dir()')
        stage='B2_group_budget';assert json.loads(call(encoded(group_source),stage))['matrix_time_storage_pass']
        assert time.monotonic()-started<=60;stage='C_materialize';assert json.loads(call(materialize,stage))==dict(materialized=2)
        stage='D_unique_foreground_P1';print('STARTING_UNIQUE_H_C_FC780_TRAINING',flush=True);call(execution,stage,timeout=1800)
        save('execution_call_receipt_v1.json',dict(status='UNIQUE_H_C_FC780_CALL_EXIT_ZERO_AWAITING_FORMAL_FREEZE_AUDIT',request_sha256=H,optimizer_steps_expected=780,formal_post_training_audit=False))
        print('UNIQUE_H_C_FC780_CALL_EXIT_ZERO',flush=True)
    except Exception as exc:
        save('failure_receipt_v1.json',dict(status='FAILED_STOP_NO_RETRY',stage=stage,error=repr(exc),request_sha256=H,automatic_retry=False));raise
if __name__=='__main__':main()
