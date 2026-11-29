"""Bounded immediate status read only; not a formal post-CUDA audit."""
from pathlib import Path
import base64,json,subprocess,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'CUDA_execution_attempt_v1'
def main():
 q=json.loads((HERE/'SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json').read_bytes())
 code='''import os,socket,json
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
root=Path(OUTPUT);p=root/'completion.json'
assert p.resolve(strict=True)==p and p.stat().st_size<=2097152
r=json.loads(p.read_bytes());need=('status','counts','request_sha256','lambda_freeze','timing','torch_peak_allocated_bytes_all_phases','seconds')
v={k:r[k] for k in need}
v.update(state_before_after_equal=r['before']==r['after'],numeric_checks=len(r['numeric']),weighted_gradient_checks=len(r['weighted']),failure_file_exists=(root/'failure.json').exists(),formal_post_CUDA_audit=False)
print(json.dumps(v))
'''.replace('OUTPUT',repr(q['output']))
 compile(code,'<continuation-status-only>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd=q['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"';assert len(cmd.encode())<=2048
 p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
 assert p.returncode==0,p.stderr
 v=json.loads(p.stdout);assert v['request_sha256']=='3e875892714b6fef8beb15e7f153c48c69251da56d53a4c3fe63a5a8191186eb'
 assert v['counts']==q['counts']
 with (OUT/'immediate_status_v1.json').open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
 print(json.dumps(v))
if __name__=='__main__':main()
