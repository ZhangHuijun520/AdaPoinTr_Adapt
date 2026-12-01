"""Independent exact554 tree/hash and full630 binding audit; stdlib read-only."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent;B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/reference550_materialization_preparation_v1';O=B/'post_installation_freeze_audit_v1'
mp=B/'transport_o1g2ql_v1/NCP_reference550_o1g2ql_install_mapping_v1.json';mh=hashlib.sha256(mp.read_bytes()).hexdigest();assert mh=='3b9400453f0ac577ea761ec5d963165f56d2b49153a1d9ba73d1912a88612c31';mapping=json.loads(mp.read_bytes())
code='''import os,socket,json,hashlib,stat,time
from pathlib import Path
t=time.monotonic()
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_reference550_o1g2ql_20261130_v1')
b=clean('/home/jovyan/NCP_reference550_o1g2ql_transport_v1.tar.gz.members.json').read_bytes();assert h(b)=='9462d6148054f819cee146d43d60bf233c42e0f8ccc7d9c8b58ddff54addcdb9';inv=json.loads(b);e={r['member']:r for r in inv['members']};assert len(e)==554
dirs=[root,clean(root/'inputs550')]
for p in dirs:assert p.is_dir() and p.stat().st_uid==1000
files=[];subdirs=[]
for d,names,ff in os.walk(root,followlinks=False):
 for n in names:subdirs.append(str(clean(Path(d)/n)))
 for n in ff:files.append(clean(Path(d)/n).relative_to(root).as_posix())
assert len(files)==554 and set(files)==set(e) and subdirs==[str(root/'inputs550')]
observed=[]
for n in sorted(e):
 p=clean(root/n);s=p.stat();assert p.is_file() and s.st_uid==1000 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644
 b=p.read_bytes();assert len(b)==s.st_size==e[n]['bytes'] and h(b)==e[n]['sha256']
 assert (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
 observed.append(dict(member=n,target=str(p),bytes=len(b),sha256=h(b),uid=s.st_uid,mode='0644'));assert time.monotonic()-t<40
qp=root/'NCP_reference550_execution_request_v1.json';b=qp.read_bytes();assert h(b)=='17f6beaed2690a29067bdf28071ad905f77122297ac87f3e373a7ff2f2f825af';q=json.loads(b);assert not q['execution_authorized']
r=q['manifest'];b=clean(r['path']).read_bytes();assert len(b)==r['bytes'] and h(b)==r['sha256'];m=json.loads(b);lookup={r['target']:r for r in observed};new=[]
for f,fm in m['folds'].items():
 assert len(fm['canonical_ids'])==len(set(fm['canonical_ids']))==len(fm['cases'])==315 and set(fm['canonical_ids'])==set(fm['cases']) and len(fm['reused_references'])==40
 ids=[c for c in fm['canonical_ids'] if c not in fm['reused_references']];assert len(ids)==275 and len(fm['batches'])==35
 for cid in ids:
  r=fm['cases'][cid];assert r['fold']==f and r['role']=='train';x=lookup[r['input']['path']];assert (x['bytes'],x['sha256'])==(r['input']['bytes'],r['input']['sha256']);new.append(x['target'])
assert len(set(new))==550
for p in (q['authorization_path'],q['output']):assert not os.path.lexists(clean(p))
print(json.dumps(dict(status='PASS_FORMAL_REFERENCE550_POST_INSTALLATION_FREEZE',hostname=socket.gethostname(),request_sha256=h(qp.read_bytes()),files=observed,directories=[dict(path=str(p),uid=p.stat().st_uid,mode=oct(stat.S_IMODE(p.stat().st_mode))) for p in dirs],exact_tree=True,manifest=m,request=q,full_manifest_cases=630,new_inputs=550,reused_references=80,absent_execution_paths=[q['authorization_path'],q['output']],seconds=time.monotonic()-t,remote_writes=0,reference_materializations=0)))
'''
ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,len(cmd.encode())
O.mkdir(exist_ok=False);(O/'readonly_source.py').write_text(code,encoding='utf-8');x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','45','--',cmd],capture_output=True,timeout=55)
for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
 with (O/(k+'.bin')).open('xb') as f:f.write(b)
if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')));assert len(j['files'])==554 and j['request_sha256']==mapping['request_sha256']
expected={r['target']:r for r in mapping['files']}
for r in j['files']:assert all(r[k]==expected[r['target']][k] for k in ('member','bytes','sha256'))
assert [d['path'] for d in j['directories']]==mapping['directories_to_create']
localq=json.loads(Path(mapping['evidence']['request']['path']).read_bytes());assert localq==j['request']
idx=json.loads((B/'pending_request_v1/future_payload_sources_v1.json').read_bytes());manifestpath=next(r['local'] for r in idx['files'] if r['remote']==localq['manifest']['path']);assert json.loads(Path(manifestpath).read_bytes())==j['manifest']
j['mapping_sha256']=mh;j['independent_local_binding_match']=True
with (O/'post_installation_freeze_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps({k:j[k] for k in ('status','request_sha256','exact_tree','full_manifest_cases','new_inputs','reused_references','seconds','reference_materializations')}))
