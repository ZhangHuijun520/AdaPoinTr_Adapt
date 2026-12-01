"""Single foreground P1 worker. Requires three externally authorized controls."""
import argparse,hashlib,json,os,subprocess,sys
from pathlib import Path
def main():
    p=argparse.ArgumentParser()
    for k in ('request','request-sha256','authorization','authorization-sha256','runtime','runtime-sha256'):p.add_argument('--'+k,required=True)
    a=p.parse_args();raw=Path(a.request).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=a.request_sha256:raise ValueError('request SHA256')
    q=json.loads(raw);me=q['bindings']['launcher'];b=Path(__file__).read_bytes()
    if str(Path(__file__).resolve())!=me['path'] or len(b)!=me['bytes'] or hashlib.sha256(b).hexdigest()!=me['sha256']:raise ValueError('launcher identity')
    worker=q['bindings']['worker'];b=Path(worker['path']).read_bytes()
    if len(b)!=worker['bytes'] or hashlib.sha256(b).hexdigest()!=worker['sha256']:raise ValueError('worker identity')
    env=dict(os.environ);env.update({k:str(v) for k,v in q['parent']['environment'].items()});env['CUDA_VISIBLE_DEVICES']=q['identity']['gpu_uuid']
    argv=[q['identity']['python_realpath'],'-I','-S','-B',worker['path']]
    for k,v in vars(a).items():argv.extend(['--'+k.replace('_','-'),v])
    return subprocess.run(argv,cwd=q['parent']['project'],env=env,timeout=q['resources']['wall_seconds']+60).returncode
if __name__=='__main__':raise SystemExit(main())
