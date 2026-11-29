"""Authorized six-file no-overwrite installation; bounded calls, no GPU execution."""
from pathlib import Path
import argparse,ast,base64,hashlib,json,subprocess,time,zlib
HERE=Path(__file__).resolve().parent;T=HERE/'transport_mt93wz_v1';RENDER=HERE/'installation_short_calls_v1';ATTEMPT=HERE/'installation_attempt_v1'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def local_checks():
    for r in load(T/'local_artifact_sha256_index_v1.json')['files']:
        b=Path(r['path']).read_bytes();assert len(b)==r['bytes'] and sha(b)==r['sha256']
    p=T/'SBC_P1_pcap_continuation_mt93wz_install_mapping_v1.json';m=load(p);v=load(HERE/'upload_readonly_verification_v1/upload_readonly_receipt_v1.json')
    assert v['install_mapping_sha256']==sha(p.read_bytes()) and v['request_sha256']==m['request_sha256']
    assert len(m['files'])==6 and len(m['directories_to_create'])==1 and len(m['reused_assets'])==94
    return m
def render(m):
    prev=HERE.parent/'p0c_remaining300_preparation_v1';old=load(prev/'transport_mt93wz_v1/SBC_P0c_remaining300_mt93wz_install_mapping_v1.json');phases=[]
    oldfiles="[q['bindings'][k] for k in ('worker','capture')]+[c['labels'] for c in q['cases']]"
    newfiles="[q['bindings'][k] for k in ('worker','core','loss','budget','calibration')]"
    for phase,name in [('A_reused94_readonly','A_reused373_readonly.py'),('B_targets_resources_readonly','B_targets_resources_readonly.py'),('C_exclusive_install_once','C_exclusive_install_once.py')]:
        p=prev/'installation_short_calls_v1'/name;s=p.read_text()
        replacements=[(old['upload']['path'],m['upload']['path']),(str(old['upload']['bytes']),str(m['upload']['bytes'])),
            (old['upload']['sha256'],m['upload']['sha256']),(old['request_sha256'],m['request_sha256']),
            ('SBC_P0c_remaining300_execution_request_mt93wz_v1.json','SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json'),
            (oldfiles,newfiles),(str(sum(x['bytes'] for x in old['files'])),str(sum(x['bytes'] for x in m['files'])))]
        for suffix in ('.sha256','.size'):
            replacements.append((sha((prev/'transport_mt93wz_v1'/(Path(old['upload']['path']).name+suffix)).read_bytes()),sha((T/(Path(m['upload']['path']).name+suffix)).read_bytes())))
        for a,b in replacements:s=s.replace(a,b)
        if phase.startswith('A_'):
            begin=s.index("parent=q['parent'];refs={}");end=s.index("print(json.dumps(dict(stage=")
            s=s[:begin]+"assert len(q['reused_assets'])==94\nfor x in q['reused_assets']:exact(x)\n"+s[end:]
            s=s.replace('all373_assets_verified','all94_assets_verified')
        else:
            s=s.replace("root,root/'labels',","root,")
            if phase.startswith('C_'):
                s=s.replace('len(data)<303','len(data)<6').replace('len(data)==303','len(data)==6').replace('len(files)==303','len(files)==6')
                s=s.replace("os.mkdir(root,0o755);os.mkdir(root/'labels',0o755)","os.mkdir(root,0o755)")
                s=s.replace("=={'labels'}","==set()").replace('json.dumps([303,2,','json.dumps([6,1,')
        ast.parse(s);payload=base64.b64encode(zlib.compress(s.encode(),9)).decode()
        cmd=m['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+payload+'\')))"'
        assert len(cmd.encode())<=2048,(phase,len(cmd.encode()))
        phases.append(dict(phase=phase,source=s,source_sha256=sha(s.encode()),command=cmd,command_bytes=len(cmd.encode())))
    return phases
def main():
    p=argparse.ArgumentParser();p.add_argument('--execute-once',action='store_true');a=p.parse_args();m=local_checks();phases=render(m)
    if not a.execute_once:
        RENDER.mkdir()
        for r in phases:(RENDER/(r['phase']+'.py')).write_text(r['source'],encoding='utf-8')
        save(RENDER/'rendered_calls_v1.json',phases);save(RENDER/'static_review_v1.json',dict(status='STATIC_PASS_NO_SERVER_CALLS',command_bytes=[r['command_bytes'] for r in phases],files=6,directories=1,reused_assets=94,no_import_or_GPU=True))
        print(json.dumps(dict(status='STATIC_PASS',command_bytes=[r['command_bytes'] for r in phases])));return
    assert load(RENDER/'rendered_calls_v1.json')==phases;ATTEMPT.mkdir();begun=time.monotonic();last=None
    try:
        for ix,r in enumerate(phases):
            local_checks();assert time.monotonic()-begun<=60
            if ix==2:assert last is not None and time.monotonic()-last<=10
            save(ATTEMPT/(r['phase']+'_dispatch.json'),dict(command_bytes=r['command_bytes'],source_sha256=r['source_sha256']))
            p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',r['command']],capture_output=True,timeout=35)
            stdout=p.stdout.decode('utf-8','replace');save(ATTEMPT/(r['phase']+'_return.json'),dict(returncode=p.returncode,stdout=stdout,stderr=p.stderr.decode('utf-8','replace')))
            assert p.returncode==0;v=json.loads(stdout)
            if ix==0:assert v==dict(stage='all94_assets_verified')
            elif ix==1:
                assert len(v)==4 and v[0]<=256 and v[1]>=20480 and v[2]>=4294967296 and v[3]<=8589934592;last=time.monotonic()
            else:assert v==[6,1,m['request_sha256']]
        save(ATTEMPT/'installation_receipt_v1.json',dict(status='P1_PCAP_NO_OVERWRITE_INSTALLATION_COMPLETE',request_sha256=m['request_sha256'],files=6,directories=1,reused_assets_verified=94,
            model_imports=0,CUDA_calls=0,execution_authorized=False,formal_post_installation_audit=False))
        print(json.dumps(dict(status='P1_PCAP_NO_OVERWRITE_INSTALLATION_COMPLETE',files=6,directories=1,CUDA_calls=0)))
    except Exception as exc:
        save(ATTEMPT/'failure_receipt_v1.json',dict(status='FAILED_STOP_NO_RETRY',phase=r['phase'],error=repr(exc),automatic_retry=False,CUDA_calls=0));raise
if __name__=='__main__':main()
