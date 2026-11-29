"""Stdlib-only real launcher subprocess and worker early authorization boundary."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
def rec(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,v):p.write_text(json.dumps(v,indent=2),encoding='utf-8')
def main():
    out=HERE/'CPU_launch_contract_v1';out.mkdir();checks=[]
    for p in (HERE/'sbc_p1_entry_v1.py',HERE/'sbc_p1_core_v1.py',HERE/'sbc_p1_launcher_v1.py'):compile(p.read_bytes(),str(p),'exec')
    result=subprocess.run([sys.executable,'-I','-S','-B',str(HERE/'sbc_p1_entry_v1.py'),'--help'],capture_output=True,timeout=10)
    assert result.returncode==0 and b'--request-sha256' in result.stdout;checks.append('actual worker CLI parses without torch import')
    worker=out/'artificial_worker.py';worker.write_text("import json,os,sys\nfrom pathlib import Path\nPath('worker_observed.json').write_text(json.dumps(dict(argv=sys.argv[1:],GPU=os.environ['CUDA_VISIBLE_DEVICES'],isolated=sys.flags.isolated,no_site=sys.flags.no_site,no_bytecode=sys.dont_write_bytecode)))\n",encoding='utf-8')
    launcher=HERE/'sbc_p1_launcher_v1.py'
    q=dict(bindings=dict(worker=rec(worker),launcher=rec(launcher)),parent=dict(project=str(out.resolve()),environment=dict(CUDA_VISIBLE_DEVICES='GPU-OLD')),identity=dict(python_realpath=sys.executable,gpu_uuid='GPU-TEST'),resources=dict(wall_seconds=2))
    request=out/'request.json';save(request,q);auth=out/'authorization.json';runtime=out/'runtime.json';save(auth,{});save(runtime,{})
    args=[]
    for k,p in (('request',request),('authorization',auth),('runtime',runtime)):args.extend(['--'+k,str(p.resolve()),'--'+k+'-sha256',rec(p)['sha256']])
    p=subprocess.run([sys.executable,'-I','-S','-B',str(launcher),*args],capture_output=True,timeout=10)
    assert p.returncode==0,p.stderr
    seen=json.loads((out/'worker_observed.json').read_bytes());assert seen==dict(argv=args,GPU='GPU-TEST',isolated=1,no_site=1,no_bytecode=True)
    checks.append('actual launcher preserves six controls, isolated flags, current GPU override, bounded foreground return')
    bad=args.copy();bad[bad.index('--request-sha256')+1]='0'*64
    p=subprocess.run([sys.executable,'-I','-S','-B',str(launcher),*bad],capture_output=True,timeout=10)
    assert p.returncode!=0 and b'request SHA256' in p.stderr;checks.append('bad request digest stops before artificial worker')
    # Exercise the real worker main: malformed authorization must fail before identity/CUDA.
    frozen=json.loads((HERE/'local_candidate_v1.json').read_bytes());frozen['status']='AWAITING_EXPLICIT_USER_AUTHORIZATION';save(request,frozen)
    args=[]
    for k,p in (('request',request),('authorization',auth),('runtime',runtime)):args.extend(['--'+k,str(p.resolve()),'--'+k+'-sha256',rec(p)['sha256']])
    p=subprocess.run([sys.executable,'-I','-S','-B',str(HERE/'sbc_p1_entry_v1.py'),*args],capture_output=True,timeout=10)
    assert p.returncode!=0 and b'separate exact authorization' in p.stderr;checks.append('real worker main refuses absent separate execution authorization before CUDA')
    save(out/'receipt_v1.json',dict(status='CPU_SHORT_ENTRY_AND_LAUNCH_CONTRACT_PASS',checks=checks,real_GPU_calls=0,real_model_loads=0,production_request_executed=False,
        sources=[rec(HERE/n) for n in ('sbc_p1_entry_v1.py','sbc_p1_core_v1.py','sbc_p1_launcher_v1.py',Path(__file__).name)]))
    print(json.dumps(dict(status='PASS',checks=len(checks),CUDA=0)))
if __name__=='__main__':main()
