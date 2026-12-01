"""Complete readonly environment-source forensics; preserve prior audit-tool error."""
from pathlib import Path
import ast,base64,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/timm_binding_revision_v2'
O=B/'post_training_failure_freeze_audit_v2'
tree=ast.parse((R/'local_tools/audit_ncp_rc_startup_failure_v2.py').read_bytes())
values={}
for n in tree.body:
 if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
  key=n.targets[0].id
  if key=='common':values[key]=ast.literal_eval(n.value)
  elif key in ('runtime','chain'):values[key]=ast.literal_eval(n.value.right)
runtime=values['common']+values['runtime']
old="stdlib=Path(be.__file__);x,b=record(stdlib);tree=ast.parse(b);"
new="stdlib=clean(be.__file__);ss=stdlib.stat();assert stdlib.is_file();b=stdlib.read_bytes();assert (ss.st_ino,ss.st_size,ss.st_mtime_ns)==(stdlib.stat().st_ino,stdlib.stat().st_size,stdlib.stat().st_mtime_ns);x=dict(path=str(stdlib),bytes=len(b),sha256=h(b),hard_links=ss.st_nlink,role='readonly_Conda_environment_source');tree=ast.parse(b);"
assert old in runtime;runtime=runtime.replace(old,new)
calls=[]
for name,code,python in [('real_importlib_environment_file_v2',runtime,'/home/jovyan/conda/envs/adapointr-mamba/bin/python3.10'),('bounded_chain',values['common']+values['chain'],'/usr/bin/python3')]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join([python,'-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
for name,code,cmd in calls:
 (O/(name+'_readonly_source.py')).write_text(code,encoding='utf-8')
 x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','40','--',cmd],capture_output=True,timeout=50)
 for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
  with (O/(name+'_'+k+'.bin')).open('xb') as f:f.write(b)
 if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
 with (O/(name+'_receipt.json')).open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
 print(name,j['status'])
