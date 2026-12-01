from pathlib import Path
import ast,base64,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent;O=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/timm_binding_revision_v2/post_training_failure_freeze_audit_v2'
t=ast.parse((R/'local_tools/audit_ncp_rc_startup_failure_v2.py').read_bytes());v={}
for n in t.body:
 if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
  k=n.targets[0].id
  if k=='common':v[k]=ast.literal_eval(n.value)
  elif k=='chain':v[k]=ast.literal_eval(n.value.right)
code=v['common']+v['chain'].replace("h,ht=source(","helper_record,ht=source(").replace('preflight_helper=h,','preflight_helper=helper_record,')
ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/home/jovyan/conda/envs/adapointr-mamba/bin/python3.10','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048
name='bounded_chain_v4';(O/(name+'_readonly_source.py')).write_text(code,encoding='utf-8');x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','35','--',cmd],capture_output=True,timeout=45)
for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
 with (O/(name+'_'+k+'.bin')).open('xb') as f:f.write(b)
if x.returncode:raise RuntimeError(x.stdout.decode(errors='replace')+x.stderr.decode(errors='replace'))
j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
with (O/(name+'_receipt.json')).open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps(j))
