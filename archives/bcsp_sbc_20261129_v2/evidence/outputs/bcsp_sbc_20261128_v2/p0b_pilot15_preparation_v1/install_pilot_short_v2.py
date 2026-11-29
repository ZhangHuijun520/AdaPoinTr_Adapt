"""Static by default. --execute-once is reserved for a NEW explicit installation authorization."""
import argparse,ast,base64,hashlib,json,subprocess,time,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
PHASES=HERE/'short_install_call_v5/rendered_calls_v2.json'
PHASES_SHA='70b2475f85e5aafb72cdb2b745054d7a3606d2f9ab2b98683321cd9f7bcab506'
def digest(b):return hashlib.sha256(b).hexdigest()
def validate():
    assert digest(PHASES.read_bytes())==PHASES_SHA
    phases=json.loads(PHASES.read_bytes())
    assert [p['phase'] for p in phases]==['A_reused69_readonly','B_targets_resources_readonly','C_exclusive_install_once']
    for p in phases:
        code=Path(p['path']).read_bytes();assert digest(code)==p['sha256'];ast.parse(code)
        assert len(p['command'].encode())==p['command_bytes']<=2048
        blob=p['command'].split("b64decode('",1)[1].split("'",1)[0]
        assert zlib.decompress(base64.b64decode(blob))==code
    for rec in json.loads((HERE/'transport_mt93wz_v1/local_artifact_sha256_index_v1.json').read_bytes())['files']:
        b=Path(rec['path']).read_bytes();assert len(b)==rec['bytes'] and digest(b)==rec['sha256']
    return phases
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--execute-once',action='store_true');args=parser.parse_args()
    phases=validate()
    if not args.execute_once:
        print(json.dumps(dict(status='STATIC_ONLY_NO_REMOTE_CALL',lengths=[p['command_bytes'] for p in phases])));return
    out=HERE/'installation_attempt_v2';out.mkdir(exist_ok=False)
    def save(name,data):
        with (out/name).open('x',encoding='utf-8') as f:json.dump(data,f,indent=2,ensure_ascii=False)
    started=time.monotonic();last=None
    try:
        for index,p in enumerate(phases):
            validate()
            assert time.monotonic()-started<=60
            if index==2:assert last is not None and time.monotonic()-last<=10
            save(p['phase']+'_dispatch.json',dict(command_bytes=p['command_bytes'],script_sha256=p['sha256']))
            proc=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',p['command']],
                                capture_output=True,timeout=35)
            stdout=proc.stdout.decode('utf-8','replace');stderr=proc.stderr.decode('utf-8','replace')
            save(p['phase']+'_return.json',dict(returncode=proc.returncode,stdout=stdout,stderr=stderr))
            assert proc.returncode==0
            receipt=json.loads(stdout)
            if index==0:assert receipt==dict(stage='all69_assets_verified')
            elif index==1:
                assert len(receipt)==4 and receipt[0]<=256 and receipt[1]>=20480
                assert receipt[2]>=4294967296 and receipt[3]<=8589934592
                last=time.monotonic()
            else:assert receipt==[21,2,'69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f']
        save('installation_receipt_v2.json',dict(status='NO_OVERWRITE_INSTALLATION_COMPLETE',files=21,directories=2,
             reused_assets_verified=69,model_calls=0,independent_post_installation_audit=False))
    except Exception as exc:
        save('failure_receipt_v2.json',dict(status='FAILED_STOP_NO_RETRY_STATE_REQUIRES_READONLY_AUDIT',error=repr(exc),
             failed_phase=p['phase'],model_calls=0,automatic_retry=False))
        raise
if __name__=='__main__':main()
