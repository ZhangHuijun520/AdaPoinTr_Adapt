"""Bounded one-attempt no-overwrite installation of frozen303 files/2 directories."""
from pathlib import Path
import argparse,ast,base64,hashlib,json,subprocess,time,zlib
HERE=Path(__file__).resolve().parent
PILOT=HERE.parent/'p0b_pilot15_preparation_v1'
T=HERE/'transport_mt93wz_v1'
RENDER=HERE/'installation_short_calls_v1'
ATTEMPT=HERE/'installation_attempt_v1'
MAP_SHA='ee74882e603d9c3fc23dc278e7db46b96a1b7d6e9b9e45864139b49afa2b4fc3'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2)
def local_checks():
    mp=T/'SBC_P0c_remaining300_mt93wz_install_mapping_v1.json';assert sha(mp.read_bytes())==MAP_SHA
    for r in load(T/'local_artifact_sha256_index_v1.json')['files']:
        b=Path(r['path']).read_bytes();assert len(b)==r['bytes'] and sha(b)==r['sha256']
    m=load(mp);v=load(HERE/'upload_readonly_verification_v1/upload_readonly_receipt_v1.json')
    assert v['request_sha256']==m['request_sha256'] and v['install_mapping_sha256']==MAP_SHA
    assert len(m['files'])==303 and len(m['directories_to_create'])==2 and len(m['reused_assets'])==373
    return m
def render(m):
    oldmap=load(PILOT/'transport_mt93wz_v1/SBC_P0b_pilot15_mt93wz_install_mapping_v1.json')
    phases=PILOT/'short_install_call_v5/rendered_calls_v2.json'
    assert sha(phases.read_bytes())=='70b2475f85e5aafb72cdb2b745054d7a3606d2f9ab2b98683321cd9f7bcab506'
    records=[]
    for previous in load(phases):
        p=Path(previous['path']);code=p.read_text();assert sha(p.read_bytes())==previous['sha256']
        replacements=[(oldmap['upload']['path'],m['upload']['path']),
            (str(oldmap['upload']['bytes']),str(m['upload']['bytes'])),
            (oldmap['upload']['sha256'],m['upload']['sha256']),
            (oldmap['request_sha256'],m['request_sha256']),
            ('SBC_P0b_pilot15_execution_request_mt93wz_v1.json','SBC_P0c_remaining300_execution_request_mt93wz_v1.json')]
        for suffix in ('.sha256','.size'):
            replacements.append((sha((PILOT/'transport_mt93wz_v1'/(Path(oldmap['upload']['path']).name+suffix)).read_bytes()),
                                 sha((T/(Path(m['upload']['path']).name+suffix)).read_bytes())))
        for old,new in replacements:code=code.replace(old,new)
        code=code.replace('.read(131073)','.read(2097153)').replace('m.size<=131072','m.size<=2097152')
        phase=previous['phase']
        if phase.startswith('A_'):
            marker='assert len(refs)==69';assert code.count(marker)==1
            code=code.replace(marker,"for k in ('constructor','native','stats'):add(q['bindings'][k])\nfor x in [q['pilot']['completion'],*q['pilot']['caches']]:add(x)\nassert len(refs)==373")
            code=code.replace('all69_assets_verified','all373_assets_verified');phase='A_reused373_readonly'
        elif phase.startswith('B_'):
            old="files=list(q['bindings'].values())+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0])]"
            assert code.count(old)==1
            code=code.replace(old,"files=[q['bindings'][k] for k in ('worker','capture')]+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0])]")
            code=code.replace(str(sum(x['bytes'] for x in oldmap['files'])),str(sum(x['bytes'] for x in m['files'])))
        else:
            code=code.replace('len(data)<21','len(data)<303').replace('len(data)==21','len(data)==303').replace('len(files)==21','len(files)==303')
            old="files=list(q['bindings'].values())+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0],bytes=len(raw),sha256="
            assert code.count(old)==1
            code=code.replace(old,"files=[q['bindings'][k] for k in ('worker','capture')]+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0],bytes=len(raw),sha256=")
            code=code.replace('json.dumps([21,2,','json.dumps([303,2,')
        # Compact short-call output without altering predicates or write policy.
        if phase.startswith('C_'):
            code=code.replace(',flush=True','').replace(',str(target)','').replace(',str(p)','')
            code=code.replace('actual={','a={').replace('assert actual==','assert a==')
        ast.parse(code)
        payload=base64.b64encode(zlib.compress(code.encode(),9)).decode()
        cmd=m['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+payload+'\')))"'
        assert len(cmd.encode())<=2048,(phase,len(cmd.encode()))
        records.append(dict(phase=phase,source=code,source_sha256=sha(code.encode()),command=cmd,command_bytes=len(cmd.encode())))
    return records
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--execute-once',action='store_true');a=parser.parse_args()
    m=local_checks();phases=render(m)
    if not a.execute_once:
        RENDER.mkdir(exist_ok=False)
        for r in phases:(RENDER/(r['phase']+'.py')).open('x',encoding='utf-8',newline='\n').write(r['source'])
        save(RENDER/'rendered_calls_v1.json',phases)
        save(RENDER/'static_review_v1.json',dict(status='STATIC_PASS_NO_REMOTE_CALLS',request_sha256=m['request_sha256'],
            mapping_sha256=MAP_SHA,command_bytes=[r['command_bytes'] for r in phases],
            files=303,directories=2,reused_assets=373,member_max_bytes=2097152,
            no_model_import_or_forward=True,exclusive_create_only=True))
        print(json.dumps(dict(status='STATIC_PASS',command_bytes=[r['command_bytes'] for r in phases])));return
    assert load(RENDER/'rendered_calls_v1.json')==phases
    ATTEMPT.mkdir(exist_ok=False);started=time.monotonic();last=None
    try:
        for index,r in enumerate(phases):
            local_checks();assert time.monotonic()-started<=60
            if index==2:assert last is not None and time.monotonic()-last<=10
            save(ATTEMPT/(r['phase']+'_dispatch.json'),dict(command_bytes=r['command_bytes'],source_sha256=r['source_sha256']))
            p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',r['command']],
                capture_output=True,timeout=35)
            stdout=p.stdout.decode('utf-8','replace');stderr=p.stderr.decode('utf-8','replace')
            save(ATTEMPT/(r['phase']+'_return.json'),dict(returncode=p.returncode,stdout=stdout,stderr=stderr))
            assert p.returncode==0
            response=json.loads(stdout)
            if index==0:assert response==dict(stage='all373_assets_verified')
            elif index==1:
                assert len(response)==4 and response[0]<=256 and response[1]>=20480 and response[2]>=4294967296 and response[3]<=8589934592
                last=time.monotonic()
            else:assert response==[303,2,m['request_sha256']]
        save(ATTEMPT/'installation_receipt_v1.json',dict(status='REMAINING300_NO_OVERWRITE_INSTALLATION_COMPLETE',
            request_sha256=m['request_sha256'],mapping_sha256=MAP_SHA,files=303,directories=2,reused_assets_verified=373,
            preserved_pilot_caches=15,model_calls=0,collection_started=False,formal_post_installation_audit=False))
        print(json.dumps(dict(status='REMAINING300_NO_OVERWRITE_INSTALLATION_COMPLETE',files=303,directories=2,reused_assets=373,model_calls=0)))
    except Exception as exc:
        save(ATTEMPT/'failure_receipt_v1.json',dict(status='FAILED_STOP_NO_RETRY',phase=r['phase'],error=repr(exc),
            model_calls=0,automatic_retry=False,next='Bounded read-only process and target actual-state check; no reinstall/delete.'))
        raise
if __name__=='__main__':main()
