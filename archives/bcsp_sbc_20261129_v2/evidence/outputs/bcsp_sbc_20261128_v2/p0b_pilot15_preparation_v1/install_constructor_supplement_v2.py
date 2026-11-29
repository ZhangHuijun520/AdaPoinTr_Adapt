"""One v2 supplement install via bounded short calls; no model execution or retries."""
from pathlib import Path
import argparse,ast,base64,hashlib,json,subprocess,time,zlib
HERE=Path(__file__).resolve().parent
PREP=HERE/'constructor_request_v2'
T=PREP/'transport_mt93wz_v2'
RENDER=PREP/'installation_short_calls_v1'
ATTEMPT=PREP/'installation_attempt_v1'
MAP_SHA='1185624b738fbd9c0ed28023c4c34cc6575f79649b6bbec4ece08c316a116cc8'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2)
def local_checks():
    mp=T/'SBC_P0b_constructor_request_mt93wz_install_mapping_v2.json';assert sha(mp.read_bytes())==MAP_SHA
    for r in load(T/'local_artifact_sha256_index_v2.json')['files']:
        b=Path(r['path']).read_bytes();assert len(b)==r['bytes'] and sha(b)==r['sha256']
    m=load(mp)
    v=load(PREP/'upload_readonly_verification_v2/upload_readonly_receipt_v2.json')
    assert v['request_sha256']==m['request_sha256'] and v['install_mapping_sha256']==MAP_SHA
    return m
def render(m):
    oldmap=load(HERE/'transport_mt93wz_v1/SBC_P0b_pilot15_mt93wz_install_mapping_v1.json')
    oldphases=HERE/'short_install_call_v5/rendered_calls_v2.json'
    assert sha(oldphases.read_bytes())=='70b2475f85e5aafb72cdb2b745054d7a3606d2f9ab2b98683321cd9f7bcab506'
    records=[]
    for previous in load(oldphases):
        p=Path(previous['path']);code=p.read_text();assert sha(p.read_bytes())==previous['sha256']
        code=code.replace(oldmap['upload']['path'],m['upload']['path'])
        code=code.replace(str(oldmap['upload']['bytes']),str(m['upload']['bytes']))
        code=code.replace(oldmap['upload']['sha256'],m['upload']['sha256'])
        for suffix in ('.sha256','.size'):
            old=HERE/'transport_mt93wz_v1'/(Path(oldmap['upload']['path']).name+suffix)
            new=T/(Path(m['upload']['path']).name+suffix)
            code=code.replace(sha(old.read_bytes()),sha(new.read_bytes()))
        code=code.replace('SBC_P0b_pilot15_execution_request_mt93wz_v1.json','SBC_P0b_pilot15_execution_request_mt93wz_v2.json')
        code=code.replace(oldmap['request_sha256'],m['request_sha256'])
        name=previous['phase']
        if name.startswith('A_'):
            marker='assert len(refs)==69'
            assert code.count(marker)==1
            code=code.replace(marker,"for k,x in q['bindings'].items():\n if k!='prefix':add(x)\nfor c in q['cases']:add(c['labels'])\nassert len(refs)==88")
            code=code.replace('all69_assets_verified','all88_assets_verified');name='A_reused88_readonly'
        elif name.startswith('B_'):
            old="files=list(q['bindings'].values())+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0])]"
            assert code.count(old)==1
            code=code.replace(old,"files=[q['bindings']['prefix'],dict(path=q['control_paths'][0])]")
            code=code.replace("root,root/'labels',clean(q['output'])","root,clean(q['output'])")
            code=code.replace(str(sum(r['bytes'] for r in oldmap['files'])),str(sum(r['bytes'] for r in m['files'])))
        else:
            code=code.replace('len(data)<21','len(data)<2').replace('len(data)==21','len(data)==2').replace('len(files)==21','len(files)==2')
            old="files=list(q['bindings'].values())+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0],bytes=len(raw),sha256="
            assert code.count(old)==1
            code=code.replace(old,"files=[q['bindings']['prefix'],dict(path=q['control_paths'][0],bytes=len(raw),sha256=")
            code=code.replace("root,root/'labels',clean(q['output'])","root,clean(q['output'])")
            code=code.replace("os.mkdir(root,0o755);os.mkdir(root/'labels',0o755)","os.mkdir(root,0o755)")
            code=code.replace("if x.is_dir()}=={'labels'}","if x.is_dir()}==set()")
            code=code.replace('json.dumps([21,2,','json.dumps([2,1,')
        ast.parse(code)
        encoded=base64.b64encode(zlib.compress(code.encode(),9)).decode()
        cmd=m['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+encoded+'\')))"'
        assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
        records.append(dict(phase=name,source=code,sha256=sha(code.encode()),command=cmd,command_bytes=len(cmd.encode())))
    return records
def main():
    p=argparse.ArgumentParser();p.add_argument('--execute-once',action='store_true');a=p.parse_args()
    m=local_checks();phases=render(m)
    if not a.execute_once:
        RENDER.mkdir(exist_ok=False)
        for r in phases:(RENDER/(r['phase']+'.py')).open('x',encoding='utf-8',newline='\n').write(r['source'])
        save(RENDER/'rendered_calls_v1.json',phases)
        save(RENDER/'static_review_v1.json',dict(status='SHORT_INSTALL_CALL_STATIC_PASS_NO_REMOTE_EXECUTION',
            request_sha256=m['request_sha256'],mapping_sha256=MAP_SHA,command_bytes=[r['command_bytes'] for r in phases],
            phases=['verify88_reused','resource_parents_absence','exclusive2files1directory'],
            archive_mapping_request_unchanged=True,model_calls=0,remote_calls=0))
        print(json.dumps(dict(status='STATIC_PASS',command_bytes=[r['command_bytes'] for r in phases])));return
    assert load(RENDER/'rendered_calls_v1.json')==phases
    ATTEMPT.mkdir(exist_ok=False)
    started=time.monotonic();last=None
    try:
        for index,r in enumerate(phases):
            local_checks();assert time.monotonic()-started<=60
            if index==2:assert last is not None and time.monotonic()-last<=10
            save(ATTEMPT/(r['phase']+'_dispatch.json'),dict(command_bytes=r['command_bytes'],source_sha256=r['sha256']))
            p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',r['command']],
                capture_output=True,timeout=35)
            stdout=p.stdout.decode('utf-8','replace');stderr=p.stderr.decode('utf-8','replace')
            save(ATTEMPT/(r['phase']+'_return.json'),dict(returncode=p.returncode,stdout=stdout,stderr=stderr))
            assert p.returncode==0
            response=json.loads(stdout)
            if index==0:assert response==dict(stage='all88_assets_verified')
            elif index==1:
                assert len(response)==4 and response[0]<=256 and response[1]>=20480 and response[2]>=4294967296 and response[3]<=8589934592
                last=time.monotonic()
            else:assert response==[2,1,m['request_sha256']]
        save(ATTEMPT/'installation_receipt_v1.json',dict(status='V2_TWO_FILE_NO_OVERWRITE_INSTALLATION_COMPLETE',
            request_sha256=m['request_sha256'],mapping_sha256=MAP_SHA,files=2,directories=1,reused_assets_verified=88,
            formal_post_installation_audit=False,model_calls=0,diagnostic_started=False,old_failure_paths_untouched=True))
        print(json.dumps(dict(status='V2_TWO_FILE_NO_OVERWRITE_INSTALLATION_COMPLETE',files=2,directories=1,reused_assets=88,model_calls=0)))
    except Exception as exc:
        save(ATTEMPT/'failure_receipt_v1.json',dict(status='FAILED_STOP_NO_RETRY',phase=r['phase'],error=repr(exc),
            retry=False,model_calls=0,next='Bounded read-only actual-state audit; no reinstallation or cleanup.'))
        raise
if __name__=='__main__':main()
