"""Independent installed22-file freeze audit. Reads only; never imports model code."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
O=B/'post_installation_freeze_audit_v1';M=B/'transport_o1g2ql_v1/NCP_R_C_FC780_o1g2ql_install_mapping_v1.json'
MH='9e9d7b39ccf6ba98fcf9fd188c96f9b0264d6a9bacc2f56c186b0c93e3b03268'
assert hashlib.sha256(M.read_bytes()).hexdigest()==MH;mapping=json.loads(M.read_bytes())
code='''import os,socket,json,hashlib,stat,time
from pathlib import Path
t=time.monotonic();assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_FC780_o1g2ql_20261130_v1');s=root.stat();assert root.is_dir() and s.st_uid==1000 and stat.S_IMODE(s.st_mode)==0o755
b=clean('/home/jovyan/NCP_R_C_FC780_o1g2ql_transport_v1.tar.gz.members.json').read_bytes();assert hashlib.sha256(b).hexdigest()=='ea84b49747a9ca3a8f9a383f6a42a8238321c2e749e544d66b86e9f30b3da322'
inv=json.loads(b);e={r['member']:r for r in inv['members']};assert len(e)==len(inv['members'])==22
got=list(root.iterdir());assert len(got)==22 and all(p.is_file() for p in got) and {p.name for p in got}==set(e)
rows=[]
for n in sorted(e):
 p=clean(root/n);s=p.stat();assert s.st_uid==1000 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644
 b=p.read_bytes();assert len(b)==s.st_size==e[n]['bytes'] and h(b)==e[n]['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
 rows.append(dict(member=n,target=str(p),bytes=len(b),sha256=h(b),uid=s.st_uid,mode='0644'))
qp=root/'NCP_R_C_FC780_execution_request_v1.json';b=qp.read_bytes();assert h(b)=='b6f1220a7dd5b8d194a1180e98307c04d085c70c92330a762c9a22c3f6b1d2b2';q=json.loads(b);assert q['execution_authorized'] is False
lookup={r['target']:r for r in rows}
for r in q['bindings'].values():
 x=lookup[r['path']];assert (r['bytes'],r['sha256'])==(x['bytes'],x['sha256'])
ri=json.loads(clean(q['bindings']['reference_index']['path']).read_bytes());m=json.loads(clean(q['bindings']['manifest']['path']).read_bytes())
for f in ('C','D'):assert ri['folds'][f]['formal_freeze_pass'] is True and len(ri['folds'][f]['cases'])==315 and set(ri['folds'][f]['cases'])==set(m['folds'][f]['cases'])
absent=q['control_paths'][1:]+[q['output']]
for p in absent:assert not os.path.lexists(clean(p)),p
assert time.monotonic()-t<40
print(json.dumps(dict(status='PASS_FORMAL_R_C_POST_INSTALLATION_BYTE_FREEZE',hostname=socket.gethostname(),request_sha256=h(b) if False else h(qp.read_bytes()),files=rows,directories=[dict(path=str(root),uid=root.stat().st_uid,mode='0755')],exact_tree=True,reference_cases_C=315,reference_cases_D=315,request=q,absent_execution_paths=absent,seconds=time.monotonic()-t,remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0)))
'''
ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,len(cmd.encode())
O.mkdir(exist_ok=False);(O/'readonly_source.py').write_text(code,encoding='utf-8')
x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','45','--',cmd],capture_output=True,timeout=55)
for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
 with (O/(k+'.bin')).open('xb') as f:f.write(b)
if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')));expected={r['target']:r for r in mapping['files']}
assert len(j['files'])==22 and {r['target'] for r in j['files']}==set(expected)
for r in j['files']:assert all(r[k]==expected[r['target']][k] for k in ('member','bytes','sha256'))
assert [r['path'] for r in j['directories']]==mapping['directories_to_create']
localq=Path(mapping['evidence']['request']['path']);assert hashlib.sha256(localq.read_bytes()).hexdigest()==mapping['request_sha256']==j['request_sha256']
assert j.pop('request')==json.loads(localq.read_bytes())
j.update(mapping_sha256=MH,independent_local_mapping_and_request_match=True,execution_compatibility_not_admitted=True,note='Installation byte identity passes. Missing timm_version binding is separately investigated; this audit does not authorize or qualify training execution.')
with (O/'formal_post_installation_freeze_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps({k:j[k] for k in ('status','request_sha256','exact_tree','reference_cases_C','reference_cases_D','seconds','remote_writes','training_steps')}))
