"""Bounded read-only server readiness; no Torch import, installation or forward."""
from pathlib import Path,PurePosixPath
import base64,hashlib,json,subprocess,zlib
D=Path(__file__).resolve().parent;E=D/'upload_readiness_v1';E.mkdir(exist_ok=False)
q=json.loads((D/'SBC_NS_deployment128_execution_request_vtsubp_v1.json').read_bytes());scope=json.loads((D/'SBC_NS_deployment128_scope_v2.json').read_bytes())
def save(n,v):
 with (E/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def probe(code,name):
 compile(code,'<deployment-readonly>','exec');b=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd=q['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+b+'\')))"';assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
 r=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','30','--',cmd],capture_output=True,timeout=40)
 v=dict(returncode=r.returncode,stdout=r.stdout.decode('utf-8','replace'),stderr=r.stderr.decode('utf-8','replace'),command_bytes=len(cmd.encode()));save(name+'_transport.json',v);assert r.returncode==0,(name,r.returncode)
 got=json.loads(v['stdout']);save(name+'.json',got);return got
common=f"import os,socket,json,hashlib\nfrom pathlib import Path\nassert (socket.gethostname(),os.getuid())==({q['identity']['hostname']!r},1000)\n"
identity=probe(common+"import subprocess\nr=subprocess.run(['nvidia-smi','--query-gpu=uuid,name,driver_version,memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8);assert r.returncode==0\nprint(json.dumps(dict(hostname=socket.gethostname(),GPU=r.stdout.strip())))",'identity_GPU')
i=q['identity'];assert [v.strip() for v in identity['GPU'].split(',')]==[i['gpu_uuid'],i['gpu_name'],i['driver_version'],str(i['total_MiB'])]
oldroot='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_native525_20261129_v1'
code=common+'''def exact(r):
 p=Path(r['path']);a=p.lstat();assert p.resolve(strict=True)==p and p.is_file() and a.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 z=p.lstat();assert (a.st_size,a.st_mtime_ns)==(z.st_size,z.st_mtime_ns) and h.hexdigest()==r['sha256']
 return p
p=Path(OLD);assert hashlib.sha256(p.read_bytes()).hexdigest()==HASH
q=json.loads(p.read_bytes());s=json.loads(exact(q['bindings']['scope']).read_bytes());fold=json.loads(exact(q['parent']['fold']).read_bytes())['folds']['D']
rows=[r for r in q['reused_assets'] if '/points/' not in r['path'] and r['path'] not in {r['path'] for r in s['checkpoints'].values()}]
rows += [s['checkpoints'][k] for k in ('N','S')]+[q['bindings']['worker']]
m={r['case_id']:r for r in map(json.loads,exact(q['parent']['point_manifest']).read_text().splitlines())}
ids=IDS;assert set(ids)<=set(fold['train_case_ids']) and not set(ids)&set(fold['dev_case_ids'])
for cid in ids:
 r=m[cid];p=Path(INPUTROOT)/r['point_path'];rows.append(dict(path=str(p),bytes=p.stat().st_size,sha256=r['sha256']))
refs={r['path']:r for r in rows}
for r in refs.values():exact(r)
rows=[refs[k] for k in sorted(refs)]
print(json.dumps(dict(count=len(rows),canonical_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest(),training_ids=ids)))
'''.replace('OLD',repr(oldroot+'/SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json')).replace('HASH',repr('9b213907aa9e2dc1b6924e5c3c4687a666bed50758d1cfd6f9a18765db51d6b0')).replace('IDS',repr(scope['case_ids'])).replace('INPUTROOT',repr(q['parent']['data_root']))
assets=probe(code,'all71_assets')
assert assets==dict(count=len(q['reused_assets']),canonical_sha256=hashlib.sha256(json.dumps(q['reused_assets'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),training_ids=scope['case_ids'])
support=q['parent']['p2_support'];code=common+f'''import types
p=Path({support['path']!r});b=p.read_bytes();assert len(b)=={support['bytes']} and hashlib.sha256(b).hexdigest()=={support['sha256']!r}
s=types.ModuleType('deployment_readiness_support');exec(compile(b,str(p),'exec'),s.__dict__)
root=Path({q['install_root']!r});out=Path({q['output']!r})
for p in (root.parent,out.parent):assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK)
assert not os.path.lexists(root) and not os.path.lexists(out)
print(json.dumps(dict(install_root_absent=True,output_absent=True,parents_canonical_writable=True,resources=s.resources(dict(identity={i!r},resources={q['resources']!r}),out,initial=True))))
'''
targets=probe(code,'targets_resources')
save('readiness_receipt_v1.json',dict(status='DEPLOYMENT128_READONLY_CURRENT_DEVICE_ASSETS_TARGETS_PASS',identity=i,assets_hashed=assets['count'],canonical_assets_sha256=assets['canonical_sha256'],training_inputs=10,model_weights=2,new_files=4,new_directories=1,resources=targets['resources'],parents_canonical_writable=True,install_and_output_absent=True,server_writes=0,model_imports=0,forward_calls=0,new_CUDA_preflight_claimed=False))
print(json.dumps(dict(status='READONLY_DEPLOYMENT128_READINESS_PASS',assets=assets['count'],training_inputs=10,server_writes=0,forward_calls=0)))
