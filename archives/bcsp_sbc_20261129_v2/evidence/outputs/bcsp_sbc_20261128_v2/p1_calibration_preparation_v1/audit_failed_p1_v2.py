"""Formal read-only failed P1 freeze, followed by independent scalar recalculation."""
from pathlib import Path
import base64,hashlib,json,math,subprocess,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'post_CUDA_failure_freeze_audit_v2'
H='84a5e35eeb6a2b9f6bd747b224a5c714306650c0ee3e781ce36e7bef63d3707c'
WSL=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def save(n,v):
    with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False)
def probe(code,name):
    code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)\n"+code
    compile(code,'<P1-failure-freeze-readonly>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"';assert len(cmd.encode())<=2048
    (OUT/(name+'_probe.py')).write_text(code,encoding='utf-8')
    p=subprocess.run(WSL+['exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
    if p.returncode:
        save(name+'_failure.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace')[-2000:],stderr=p.stderr.decode('utf-8','replace')[-2000:]));raise RuntimeError('audit probe failed; no retry')
    v=json.loads(p.stdout);save(name+'.json',v);return v
def main():
    qp=HERE/'SBC_P1_calibration_execution_request_mt93wz_v1.json';assert rec(qp)['sha256']==H;q=load(qp)
    mp=HERE/'transport_mt93wz_v1/SBC_P1_calibration_mt93wz_install_mapping_v1.json';m=load(mp)
    assert rec(mp)['sha256']=='1e173014c53714f4ecdfe3f536be30767cdc583290df6a23f69e169ca25c39fe'
    prior=load(HERE/'CUDA_execution_attempt_v1/failure_receipt_v1.json');assert prior['request_sha256']==H and prior['stage']=='D_unique_foreground_P1'
    OUT.mkdir();(OUT/'downloaded').mkdir()
    def snapshot(name):
        code='''import json,hashlib,stat
from pathlib import Path
root=Path(ROOT);install=Path(INSTALL)
def clean(p):
 assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 return p
files=[];dirs=[];total=0
for p in [root,*root.rglob('*')]:
 clean(p);s=p.lstat()
 assert s.st_uid==1000
 if stat.S_ISDIR(s.st_mode):dirs.append(dict(path=str(p.relative_to(root)),mtime_ns=s.st_mtime_ns))
 else:
  assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and len(files)<200 and s.st_size<=16777216
  total+=s.st_size;assert total<=67108864
  files.append(dict(path=str(p.relative_to(root)),bytes=s.st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),mtime_ns=s.st_mtime_ns))
assert sorted(p.name for p in install.iterdir())==NAMES
live=[]
for p in Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:b=(p/'cmdline').read_bytes().split(bytes([0]))
 except (FileNotFoundError,PermissionError,ProcessLookupError):continue
 if any(x.decode('utf-8','replace') in WORKERS for x in b):live.append(int(p.name))
assert not live
print(json.dumps(dict(files=sorted(files,key=lambda x:x['path']),directories=sorted(dirs,key=lambda x:x['path']),total_bytes=total,live_worker_pids=live)))
'''
        names=sorted([Path(r['target']).name for r in m['files']]+[Path(p).name for p in q['control_paths'][1:]])
        for k,v in dict(ROOT=repr(q['output']),INSTALL=repr(q['install_root']),NAMES=repr(names),WORKERS=repr([q['bindings'][k]['path'] for k in ('worker','launcher')])).items():code=code.replace(k,v)
        return probe(code,name)
    first=snapshot('snapshot_before');observed={r['path']:r for r in first['files']}
    assert set(observed)=={'events.jsonl','failure.json'} and 'completion.json' not in observed
    for name in ('events.jsonl','failure.json'):
        target=OUT/'downloaded'/name;win=str(target.resolve()).replace('\\','/');dest='/mnt/'+win[0].lower()+win[2:]
        p=subprocess.run(WSL+['get','--timeout','25',q['output']+'/'+name,dest],capture_output=True,timeout=35)
        assert p.returncode==0,p.stderr
        r=rec(target);assert (r['bytes'],r['sha256'])==(observed[name]['bytes'],observed[name]['sha256'])
    rows=[dict(path=r['target'],bytes=r['bytes'],sha256=r['sha256'],kind='installed') for r in m['files']]
    rows += [dict(r,kind='reused') for r in q['reused_assets']]
    rows += [dict(m['upload'],kind='upload')]
    for suffix in ('.sha256','.size'):
        p=HERE/'transport_mt93wz_v1'/(Path(m['upload']['path']).name+suffix);rows.append(dict(rec(p),path=m['upload']['path']+suffix,kind='checksum'))
    for remote in q['control_paths'][1:]:
        p=HERE/'CUDA_execution_attempt_v1'/Path(remote).name;rows.append(dict(rec(p),path=remote,kind='control'))
    assert len(rows)==227;results=[]
    for i in range(0,len(rows),8):
        code='''import json,hashlib,stat
from pathlib import Path
out=[]
for r in ROWS:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 if r['kind'] in ('installed','control'):assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
'''.replace('ROWS',repr(rows[i:i+8]))
        results.extend(probe(code,'hash_batch_%02d'%(i//8)))
        print('FROZEN_HASHES',len(results),'/',len(rows),flush=True)
    second=snapshot('snapshot_after');assert first==second
    events=[json.loads(line) for line in (OUT/'downloaded/events.jsonl').read_text().splitlines()];failure=load(OUT/'downloaded/failure.json')
    calls=[r for r in events if r['event']=='call'];actual={k:0 for k in q['counts']}
    for r in calls:
        actual[r['kind']]+=1;assert r['counts']==actual and all(v<=q['counts'][k] for k,v in actual.items())
    assert actual==dict(full_forward=20,native_FC_calls=20,extra_FC_forward=7,autograd_grad=23,backward=0,optimizer_step=0)
    lock=load(HERE/'P1_fixed40_batches_v1.json');cal=[r['record'] for r in events if r['event']=='calibration_batch'];assert len(cal)==5
    for i,r in enumerate(cal):
        assert r['batch_index']==i and r['batch']==lock['batches'][i]
        assert abs(r['L0']-r['coarse_cd']-r['dense_cd'])<=1e-6
        for a in ('H','B','S','L0_gradient'):
            assert math.isfinite(r[a]['grad_FC']) and math.isfinite(r[a]['grad_P'])
            assert set(r[a]['parameters'])=={'decode_head.layer.fc1.weight','decode_head.layer.fc1.bias','decode_head.layer.fc2.weight','decode_head.layer.fc2.bias'}
            assert sum(v['numel'] for v in r[a]['parameters'].values())==442976
    assert failure['status']=='FAILED_STOP_NO_RETRY' and failure['request_sha256']==H and 'weighted loss/gradient ceiling failed' in failure['traceback']
    assert 'coefficients=loss.freeze_lambdas(rows)' in failure['traceback']
    resource=[r for r in events if r['event']=='resource'];assert resource
    for r in resource:
        assert r['used_MiB']<=q['resources']['device_used_MiB'] and r['rss_bytes']<=q['resources']['rss_bytes'] and r['disk_free_bytes']>=q['resources']['minimum_disk_bytes'] and r['output_bytes']<=q['resources']['output_bytes']
        if r['torch_peak_allocated_bytes'] is not None:assert r['torch_peak_allocated_bytes']<=q['resources']['torch_peak_bytes']
    assert len([r for r in events if r['event']=='failure'])==1 and not any(r['event'] in ('lambda_frozen','timing_arm','resource_failure') for r in events)
    auth=load(HERE/'CUDA_execution_attempt_v1/authorization_v1.json');rt=load(HERE/'CUDA_execution_attempt_v1/runtime_v1.json')
    assert auth['request_sha256']==H and auth['explicit_user_authorization'] and rt['request_sha256']==H and rt['authorization_sha256']==rec(HERE/'CUDA_execution_attempt_v1/authorization_v1.json')['sha256']
    save('formal_failure_freeze_receipt_v1.json',dict(status='FORMAL_READONLY_FAILED_P1_FREEZE_AUDIT_PASS',request_sha256=H,
        failure_is_success=False,installed_files_verified=7,reused_files_verified=215,total_files_fresh_hashed=227,
        output_files=['events.jsonl','failure.json'],output_snapshots_identical=True,live_workers=0,control_hash_chain_verified=True,
        actual_counts=actual,calibration_batches=5,resource_records=len(resource),max_torch_peak_bytes=max(r['torch_peak_allocated_bytes'] or 0 for r in resource),
        numeric_and_native_checks='Execution reached calibration gate after earlier inline checks; detailed numeric/native records were not persisted before failure.',
        state_RNG_limitation='No terminal full-model state/RNG fingerprint was persisted on failure. Zero step follows recorded calls and frozen no-optimizer code, not an independent post-failure tensor comparison.',
        admitted=False,lambda_frozen=False,timing_completed=False,remote_writes=0,new_forward_calls=0,new_training_updates=0))
    save('frozen_five_calibration_batches_v1.json',dict(request_sha256=H,records=cal))
    analyse(cal)
    save('evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(OUT.rglob('*')) if p.is_file()],self_included=False))
    print(json.dumps(dict(status='FORMAL_FAILED_P1_FREEZE_PASS_AND_RECALCULATION_COMPLETE',counts=actual,resources=len(resource))))
def analyse(cal):
    ratios={a:[] for a in ('H','B','S')}
    for i,r in enumerate(cal):
        assert min(r[k] for k in ('L0','grad_L0_FC','grad_L0_P'))>1e-12
        for a in ratios:ratios[a].append(dict(batch_index=i,loss=r[a]['value']/r['L0'],FC=r[a]['grad_FC']/r['grad_L0_FC'],P=r[a]['grad_P']/r['grad_L0_P']))
    def ceiling(n,v):return n/v if v>0 else math.inf
    def choose(arms):return min(.1,ceiling(.2,max(r['loss'] for a in arms for r in ratios[a])),ceiling(.25,max(r['FC'] for a in arms for r in ratios[a])))
    lh,lb=choose(['H']),choose(['B','S']);result=[]
    for a in ratios:
        lam=lh if a=='H' else lb;weighted=[dict(batch_index=r['batch_index'],loss=lam*r['loss'],FC=lam*r['FC'],P=lam*r['P']) for r in ratios[a]]
        violations=[]
        for r in weighted:
            for k,limit in [('loss',.2),('FC',.25),('P',.5)]:
                if r[k]>limit+1e-12:violations.append(dict(batch_index=r['batch_index'],metric=k,value=r[k],limit=limit,excess=r[k]-limit))
        result.append(dict(arm=a,reconstructed_candidate_lambda=lam,not_a_frozen_or_authorized_lambda=True,ratios=ratios[a],weighted=weighted,
            max_weighted={k:max(r[k] for r in weighted) for k in ('loss','FC','P')},effective_FC_batches=sum(r['FC']>=.02 for r in weighted),violations=violations))
    assert any(r['violations'] for r in result)
    save('independent_calibration_ceiling_recalculation_v1.json',dict(status='INDEPENDENT_SCALAR_RECALCULATION_COMPLETE_NO_THRESHOLD_CHANGE',request_sha256=H,
        lambda_H_candidate=lh,lambda_band_candidate=lb,formula='min(.10,.20/max loss ratio,.25/max FC gradient ratio); P-gradient ceiling is a separate .50 protection gate',
        arms=result,conclusion='Use concrete violating rows; no epsilon, threshold, lambda formula or training setting changed.',GPU_calls=0,forward_calls=0))
if __name__=='__main__':main()
