"""Readonly full630 reference audit; no model, distance, loss or gradient calls."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent;B=R/'outputs/bcsp_ncp_p0_20261130_v2';P=B/'training_preparation_v1/reference550_materialization_preparation_v1';O=P/'post_materialization_freeze_audit_v1'
common='''import socket,os,json,hashlib
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
qp=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_reference550_o1g2ql_20261130_v1/NCP_reference550_execution_request_v1.json');b=qp.read_bytes();qh=h(b);assert qh=='17f6beaed2690a29067bdf28071ad905f77122297ac87f3e373a7ff2f2f825af';q=json.loads(b)
o=clean(q['output']);cp=json.loads((o/'completion.json').read_bytes());b=clean(q['manifest']['path']).read_bytes();assert h(b)==q['manifest']['sha256'];m=json.loads(b)
idx=json.loads((o/'reference_index630.json').read_bytes());ev=json.loads((o/'batch_events70.json').read_bytes())
'''
freeze=common+'''
expected={r['name']:r for r in cp['files']};assert {p.name for p in o.iterdir()}==set(expected)|{'completion.json'};records=[]
for p in sorted(o.iterdir()):
 clean(p);s=p.stat();b=p.read_bytes();r=dict(name=p.name,bytes=len(b),sha256=h(b));assert p.is_file()
 if p.name in expected:assert r==expected[p.name]
 assert (s.st_size,s.st_mtime_ns)==(p.stat().st_size,p.stat().st_mtime_ns);records.append(r)
assert len(records)==555 and sum(r['name'].endswith('.npz') for r in records)==550
assert cp['status']==idx['status']=='COMPLETE_PENDING_FORMAL_FREEZE_AUDIT' and cp['request_sha256']==qh and cp['counts']==idx['counts']==q['counts']
assert cp['backward']==cp['optimizer_step']==cp['autograd_grad']==cp['full_Native_forward']==0 and cp['seconds']<=1800
assert len(ev)==70 and [(r['fold'],r['batch_index']) for r in ev]==[(f,i) for f in ('C','D') for i in range(35)]
counts={k:0 for k in q['counts']}
for e in ev:
 scope=m['folds'][e['fold']]['batches'][e['batch_index']];assert e['valid_ids']==scope['valid_ids'] and e['padding_discarded']==len(scope['discard_FC_padding_slots']) and e['native_replay_max_abs']<=1e-6
 counts['FC_forward']+=1;counts['pairwise_calls']+=1;counts['valid_unique_cases']+=len(e['valid_ids']);counts['physical_FC_case_slots']+=8;counts['discarded_padding_slots']+=e['padding_discarded'];assert counts==e['counts']
state=json.loads((o/'restoration.json').read_bytes());assert state['pass'] and cp['restoration_pass'] and state['model_before']==state['model_after'] and state['rng_before']==state['rng_after']
r=json.loads((o/'resources.json').read_bytes());assert r['rss_bytes']<=8589934592 and r['torch_peak_bytes']<=21474836480 and int(r['gpu'][4])<=22000
assert h(clean(q['authorization_path']).read_bytes())=='3bc4544fd6577dbc9b152da0850845131ed6edeb0c7c5f0cafb9bf4cad62d11e'
for r in q['sources'].values():assert h(clean(r['path']).read_bytes())==r['sha256']
print(json.dumps(dict(status='PASS_FILE_TREE_COUNTS_RESOURCES_RESTORATION',files=records,counts=counts,resources=json.loads((o/'resources.json').read_bytes()),restoration=state,max_native_replay_error=max(e['native_replay_max_abs'] for e in ev),index=idx)))
'''
arrays=common+'''
import sys
os.environ['CUDA_VISIBLE_DEVICES']='';sys.path.insert(0,q['site_packages'])
import torch,numpy as np
torch.set_num_threads(2);assert not torch.cuda.is_initialized()
def ah(a):return h(np.ascontiguousarray(a).tobytes())
def exact(r):
 p=clean(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and h(b)==r['sha256'];return p
f=FOLD;fm=m['folds'][f];out=idx['folds'][f];assert set(out['cases'])==set(fm['canonical_ids']) and len(out['cases'])==315 and not out['formal_freeze_pass'];cache={};audit=[];new={}
for cid in fm['canonical_ids']:
 r=out['cases'][cid];source=fm['cases'][cid]
 if cid in fm['reused_references']:
  assert r==fm['reused_references'][cid]
  p=exact(r['file']);key=str(p)
  if key not in cache:cache[key]=torch.load(p,map_location='cpu',weights_only=True)
  v=cache[key];i=r['slot'];assert v['case_ids'][i]==cid;d,lab,s,mask=(v[k][i].numpy() for k in ('native','labels','scale','masks'));s=np.asarray(s,dtype=np.float32).reshape(1)
  assert tuple(v['provenance'][i])==(source['mother_sha256'],source['cache_sha256'],'6456934164750c2d326236effe4827dc37c77a7d6d915d3c28fa65a90a9b1c50')
 else:
  assert r['format']=='case_npz' and r['fold']==f and r['case_id']==cid and r['role']=='train' and r['mother_sha256']==source['mother_sha256'] and r['cache_sha256']==source['cache_sha256']
  with np.load(exact(r['file']),allow_pickle=False) as z:d,lab,s,mask=(z[k].copy() for k in ('native','labels','scale','masks'))
  assert all(ah(a)==r[k] for a,k in [(d,'native_sha256'),(lab,'labels_sha256'),(s,'scale_sha256'),(mask,'masks_sha256')]);new[cid]=(d,mask)
 with np.load(exact(source['input']),allow_pickle=False) as z:G=z['G'];labels=z['labels'];scale=z['scale']
 assert ah(G)==source['target_sha256'] and ah(labels)==source['labels_sha256'] and np.array_equal(labels,lab) and np.array_equal(scale,s)
 if cid not in fm['reused_references']:assert ah(G)==r['target_sha256']
 assert d.shape==(8192,) and d.dtype==np.float32 and np.isfinite(d).all() and (d>=0).all() and lab.dtype==np.uint8 and s.shape==(1,) and s[0]>0 and np.isfinite(s).all() and mask.dtype==np.bool_
 expected=np.stack([np.stack([(lab==region)&(s[0]*d<=np.float32(t)) for t in (2,3)]) for region in (0,1)])
 assert np.array_equal(mask,expected) and all((lab==region).sum()>=32 for region in (0,1))
 audit.append(dict(case_id=cid,reused=cid in fm['reused_references'],mask_sha256=ah(mask),native_sha256=ah(d),support=mask.sum(-1).tolist()))
for e in [e for e in ev if e['fold']==f]:
 assert ah(np.stack([new[c][0] for c in e['valid_ids']]))==e['native_hash'] and ah(np.stack([new[c][1] for c in e['valid_ids']]))==e['mask_hash']
assert len(new)==275 and len(cache)==5 and not torch.cuda.is_initialized()
print(json.dumps(dict(status='PASS_FOLD315_ARRAYS_MASKS_AND_REUSE',fold=f,cases=audit,new=275,reused=40,reference_files_rehashed=280,input_files_rehashed=315,new_distance_calls=0,CUDA_initialized=False)))
'''
first=arrays.index(" if cid in fm['reused_references']:\n");otherwise=arrays.index('\n else:\n',first);tail=arrays.index(" with np.load(exact(source['input'])",otherwise)
reused_branch=arrays[first+len(" if cid in fm['reused_references']:\n"):otherwise]
new_branch=arrays[otherwise+len('\n else:\n'):tail]
def branch_only(branch,is_new):
 code=arrays[:first]+''.join(line[1:] if line.startswith(' ') else line for line in branch.splitlines(True))+'\n'+arrays[tail:]
 code=code.replace("for cid in fm['canonical_ids']:","for cid in [c for c in fm['canonical_ids'] if (c not in fm['reused_references'])=="+str(is_new)+"]:")
 if is_new:
  code=code.replace('len(cache)==5','len(cache)==0').replace('reused=40','reused=0')
 else:
  start=code.index("for e in [e for e in ev if e['fold']==f]:");end=code.index('assert len(new)==275',start)
  code=code[:start]+code[end:];code=code.replace('len(new)==275','len(new)==0').replace('new=275','new=0')
 return code
calls=[]
parts=[('freeze',freeze)]+[(f+'_'+kind,branch_only(branch,is_new).replace('f=FOLD;',"f="+repr(f)+';')) for f in ('C','D') for kind,branch,is_new in [('new275',new_branch,True),('reused40',reused_branch,False)]]
for phase,code in parts:
 code=code.replace(',reference_files_rehashed=280,input_files_rehashed=315','')
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();py='/usr/bin/python3' if phase=='freeze' else '/home/jovyan/conda/envs/adapointr-mamba/bin/python3.10';cmd=shlex.join([py,'-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(phase,len(cmd.encode()));calls.append((phase,code,cmd))
O.mkdir(exist_ok=False)
for phase,code,cmd in calls:
 (O/(phase+'_readonly_source.py')).write_text(code,encoding='utf-8');x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','50','--',cmd],capture_output=True,timeout=60)
 for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
  with (O/(phase+'_'+k+'.bin')).open('xb') as fp:fp.write(b)
 if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
 with (O/(phase+'_receipt_v1.json')).open('x',encoding='utf-8') as fp:json.dump(j,fp,indent=2)
 print(phase,j['status'])
