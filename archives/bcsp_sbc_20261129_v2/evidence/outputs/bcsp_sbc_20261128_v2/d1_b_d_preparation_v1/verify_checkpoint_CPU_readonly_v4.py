"""Three short CPU-only read inspections: tensor state, optimizer, and initial RNG."""
from pathlib import Path
import ast,base64,json,re,subprocess,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'post_training_freeze_audit_v1'
def main():
 q=json.loads((HERE/'SBC_B_D_FC780_execution_request_mt93wz_v1.json').read_bytes());files={r['path']:r for r in json.loads((OUT/'snapshot_before.json').read_bytes())['files']}
 tree=ast.parse((HERE/'verify_checkpoint_CPU_readonly_v2.py').read_bytes());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
 raw=next(ast.literal_eval(n.value) for n in fn.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='code' for t in n.targets))
 prefix=raw[:raw.index('actual={n:th')];tensors=raw[raw.index('actual={n:th'):raw.index("assert i['optimizer']['state']")]
 optimizer=raw[raw.index("assert i['optimizer']['state']"):raw.index("n=i['numpy_RNG']")]
 rng=raw[raw.index("n=i['numpy_RNG']"):raw.index('print(json.dumps(dict(status=')]
 specs=[('CPU_checkpoint_tensors',prefix+tensors+'''assert sha(fp)==FINAL and sha(ip)==INIT and not torch.cuda.is_initialized()
print(json.dumps(dict(status='CPU_CHECKPOINT_TENSORS_PASS',checkpoint_sha256=FINAL,initial_sha256=INIT,
 state_map_sha256=hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(',',':')).encode()).hexdigest(),state_tensors=len(actual),
 FC_changed=changed,initial_FC_hashes=fc,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
'''),('CPU_checkpoint_optimizer',prefix+optimizer+'''assert sha(fp)==FINAL and sha(ip)==INIT and not torch.cuda.is_initialized()
print(json.dumps(dict(status='CPU_CHECKPOINT_OPTIMIZER_PASS',checkpoint_sha256=FINAL,initial_sha256=INIT,
 optimizer_steps=steps,optimizer_groups=groups,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
'''),('CPU_checkpoint_RNG',prefix+rng+'''print(json.dumps(dict(status='CPU_CHECKPOINT_INITIAL_RNG_PASS',checkpoint_sha256=FINAL,initial_sha256=INIT,
 initial_rng_sha256=rh,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
''')]
 substitutions=dict(REQUEST=repr(q['control_paths'][0]),REQSHA=repr('06259d63951544a5548926eddbab0a2010fde6609cd42275f10b9494940c3b93'),COMP=repr(files['completion.json']['sha256']),INIT=repr(files['initial-FC-state.pth']['sha256']),FINAL=repr(files['ckpt-last.pth']['sha256']))
 rendered=[]
 for name,code in specs:
  if name!='CPU_checkpoint_tensors':code=code.replace('def th(t):return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()\n','')
  for k,v in substitutions.items():code=re.sub(r'\b'+k+r'\b',lambda _:v,code)
  compile(code,'<R-D-CPU-readonly-'+name+'>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
  cmd=q['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"'
  assert len(cmd.encode())<=2048,(name,len(cmd.encode()));rendered.append((name,code,cmd))
 for name,code,cmd in rendered:
  (OUT/(name+'_probe_v4.py')).write_text(code,encoding='utf-8')
  p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
  if p.returncode:
   with (OUT/(name+'_failure_v4.json')).open('x',encoding='utf-8') as f:json.dump(dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace')[-2500:],stderr=p.stderr.decode('utf-8','replace')[-2500:]),f,indent=2)
   raise RuntimeError('CPU read-only inspection failed')
  result=json.loads(p.stdout)
  with (OUT/(name+'_inspection_v4.json')).open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
  print(json.dumps(dict(status=result['status'],command_bytes=len(cmd.encode()),CUDA_initialized=result['CUDA_initialized'])),flush=True)
if __name__=='__main__':main()
