"""Formal failure freeze + AST-only seed contract review. No model import or run."""
from pathlib import Path
import ast,base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=HERE/'failed_pilot_freeze_audit_v1'
H='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f'
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,v):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2)
def probe(code,name):
    code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)\n"+code
    compile(code,'<readonly-failed-pilot-audit>','exec')
    payload=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+payload+'\')))"'
    assert len(cmd.encode())<=2048
    (OUT/(name+'_probe.py')).open('x',encoding='utf-8').write(code)
    p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
    if p.returncode:
        save(name+'_failure.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace')[-2500:],stderr=p.stderr.decode('utf-8','replace')[-2500:]))
        raise RuntimeError('read-only audit failed; no retry')
    r=json.loads(p.stdout);save(name+'.json',r);return r
def main():
    mp=HERE/'transport_mt93wz_v1/SBC_P0b_pilot15_mt93wz_install_mapping_v1.json'
    assert sha(mp.read_bytes())=='3f7451cec988f9bcae933ea522ba3c8d0b24f8fb693f6004b47a429e2f2c71c2'
    m=json.loads(mp.read_bytes());qp=HERE/'SBC_P0b_pilot15_execution_request_mt93wz_v1.json'
    assert sha(qp.read_bytes())==H;q=json.loads(qp.read_bytes())
    OUT.mkdir(exist_ok=False)
    def artifacts(name):
        code='''import json,stat,hashlib,base64,time
from pathlib import Path
root=Path(OUTPUT);assert root.is_dir() and root.resolve(strict=True)==root
todo=[root];files=[];dirs=[];total=0;nodes=0;start=time.monotonic()
while todo:
 p=todo.pop();nodes+=1;assert nodes<=2048 and time.monotonic()-start<15
 assert not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert s.st_uid==1000
 if stat.S_ISDIR(s.st_mode):dirs.append(str(p.relative_to(root)));todo.extend(p.iterdir())
 else:
  assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
  total+=s.st_size;assert total<=2147483648
  h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  files.append(dict(relative_path=str(p.relative_to(root)),bytes=s.st_size,sha256=h.hexdigest(),mtime_ns=s.st_mtime_ns))
p=root/'events.jsonl';assert p.stat().st_size<=1048576;b=p.read_bytes()
print(json.dumps(dict(files=sorted(files,key=lambda x:x['relative_path']),directories=sorted(dirs),total_bytes=total,events_base64=base64.b64encode(b).decode(),completion_exists=os.path.lexists(root/'completion.json'))))
'''.replace('OUTPUT',repr(q['output']))
        return probe(code,name)
    before=artifacts('failure_artifacts_before')
    code='''import json,time
from pathlib import Path
needle=NEEDLE.encode();hits=[];denied=0;raced=0;scanned=0;total=0;start=time.monotonic()
paths=list(Path('/proc').iterdir());assert len(paths)<8192
for p in paths:
 if not p.name.isdigit() or int(p.name)==os.getpid():continue
 assert time.monotonic()-start<10;scanned+=1
 try:
  with (p/'cmdline').open('rb') as f:b=f.read(65537)
  assert len(b)<=65536;total+=len(b);assert total<=8388608
  if needle in b:hits.append(dict(pid=int(p.name),status=[x for x in (p/'status').read_text().splitlines() if x.startswith(('Name:','State:','PPid:','Uid:'))]))
 except PermissionError:denied+=1
 except (FileNotFoundError,ProcessLookupError):raced+=1
print(json.dumps(dict(scope='current container visible procfs',hits=hits,denied=denied,raced=raced,scanned=scanned)))
'''.replace('NEEDLE',repr(q['bindings']['worker']['path']))
    processes=probe(code,'worker_processes')
    rows=[dict(path=r['target'],bytes=r['bytes'],sha256=r['sha256'],kind='installed') for r in m['files']]
    rows += [dict(path=p,**r,kind='reused') for p,r in m['reused_assets'].items()]
    for index,name in enumerate(('authorization_v1.json','runtime_v1.json'),1):
        p=HERE/'pilot_execution_attempt_v1'/name;b=p.read_bytes()
        rows.append(dict(path=q['control_paths'][index],bytes=len(b),sha256=sha(b),kind='control'))
    results=[]
    for i in range(0,len(rows),5):
        code='''import json,stat,hashlib
from pathlib import Path
rows=ROWS;out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind'] in ('installed','control'):assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
'''.replace('ROWS',repr(rows[i:i+5]))
        results.extend(probe(code,'hash_batch_%02d'%(i//5)))
    after=artifacts('failure_artifacts_after');assert after==before
    events_raw=base64.b64decode(after['events_base64']);(OUT/'frozen_events.jsonl').open('xb').write(events_raw)
    events=[json.loads(line) for line in events_raw.splitlines()]
    assert not after['completion_exists'] and not [r for r in after['files'] if r['relative_path'].endswith('.npz')]
    failures=[e for e in events if e.get('event')=='failure'];assert len(failures)==1
    assert 'registered seed' in failures[0]['traceback'] and not [e for e in events if e.get('event') in ('call_start','case_complete','resource_failure')]
    assert not processes['hits'] and processes['denied']==0
    # AST-only reconstruction of the exact seed-membership rewrite; no function execution.
    contract=json.loads((HERE.parent/'p0a_readonly_v1/FC_and_actual_L0_static_contract_v1.json').read_bytes())
    lookup={r['key']:Path(r['path']) for r in contract['source_bindings']}
    seeded=lookup['prime_seeded_parent'];oasg=lookup['oasg_entry']
    prefix=ROOT/'outputs/bcsp_rbss_20261126_v2/p0b_prefix16_v1/rbss_prefix16_v1.py'
    assert sha(seeded.read_bytes())==q['parent']['implementation']['prime_seeded_parent']['sha256']
    assert sha(oasg.read_bytes())==q['parent']['implementation']['oasg_entry']['sha256']
    assert sha(prefix.read_bytes())==q['bindings']['prefix']['sha256']
    seed_ast=ast.parse(seeded.read_bytes());build=next(n for n in seed_ast.body if isinstance(n,ast.FunctionDef) and n.name=='_build')
    original_guard=build.body[0];assert isinstance(original_guard,ast.If)
    membership=next(n for n in ast.walk(original_guard.test) if isinstance(n,ast.Compare) and isinstance(n.ops[0],ast.NotIn))
    original_seeds=ast.literal_eval(membership.comparators[0])
    p_ast=ast.parse(prefix.read_bytes())
    initial=next(n for n in p_ast.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='INITIALIZATIONS' for t in n.targets))
    pairs=ast.literal_eval(initial.value);effective_seeds=tuple(seed for seed,head in pairs)
    builder=next(n for n in p_ast.body if isinstance(n,ast.FunctionDef) and n.name=='seed_builder')
    builder_text=ast.get_source_segment(prefix.read_text(),builder)
    assert 'guard.elts = [ast.Constant(seed) for seed, _ in INITIALIZATIONS]' in builder_text
    assert original_seeds==(2026112101,2026112102) and effective_seeds==(2026112701,2026112801)
    assert 2026112102 in original_seeds and 2026112102 not in effective_seeds
    save('constructor_seed_contract_review_v1.json',dict(status='EXACT_SEED_GUARD_REWRITE_INCOMPATIBILITY_IDENTIFIED',
        constructor_requested_seed=2026112102,head_seed=2026112402,variant='M0',
        original_seeded_parent_allowed=original_seeds,RBSS_specific_rewritten_allowed=effective_seeds,
        cause='Reused RBSS diagnostic seed_builder rewrites the original allowed tuple to RBSS INITIALIZATIONS; requested donor seed is then rejected.',
        variant_is_correct=True,original_seed_is_registered=True,checkpoint_corruption_evidence=False,
        mechanism='AST-only source inspection plus frozen remote source hashes and actual failure traceback; no constructor/model call.',
        sources=[dict(path=str(p.resolve()),sha256=sha(p.read_bytes())) for p in (seeded,prefix,oasg)],
        test_gap='Previous complete-run CPU fixture replaced prefix.build_model with a fake builder; it did not exercise the real seed_builder transformation.',
        proposed_limited_revision='Use an isolated SBC constructor adapter honoring the original registered donor seed; retain model topology and strict final checkpoint loading. Do not alter historical RBSS or original parent sources.',
        not_authorized_or_implemented='No revision, regression, new request or rerun in this audit.'))
    receipt=dict(status='FORMAL_READONLY_FAILURE_FREEZE_AUDIT_PASS',request_sha256=H,
        installed_hashes_verified=21,reused_hashes_verified=69,control_hashes_verified=2,
        artifact_snapshots_identical=True,artifact_files=len(after['files']),completion_absent=True,case_cache_files=0,
        visible_worker_processes=0,process_scope=processes['scope'],
        actual_event_counts={name:sum(e.get('event')==name for e in events) for name in ('resource','failure','call_start','case_complete','resource_failure')},
        full_forward_calls=0,cache_FC_replays=0,loss_calls=0,backward_calls=0,optimizer_steps=0,
        count_evidence='No case call_start events or caches; exact source stops in constructor first guard before checkpoint torch.load and the case loop; actual returned stack agrees.',
        weight_file_hash_verified=True,checkpoint_torch_load_not_reached=True,
        state_RNG_restoration='NOT_APPLICABLE_NOT_PROVEN: mother model was not constructed/loaded; no completed-state fingerprint exists.',
        scientific_status='PILOT_NOT_COMPLETED_NOT_A_NEGATIVE_ACCURACY_OR_SUPPORT_RESULT',
        old_request_consumed=True,retry_performed=False,remote_writes=0,code_modified=False,
        next='Separately authorize isolated constructor compatibility revision, real seed-builder CPU regression, and new hash-bound request with fresh control/output paths.')
    save('formal_failure_freeze_receipt_v1.json',receipt)
    save('evidence_sha256_index_v1.json',dict(files=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
    print(json.dumps(dict(status=receipt['status'],case_forwards=0,replays=0,seed_rewrite_root_cause=True,remote_writes=0)))
if __name__=='__main__':main()
