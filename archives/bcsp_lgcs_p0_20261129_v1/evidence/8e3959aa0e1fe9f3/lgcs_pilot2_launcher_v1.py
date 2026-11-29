"""One authorized subprocess with fixed wall timeout, no automatic retry."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

def main():
    p=argparse.ArgumentParser()
    for key in ('request','request-sha256','authorization','authorization-sha256','runtime','runtime-sha256'):
        p.add_argument('--'+key,required=True)
    a=p.parse_args()
    def read(path,h):
        b=Path(path).read_bytes()
        if len(b)>262144 or hashlib.sha256(b).hexdigest()!=h: raise ValueError('exact control')
        return json.loads(b)
    q=read(a.request,a.request_sha256); auth=read(a.authorization,a.authorization_sha256); runtime=read(a.runtime,a.runtime_sha256)
    if q['schema']!='LGCS-P0-first2-native6-v1' or q['status']!='AWAITING_EXPLICIT_USER_AUTHORIZATION' or q['execution_authorized'] is not False: raise ValueError('request state')
    if auth.get('request_sha256')!=a.request_sha256 or auth.get('explicit_user_authorization') is not True or a.request_sha256 not in auth.get('user_authorization_text',''): raise ValueError('separate hash authorization')
    if runtime!=dict(schema='lgcs-p0-runtime-v1',request_sha256=a.request_sha256,authorization_sha256=a.authorization_sha256): raise ValueError('runtime binding')
    if [a.request,a.authorization,a.runtime]!=[q['controls'][k] for k in ('request','authorization','runtime')]: raise ValueError('control paths')
    worker=q['bindings']['worker']; path=Path(worker['path'])
    if path.stat().st_size!=worker['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=worker['sha256']: raise ValueError('worker identity')
    root=Path(q['launcher_evidence_root'])
    if os.path.lexists(root) or root.resolve()!=root or not root.parent.is_dir(): raise ValueError('one fresh launch only')
    root.mkdir()
    env=os.environ.copy(); env.update({k:str(v) for k,v in q['environment'].items()})
    argv=[q['identity']['python_realpath'],'-I','-S','-B',str(path)]
    for key,value in vars(a).items(): argv+=['--'+key.replace('_','-'),value]
    result=None
    with (root/'stdout.log').open('xb') as stdout,(root/'stderr.log').open('xb') as stderr:
        try:
            r=subprocess.run(argv,env=env,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,timeout=q['resources']['wall_seconds']+30)
            result=dict(returncode=r.returncode,timed_out=False,attempts=1)
        except subprocess.TimeoutExpired:
            result=dict(returncode=124,timed_out=True,attempts=1)
    (root/'launch_result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result['returncode']

if __name__=='__main__': raise SystemExit(main())
