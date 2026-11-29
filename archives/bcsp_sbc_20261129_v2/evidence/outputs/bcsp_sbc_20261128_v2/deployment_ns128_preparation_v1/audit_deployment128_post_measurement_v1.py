"""Independent read-only measurement freeze: stdlib remote reads, local arithmetic only."""
from pathlib import Path
import base64,datetime,hashlib,json,math,subprocess,traceback,zlib
import numpy as np

D=Path(__file__).resolve().parent;E=D/'post_measurement_freeze_audit_v1'
H='418eeb006b144d9fa25b1fd6d860f056982428c49c0304be3fe4d118491b7de7'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
def save(n,v):
 with (E/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def equal(a,b):
 if isinstance(a,dict):assert set(a)==set(b);[equal(a[k],b[k]) for k in a]
 elif isinstance(a,list):assert len(a)==len(b);[equal(x,y) for x,y in zip(a,b)]
 elif isinstance(a,(float,int)) and not isinstance(a,bool):assert math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12),(a,b)
 else:assert a==b,(a,b)
qpath=D/'SBC_NS_deployment128_execution_request_vtsubp_v1.json';assert rec(qpath)['sha256']==H;q=load(qpath);i=q['identity'];root=q['output']
COMMON=f'''import os,socket,sys,stat,json,hashlib
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])=={(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])!r}
def read(name):
 p=Path(name);a=p.lstat();assert p.resolve(strict=True)==p and stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size<=536870912
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 z=p.lstat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
 return [a.st_size,h.hexdigest()]
'''
def probe(code,name):
 source=COMMON+code;compile(source,'<deployment-post-measurement-readonly>','exec');blob=base64.b64encode(zlib.compress(source.encode(),9)).decode()
 cmd=i['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+blob+'\')))"';assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
 p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','30','--',cmd],capture_output=True,timeout=40)
 r=dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace'),command_bytes=len(cmd.encode()),source_sha256=sha(source.encode()));save(name+'_transport.json',r)
 assert p.returncode==0,(name,p.returncode,r['stdout'][:1800]);v=json.loads(r['stdout']);save(name+'.json',v);return v
def fetch(n):
 r=probe(f"p=Path({(root+'/'+n)!r});assert p.stat().st_size<=2097152\nprint(json.dumps(dict(raw=p.read_text(),fingerprint=read(str(p)))))",n.replace('.','_'))
 b=r['raw'].encode();assert [len(b),sha(b)]==r['fingerprint']
 with (E/(n+'.frozen_copy')).open('xb') as f:f.write(b)
 return b
INVENTORY=f'''out=Path({root!r});installed=Path({q['install_root']!r})
live=[]
for p in Path('/proc').iterdir():
 if p.name.isdecimal() and int(p.name)!=os.getpid():
  try:c=(p/'cmdline').read_bytes().split(b'\\0')
  except (PermissionError,FileNotFoundError,ProcessLookupError):continue
  if {q['bindings']['worker']['path'].encode()!r} in c or ({q['bindings']['launcher']['path'].encode()!r} in c and {q['control_paths'][0].encode()!r} in c):live.append(p.name)
assert not live
files={{}};dirs=[]
for p in sorted(out.rglob('*')):
 assert not p.is_symlink() and p.resolve()==p
 if p.is_dir():dirs.append(p.relative_to(out).as_posix())
 else:files[p.relative_to(out).as_posix()]=read(str(p))
assert len(files)<=8
print(json.dumps(dict(files=files,dirs=dirs,installed={{p.name:read(str(p)) for p in sorted(installed.iterdir())}},worker_launcher_absent=True)))
'''
def main():
 E.mkdir(exist_ok=False);exit=load(D/'measurement_execution_attempt_v1/execution_call_receipt_v1.json')
 assert exit['status']=='UNIQUE_DEPLOYMENT128_CALL_EXIT_ZERO_AWAITING_FORMAL_MEASUREMENT_FREEZE_AUDIT' and exit['request_sha256']==H
 first=probe(INVENTORY,'inventory_before');assert set(first['files'])==set(q['expected_outputs']) and len(first['files'])==7
 assert set(first['dirs'])=={'TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'}
 mapping=load(D/'transport_vtsubp_v1/SBC_NS_deployment128_vtsubp_install_mapping_v1.json')
 for r in mapping['files']:assert first['installed'][r['member']]==[r['bytes'],r['sha256']]
 assert set(first['installed'])=={r['member'] for r in mapping['files']}|{Path(p).name for p in q['control_paths'][1:]}
 blobs={n:fetch(n) for n in q['expected_outputs']}
 for n,b in blobs.items():assert [len(b),sha(b)]==first['files'][n]
 done=json.loads(blobs['completion.json']);started=json.loads(blobs['started.json']);counts=dict(forward=128,warmup_forward=8,measured_forward=120,loss=0,backward=0,optimizer_step=0,extra_FC_replay=0)
 assert done['status']=='DEPLOYMENT128_COMPLETE_AWAITING_FORMAL_FREEZE' and done['counts']==started['counts']==q['counts']==counts and done['request_sha256']==started['request_sha256']==H
 assert started['identity']==i and done['original_training_to_inference_same_GPU_criterion_met'] is False and 0<done['seconds']<=q['resources']['wall_seconds']
 scope=load(D/'SBC_NS_deployment128_scope_v2.json');ids=scope['case_ids'];assert len(ids)==len(set(ids))==10
 schedule=[];warm=set();block=0
 for pi,path in enumerate(('cold_CPU_to_GPU','hot_GPU_input')):
  for repeat in range(3):
   for arm in (('N','S') if (pi+repeat)%2==0 else ('S','N')):
    block+=1
    if (path,arm) not in warm:
     for w in range(2):schedule.append(dict(index=len(schedule)+1,block=block,path=path,arm=arm,case_id=ids[0],warmup=True,repeat=w))
     warm.add((path,arm))
    for cid in ids:schedule.append(dict(index=len(schedule)+1,block=block,path=path,arm=arm,case_id=cid,warmup=False,repeat=repeat))
 assert schedule==scope['schedule'] and len(schedule)==128
 events=[json.loads(l) for l in blobs['events.jsonl'].splitlines()];rows=[json.loads(l) for l in blobs['measurements.jsonl'].splitlines()];assert len(events)==256 and len(rows)==128
 resources=[json.loads(l) for l in blobs['resources.jsonl'].splitlines()];limits=q['resources'];assert len(resources)>=128
 for r in resources:
  assert 0<=r['seconds']<=limits['wall_seconds'] and r['rss_bytes']<=limits['rss_bytes'] and r['used_MiB']<=limits['device_used_MiB'] and r['disk_free_bytes']>=limits['minimum_disk_bytes'] and r['output_bytes']<=limits['output_bytes']
  if r['torch_peak_allocated_bytes'] is not None:assert r['torch_peak_allocated_bytes']<=limits['torch_peak_bytes']
 peakrows=[r for r in resources if r['torch_peak_allocated_bytes'] is not None];assert len(peakrows)==128
 for j,(meta,r) in enumerate(zip(schedule,rows)):
  assert {k:r[k] for k in meta}==meta
  assert events[2*j]==dict(event='forward_claim',**meta) and events[2*j+1]==dict(event='forward_complete',index=j+1)
  assert math.isfinite(r['seconds']) and r['seconds']>0
  assert 0<=r['resident_allocated_bytes']<=r['peak_allocated_bytes']<=r['peak_reserved_bytes']
  assert 0<=r['resident_reserved_bytes']<=r['peak_reserved_bytes'] and r['peak_allocated_bytes']<=limits['torch_peak_bytes']
  assert r['post_forward_resources']==peakrows[j] and r['post_forward_resources']['torch_peak_allocated_bytes']==r['peak_allocated_bytes']
  assert set(r['output_sha256'])==set(r['repeat_max_abs_normalized'])=={'coarse','prediction'}
  assert all(isinstance(h,str) and len(h)==64 and set(h)<=set('0123456789abcdef') for h in r['output_sha256'].values())
  assert all(math.isfinite(v) and 0<=v<=1e-6 for v in r['repeat_max_abs_normalized'].values())
 repeat_hash_identical=all(len({r['output_sha256'][k] for r in rows if r['arm']==a and r['case_id']==c})==1 for a in ('N','S') for c in ids for k in ('coarse','prediction'))
 coarse_hash_identical=all(len({r['output_sha256']['coarse'] for r in rows if r['case_id']==c})==1 for c in ids)
 # Actual arrays are not re-generated. Saved hashes prove identity if identical;
 # otherwise only the frozen recorded1e-6 checks are claimed.
 fp=json.loads(blobs['model_state_fingerprints.json']);assert fp['actual_forwards']==128 and fp['before']==fp['after'] and set(fp['before'])=={'N','S'}
 for arm,v in fp['before'].items():
  assert set(v)=={'state','buffers','modes','requires_grad','rng'} and not any(v['modes'].values()) and not any(v['requires_grad'].values())
  assert sha(json.dumps(v['state'],sort_keys=True,separators=(',',':')).encode())==scope['full_state_map_sha256'][arm]
  assert len(v['rng'])==64 and fp['setup'][arm]['parameters']==39907012 and fp['setup'][arm]['CPU_construct_load_seconds']>0
 assert len(fp['residency'])==12
 for b,r in enumerate(fp['residency'],1):
  meta=next(x for x in schedule if x['block']==b);assert (r['block'],r['arm'],r['path'])==(b,meta['arm'],meta['path']) and r['excluded_GPU_model_transfer_seconds']>=0
 summary=json.loads(blobs['timing_summary.json']);assert summary['counts']==counts and summary['status']=='MEASUREMENTS_COMPLETE_AWAITING_FORMAL_FREEZE' and summary['original_training_to_inference_same_GPU_criterion_met'] is False
 rebuilt={};checks={}
 for path in ('cold_CPU_to_GPU','hot_GPU_input'):
  rebuilt[path]={}
  for arm in ('N','S'):
   group=[r for r in rows if r['path']==path and r['arm']==arm and not r['warmup']];assert len(group)==30
   assert all(sorted(r['repeat'] for r in group if r['case_id']==cid)==[0,1,2] for cid in ids)
   values=np.array([r['seconds'] for r in group],np.float64)
   rebuilt[path][arm]=dict(samples=30,cases=10,P50_seconds=float(np.percentile(values,50)),P95_seconds=float(np.percentile(values,95)),minimum_seconds=float(values.min()),maximum_seconds=float(values.max()),peak_allocated_bytes=max(r['peak_allocated_bytes'] for r in group),peak_reserved_bytes=max(r['peak_reserved_bytes'] for r in group),sampled_post_forward_SMI_used_MiB_max=max(r['post_forward_resources']['used_MiB'] for r in group),resident_allocated_bytes_min=min(r['resident_allocated_bytes'] for r in group),resident_allocated_bytes_max=max(r['resident_allocated_bytes'] for r in group))
  n,s=rebuilt[path]['N'],rebuilt[path]['S'];p50=s['P50_seconds']/n['P50_seconds'];p95=s['P95_seconds']/n['P95_seconds'];extra=s['peak_allocated_bytes']-n['peak_allocated_bytes']
  checks[path]=dict(P50_ratio=p50,P50_ratio_max=1.10,P50_pass=p50<=1.10,P95_ratio=p95,P95_ratio_max=1.15,P95_pass=p95<=1.15,peak_allocated_extra_bytes=extra,peak_allocated_extra_bytes_max=16*1024**2,peak_pass=extra<=16*1024**2)
 equal(rebuilt,summary['groups']);equal(checks,summary['threshold_checks']);assert summary['all_preregistered_timing_thresholds_pass']==all(v['P50_pass'] and v['P95_pass'] and v['peak_pass'] for v in checks.values())
 controls=probe(f"paths={q['control_paths'][1:]!r}\nprint(json.dumps([dict(path=p,raw=Path(p).read_text(),fingerprint=read(p)) for p in paths]))",'authorization_runtime')
 for r in controls:assert [len(r['raw'].encode()),sha(r['raw'].encode())]==r['fingerprint'] and first['installed'][Path(r['path']).name]==r['fingerprint']
 auth=json.loads(controls[0]['raw']);rt=json.loads(controls[1]['raw']);assert auth['request_sha256']==H and auth['explicit_user_authorization'] is True and H in auth['user_authorization_text']
 assert rt==dict(schema='bcsp-development-runtime-v1',request_sha256=H,authorization_sha256=sha(controls[0]['raw'].encode()))
 got=probe(f"q=json.loads(Path({q['control_paths'][0]!r}).read_bytes());assert read(q['control_paths'][0])[1]=={H!r}\nr=q['reused_assets'];assert len(r)==71\nprint(json.dumps([dict(path=x['path'],fingerprint=read(x['path'])) for x in r]))",'fresh71_reused_assets')
 assert got==[dict(path=r['path'],fingerprint=[r['bytes'],r['sha256']]) for r in q['reused_assets']]
 gpu=probe("import subprocess\nr=subprocess.run(['nvidia-smi','--query-gpu=uuid,name,driver_version,memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8);assert r.returncode==0\nprint(json.dumps(r.stdout.strip()))",'current_GPU_identity')
 assert [v.strip() for v in gpu.split(',')]==[i['gpu_uuid'],i['gpu_name'],i['driver_version'],str(i['total_MiB'])]
 after=probe(INVENTORY,'inventory_after');assert first==after
 save('independent_timing_reconstruction_v1.json',dict(groups=rebuilt,threshold_checks=checks,all_preregistered_timing_thresholds_pass=summary['all_preregistered_timing_thresholds_pass']))
 receipt=dict(status='FORMAL_READONLY_DEPLOYMENT128_POST_MEASUREMENT_FREEZE_AUDIT_PASS',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),request_sha256=H,identity=i,counts=counts,output_files=7,output_hashes=first['files'],installed_and_control_files=6,reused_assets_fresh_hash_verified=71,all_output_and_reused_hashes_verified=True,inventory_before_after_identical=True,full128_schedule_and256_events_verified=True,all120_measured_samples_preserved=True,independent_P50_P95_allocated_reserved_SMI_reconstruction=True,state_buffers_modes_requires_grad_combined_RNG_unchanged=True,N_S_full_state_maps_match_frozen_checkpoints=True,repeat_output_hash_identity=repeat_hash_identical,common_N_S_coarse_output_hash_identity=coarse_hash_identical,frozen_recorded_numerical_bound_verified=True,recorded_resource_samples=len(resources),all_recorded_resources_pass=True,exit_code=0,no_live_worker_launcher=True,original_training_to_inference_same_GPU_criterion_met=False,cross_device_deviation_retained=True,remote_writes=0,model_imports=0,new_forward_calls=0,repeated_timing=False,gate_decision_performed_in_audit=False,limitations=['Synchronization boundaries are verified by exact frozen source and prior CPU contract tests; this read-only audit does not replay GPU execution','SMI maxima are sampled occupancy maxima, not guaranteed instantaneous hardware peaks','Model loading/switching and output checks are excluded from native timing and separately recorded','Historical training-through-inference sameGPU condition remains unmet despite accepted device deviation'])
 save('formal_post_measurement_freeze_receipt_v1.json',receipt);save('evidence_sha256_index_v1.json',{p.name:rec(p) for p in sorted(E.iterdir()) if p.is_file()})
 print(json.dumps(dict(status=receipt['status'],calls=128,warmup=8,measured=120,resource_samples=len(resources),repeat_hash_identity=repeat_hash_identical,coarse_hash_identity=coarse_hash_identical,new_forward_calls=0)))
if __name__=='__main__':
 try:main()
 except BaseException:
  if E.is_dir() and not (E/'audit_failure_v1.json').exists():save('audit_failure_v1.json',dict(status='READONLY_POST_MEASUREMENT_AUDIT_FAILED_STOP',traceback=traceback.format_exc(),new_forward_calls=0,remote_writes=0))
  raise
