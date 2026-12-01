"""Independent exact23-member byte freeze after a one-request supplement; read-only."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
V=B/'timm_binding_revision_v2';O=V/'post_installation_freeze_audit_v2'
M1=B/'transport_o1g2ql_v1/NCP_R_C_FC780_o1g2ql_install_mapping_v1.json'
M2=V/'transport_o1g2ql_v2/NCP_R_C_FC780_request_o1g2ql_install_mapping_v2.json'
H1='9e9d7b39ccf6ba98fcf9fd188c96f9b0264d6a9bacc2f56c186b0c93e3b03268';H2='c494bc1d6e0b09ec3b05770b27bb31f1191d8b9bf585b9456a48f48131df9f9b'
assert hashlib.sha256(M1.read_bytes()).hexdigest()==H1 and hashlib.sha256(M2.read_bytes()).hexdigest()==H2
m1=json.loads(M1.read_bytes());m2=json.loads(M2.read_bytes())
code='''import os,socket,json,hashlib,stat,time
from pathlib import Path
t=time.monotonic();assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_FC780_o1g2ql_20261130_v1');s=root.stat();assert root.is_dir() and s.st_uid==1000 and stat.S_IMODE(s.st_mode)==0o755
e={}
for n,dh in [('NCP_R_C_FC780_o1g2ql_transport_v1.tar.gz.members.json','ea84b49747a9ca3a8f9a383f6a42a8238321c2e749e544d66b86e9f30b3da322'),('NCP_R_C_FC780_request_o1g2ql_transport_v2.tar.gz.members.json','3abdd05a10e10845fd706a2534d7a8bbda434bb4dca907047af227248fe3ab82')]:
 b=clean(Path('/home/jovyan')/n).read_bytes();assert h(b)==dh;inv=json.loads(b)
 for r in inv['members']:assert r['member'] not in e;e[r['member']]=r
got=list(root.iterdir());assert len(got)==len(e)==23 and {p.name for p in got}==set(e)
rows=[]
for n in sorted(e):
 p=clean(root/n);s=p.stat();assert p.is_file() and s.st_uid==1000 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644
 b=p.read_bytes();assert len(b)==s.st_size==e[n]['bytes'] and h(b)==e[n]['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
 rows.append(dict(member=n,target=str(p),bytes=len(b),sha256=h(b),uid=s.st_uid,mode='0644'))
p=root/'NCP_R_C_FC780_execution_request_v2.json';b=p.read_bytes();assert h(b)=='e914fdcaefe2d8e0dcffd60599ad26f4343da88731b7acf17f73f88b2bf55277';q=json.loads(b)
assert not q['execution_authorized'] and q['identity']['timm_version']==q['parent']['identity']['timm_version']=='1.0.27'
lookup={r['target']:r for r in rows}
for r in q['bindings'].values():assert (r['bytes'],r['sha256'])==(lookup[r['path']]['bytes'],lookup[r['path']]['sha256'])
ri=json.loads(clean(q['bindings']['reference_index']['path']).read_bytes());m=json.loads(clean(q['bindings']['manifest']['path']).read_bytes())
for f in ('C','D'):assert ri['folds'][f]['formal_freeze_pass'] is True and len(ri['folds'][f]['cases'])==315 and set(ri['folds'][f]['cases'])==set(m['folds'][f]['cases'])
old=json.loads((root/'NCP_R_C_FC780_execution_request_v1.json').read_bytes());absent=sorted(set(q['control_paths'][1:]+old['control_paths'][1:]+[q['output']]))
for x in absent:assert not os.path.lexists(clean(x)),x
assert time.monotonic()-t<40
print(json.dumps(dict(status='PASS_FORMAL_V2_REQUEST_PLUS_ORIGINAL22_INSTALLATION_FREEZE',hostname=socket.gethostname(),request_sha256=h(p.read_bytes()),files=rows,directory=dict(path=str(root),uid=root.stat().st_uid,mode='0755'),exact_tree=True,request=q,reference_cases_C=315,reference_cases_D=315,timm_version='1.0.27',absent_execution_paths=absent,seconds=time.monotonic()-t,remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0)))
'''
ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,len(cmd.encode())
O.mkdir(exist_ok=False);(O/'readonly_source.py').write_text(code,encoding='utf-8')
x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','45','--',cmd],capture_output=True,timeout=55)
for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
 with (O/(k+'.bin')).open('xb') as f:f.write(b)
if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
expected={r['target']:r for r in m1['files']+m2['files']};assert len(expected)==len(j['files'])==23
assert set(expected)=={r['target'] for r in j['files']}
for r in j['files']:assert all(r[k]==expected[r['target']][k] for k in ('member','bytes','sha256'))
q=j.pop('request');local=Path(m2['evidence']['request']['path']);assert hashlib.sha256(local.read_bytes()).hexdigest()==m2['request_sha256']==j['request_sha256'] and json.loads(local.read_bytes())==q
old=json.loads(Path(m1['evidence']['request']['path']).read_bytes())
assert q['bindings']==old['bindings'] and q['reused_assets']==old['reused_assets'] and q['output']==old['output'] and q['counts']==old['counts'] and q['lambda_band']==old['lambda_band'] and q['lambda_NCP']==old['lambda_NCP']
j.update(mapping_sha256_v1=H1,mapping_sha256_v2=H2,independent_local_mapping_and_request_match=True,original22_bytes_unchanged=True,source_bindings_counts_lambdas_output_unchanged=True,old_request_must_not_execute=True,training_execution_authorized=False,fresh_prelaunch_resource_and_asset_revalidation_required=True,note='Installed byte freeze passes. This does not execute native imports/CUDA/training or provide execution authorization.')
with (O/'formal_post_installation_freeze_receipt_v2.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps({k:j[k] for k in ('status','request_sha256','exact_tree','original22_bytes_unchanged','reference_cases_C','reference_cases_D','timm_version','remote_writes','training_steps','seconds')}))
