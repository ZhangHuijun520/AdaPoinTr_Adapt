"""Prepare the C-fold paired Native prediction without running it."""
import ast
import base64
import copy
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import shlex
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
P = ROOT/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1'
O = P/'c_native525_preparation_v1'
SBC = ROOT/'outputs/bcsp_sbc_20261128_v2/c1_native_nrhbs525_preparation_v1'
FOLD = ROOT/'outputs/cranial_bcsp_scq_foldC_training_preparation_20261113_v1/candidate_payload'
T = P/'t_c_pair_preparation_v1'
T_HASH = 'a696cca1cba3039dbc5b1622db65d53cf6555d49b8a708ffe35f55d71096b02e'
ARMS = 'NRSKT'
ENTRY = 'ncp_C_native525_v1.py'
SCOPE = 'NCP_NRSKT_C_native525_scope_v1.json'
MATRIX = 'NCP_C_four_arm_freeze_v1.json'
REQUEST = 'NCP_NRSKT_C_native525_execution_request_v1.json'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def rec(path, target=None):
    raw = path.read_bytes()
    return dict(path=target or str(path),bytes=len(raw),sha256=sha(raw))


def save(path, value):
    with path.open('x',encoding='utf-8') as f:
        json.dump(value,f,indent=2,ensure_ascii=False,allow_nan=False)


def stage_json(path,value):
    if path.exists():
        assert read(path)==value
    else:
        save(path,value)


def training():
    r=P/'r_c_final_preparation_v1/checkpoint_readback_revision_v6'
    folders=[r,*(P/(a.lower()+'_c_pair_preparation_v1') for a in 'SKT')]
    matrix={}
    current=None
    for a,folder in zip(ARMS[1:],folders):
        v=6 if a=='R' else 1
        p=folder/f'pending_request_v{v}/NCP_{a}_C_FC780_execution_request_v{v}.json'
        audit=folder/f'post_training_freeze_audit_v{v}'
        if a=='S':
            audit=audit/'verified_attempt_v2'
        audit=audit/f'formal_post_training_freeze_receipt_v{v}.json'
        q=read(p); e=read(audit)
        assert e['status'] in ('PASS_FORMAL_R_C_V6_POST_TRAINING_FREEZE',
                              f'PASS_FORMAL_{a}_C_POST_TRAINING_FREEZE')
        assert e['request_sha256']==rec(p)['sha256'] and q['arm']==a and q['fold']=='C'
        for k in ('initial','initial_rng','order','group_budget','capture','constructor'):
            assert current is None or current['bindings'][k]==q['bindings'][k]
        assert current is None or all(current[k]==q[k] for k in ('checkpoint','identity','lambda_band','lambda_NCP'))
        current=q
        rows=e['results']['outputs']
        assert rows['counts']==q['counts'] and rows['exit_code']==0
        matrix[a]=dict(audit=rec(audit),checkpoint=dict(rows['files']['ckpt-last.pth'],
            path=q['output']+'/ckpt-last.pth'),completion=dict(rows['files']['completion.json'],
            path=q['output']+'/completion.json'),counts=q['counts'],request_sha256=e['request_sha256'],
            rng_sha256=e['results']['initial_and_rng']['starting_rng_sha256'],
            batch_sha256=e['results']['order_and_counts']['batch_content_keys_sha256'])
    assert matrix['T']['request_sha256']==T_HASH
    assert len({m['rng_sha256'] for m in matrix.values()})==len({m['batch_sha256'] for m in matrix.values()})==1
    return current,matrix


def target_paths(q):
    project=q['parent']['project']
    root=project+'/third_party/bcsp_ncp_C_native525_20261201_v1'
    out=project+'/logs/cranial_bcsp_fullmamba/NCP_NRSKT_C_native525_o1g2ql_v1'
    return root,out,[root+'/'+n for n in (REQUEST,'Native525_C_authorization_v1.json','Native525_C_runtime_v1.json')]


def probe(name,source,timeout=35):
    prefix="import os,socket\nassert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000\n"
    source=prefix+source
    ast.parse(source)
    code=base64.b85encode(zlib.compress(source.encode(),9)).decode()
    cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c',
                   'import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(code)+')))'])
    assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
    print(name,len(cmd.encode()),flush=True)
    if '--static' in sys.argv:
        return None
    evidence=O/(name+'.json')
    if evidence.exists():
        return read(evidence)
    captured=O/(name+'_stdout.bin')
    if captured.exists():
        result=json.loads(next(line for line in captured.read_bytes().decode().splitlines()
                               if line.startswith(('{','['))))
        save(evidence,result)
        return result
    raw=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000',
                        'exec','--timeout',str(timeout),'--',cmd],capture_output=True,timeout=timeout+10)
    for key,data in [('stdout',raw.stdout),('stderr',raw.stderr)]:
        (O/(name+'_'+key+'.bin')).write_bytes(data)
    if raw.returncode:
        raise RuntimeError(raw.stdout.decode(errors='replace')+raw.stderr.decode(errors='replace'))
    result=json.loads(next(line for line in raw.stdout.decode().splitlines() if line.startswith(('{','['))))
    save(evidence,result)
    return result


TEMPLATE = '''
import json,hashlib as h
from pathlib import Path
def exact(r):
 p=Path(r['path']);assert p.is_file() and not any(x.is_symlink() for x in (p,*p.parents)),str(p)
 st=p.stat();assert st.st_size==r['bytes'],str(p);s=h.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):s.update(b)
 assert s.hexdigest()==r['sha256'],str(p)
 sn=p.stat();assert (st.st_ino,st.st_size,st.st_mtime_ns)==(sn.st_ino,sn.st_size,sn.st_mtime_ns)
 return p
'''


def readiness():
    q,matrix=training()
    root,out,controls=target_paths(q)
    old=read(SBC/'SBC_NRHBS_C_native525_execution_request_vtsubp_v1.json')
    fold=old['parent']['fold']; manifest=old['parent']['point_manifest']
    for p,r in [(FOLD/'fold_binding.json',fold),(FOLD/'manifest_8192.jsonl',manifest)]:
        assert rec(p,r['path'])==r
    if '--static' not in sys.argv:
        O.mkdir(exist_ok=True)
    legacy=read(SBC/'SBC_NRHBS_C_native525_scope_v2.json')
    dev_roots=[legacy['input_root'],q['parent']['project']+'/data/bcsp_geov1_foldc_8192_seed0_v1']
    probe('development_inputs',TEMPLATE+f'''
fold=json.loads(exact({fold!r}).read_bytes())['folds']['C']
ids=fold['dev_case_ids'];assert len(set(ids))==len(ids)==105
m={{r['case_id']:r for r in map(json.loads,exact({manifest!r}).read_bytes().splitlines())}}
for d in {dev_roots!r}:
 rows=[]
 for c in ids:
  r=m[c];p=Path(d)/r['point_path']
  if not p.is_file():break
  row=dict(path=str(p),bytes=p.stat().st_size,sha256=r['sha256']);exact(row);rows.append(row)
 if len(rows)==105:
  print(json.dumps(dict(input_root=d,inputs=rows)));break
else:raise ValueError('No complete frozen C development input root')
''')
    for arm,row in matrix.items():
        checkpoint={k:row['checkpoint'][k] for k in ('path','bytes','sha256')}
        completion={k:row['completion'][k] for k in ('path','bytes','sha256')}
        probe('training_'+arm,TEMPLATE+f'''
exact({checkpoint!r})
c=json.loads(exact({completion!r}).read_bytes())
assert c['request_sha256']=={row['request_sha256']!r} and c['arm']=={arm!r}
assert c['counts']=={row['counts']!r}
state=c['after']['state']
fc={{k for k in state if k.startswith('decode_head.')}}
assert len(fc)==4 and state.keys()==c['before']['state'].keys() and all(v==c['before']['state'][k] for k,v in state.items() if k not in fc)
assert c['before']['rng']==c['after']['rng']=={row['rng_sha256']!r}
def digest(s):return h.sha256(json.dumps(s,sort_keys=True,separators=(',',':')).encode()).hexdigest()
print(json.dumps(dict(state=digest(state),initial_state=digest(c['before']['state']))))
''')
    t_file=T/'pending_request_v1/NCP_T_C_FC780_execution_request_v1.json'
    probe('native_dependencies',TEMPLATE+f'''
q=json.loads(exact({rec(t_file,q['control_paths'][0])!r}).read_bytes());p=q['parent']
rows=p['dependencies']+p['provider']+list(p['implementation'].values())+q['dependency_metadata']
rows += [p[k] for k in ('p2_support','parent_scope','static_config')]+[q['checkpoint']]
rows += [q['bindings'][k] for k in ('native','constructor','capture','launcher','source_loader','group_budget')]
rows += [r for r in q['reused_assets'] if r['path'].startswith(p['model_root']+'/')]
r={{x['path']:{{k:x[k] for k in ('path','bytes','sha256')}} for x in rows}}
for x in r.values():exact(x)
print(json.dumps(list(r.values())))
''')
    probe('device_and_targets',f'''
import json,shutil,time,subprocess as s
from pathlib import Path
i={q['identity']!r}
def smi(query):return s.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],query,'--format=csv,noheader,nounits'],timeout=8).decode().strip()
g=[x.strip() for x in smi('--query-gpu=uuid,name,driver_version,memory.total,memory.used').split(',')]
assert g[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
assert int(g[4])<=256 and int(g[3])-int(g[4])>=20480 and not smi('--query-compute-apps=pid')
p=Path(i['python_realpath']);assert p.resolve()==p and s.check_output([str(p),'--version'],timeout=7).decode().strip()=='Python '+i['python_version']
for v in ({root!r},{out!r}):
 p=Path(v);assert not os.path.lexists(p) and p.parent.resolve(strict=True)==p.parent and os.access(p.parent,os.W_OK|os.X_OK)
t=time.time();free=shutil.disk_usage(Path({out!r}).parent).free
ram=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
print(json.dumps(dict(gpu=g,epoch=t,disk_free_bytes=free,available_memory_bytes=ram,targets_absent=True,budget_pass=t+72000<=1796227140 and free>=20132659200 and ram>=8589934592)))
''')


def stage():
    q,matrix=training()
    root,out,controls=target_paths(q)
    old=read(SBC/'SBC_NRHBS_C_native525_execution_request_vtsubp_v1.json')
    history=read(SBC/'SBC_NRHBS_C_native525_scope_v2.json')
    initial_path=P/'r_c_final_preparation_v1/payload_v1/C1_shared_initial_state_v1.json'
    initial=read(initial_path)
    assert rec(initial_path,q['bindings']['initial']['path'])==q['bindings']['initial']
    mother=initial['model_fingerprint_before_FC_unfreeze']['state']
    state={'N':sha(json.dumps(mother,sort_keys=True,separators=(',',':')).encode())}
    assert state['N']==history['full_state_map_sha256']['N'] and q['checkpoint']==history['checkpoints']['N']
    for arm,row in matrix.items():
        result=read(O/('training_'+arm+'.json'))
        assert result['initial_state']==state['N']
        state[arm]=result['state']
        row['final_state_map_sha256']=state[arm]
    inputs=read(O/'development_inputs.json')
    points=ROOT/'outputs/cranial_bcsp_geov1_20261024/real_data_qc_v1'
    import numpy as np
    rows=[]
    for historical,remote in zip(history['inputs'],inputs['inputs']):
        assert all(historical['input'][k]==remote[k] for k in ('bytes','sha256'))
        path=points/'points'/PurePosixPath(remote['path']).name
        assert rec(path,remote['path'])==remote
        with np.load(path,allow_pickle=False) as f:
            partial=f['partial']
        assert partial.shape==(8192,3) and partial.dtype==np.float32 and bool(np.isfinite(partial).all())
        assert sha(partial.tobytes())==historical['partial_array_sha256']
        rows.append(dict(historical,input=remote))
    assert len(rows)==len(history['inputs'])==len(inputs['inputs'])==105
    controls_counts=dict(forward=525,loss=0,backward=0,optimizer_steps=0,BNCal=0,warmup=0,TTA=0,
                         scoring=0,extra_FC_replay=0)
    checkpoints={'N':q['checkpoint'],**{a:{k:m['checkpoint'][k] for k in ('path','bytes','sha256')}
                                       for a,m in matrix.items()}}
    ids=history['case_ids']
    scope=dict(fold='C',arms=list(ARMS),cases_per_arm=105,sources=21,counts=controls_counts,
               reference_index_sha256=q['bindings']['reference_index']['sha256'],
               checkpoints=checkpoints,full_state_map_sha256=state,
               training_counts={a:m['counts'] for a,m in matrix.items()},
               training_request_sha256={a:m['request_sha256'] for a,m in matrix.items()},
               case_ids=ids,inputs=rows,input_root=inputs['input_root'],
               schedule=[dict(index=i*105+j+1,arm=a,case_id=c) for i,a in enumerate(ARMS) for j,c in enumerate(ids)],
               donor_seed=2026112101,head_seed=2026112402,refinement_seed=2026112807,
               historical_N_reference=history['historical_N_reference'],
               N_historical_and_common_Q_identity=history['N_historical_and_common_Q_identity'])
    historical=Path(scope['historical_N_reference']['path'])
    assert rec(historical)==scope['historical_N_reference']
    for a,m in matrix.items():
        m['checkpoint']=checkpoints[a]
    stage_json(O/SCOPE,scope)
    stage_json(O/MATRIX,dict(status='NCP_FOLD_C_RS_KT_TRAINING_FREEZE_PASS',arms=matrix,
                       counts=dict(optimizer_step=3120),lambda_band=q['lambda_band'],
                       lambda_NCP=q['lambda_NCP'],prediction_authorized=False))
    entry=build_entry()
    (O/ENTRY).write_bytes(entry.encode('utf-8'))
    parent=copy.deepcopy(q['parent'])
    for key in ('fold','point_manifest'):
        parent[key]=old['parent'][key]
    parent['data_root']=scope['input_root']
    resources=dict(q['resources'],wall_seconds=3600)
    parent.update(output=out,resources=resources)
    for key in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):
        parent['environment'][key]=out+'/'+key
    bindings={k:q['bindings'][k] for k in ('native','constructor','capture','launcher',
                                           'source_loader','group_budget')}
    bindings.update({k:rec(O/n,root+'/'+n) for k,n in [('worker',ENTRY),('scope',SCOPE),('matrix',MATRIX)]})
    reuse={}
    for record in [*read(O/'native_dependencies.json'),parent['fold'],parent['point_manifest'],
                   *checkpoints.values(),*(r['input'] for r in rows)]:
        core={k:record[k] for k in ('path','bytes','sha256')}
        assert reuse.get(core['path'],core)==core
        reuse[core['path']]=core
    assert set(checkpoints)==set(ARMS) and len({r['path'] for r in checkpoints.values()})==5
    candidate=dict(schema='bcsp-ncp-C-native525-v1',status='LOCAL_CANDIDATE_PENDING_CPU',
                   execution_authorized=False,fold='C',arms=list(ARMS),counts=controls_counts,
                   parent=parent,identity=q['identity'],resources=resources,bindings=bindings,
                   reused_assets=list(reuse.values()),install_root=root,output=out,control_paths=controls,
                   boundary=dict(retry=False,resume=False,training=False,scoring=False,
                                 warmup=False,GT_labels_A1_A2_access=False,extra_FC_replay=False))
    stage_json(O/'candidate.json',candidate)
    (O/'verify_NCP_Native525_CPU_v1.py').write_bytes(build_cpu().encode('utf-8'))
    print(json.dumps(dict(status='CANDIDATE_READY',reused_files=len(reuse),arms=scope['arms'],cases=105)))


def build_entry():
    s=(SBC/'sbc_C_native525_v1.py').read_text(encoding='utf-8')
    s=s.replace('SBC five-arm','NCP five-arm').replace("('N','R','H','B','S')","('N','R','S','K','T')")
    s=s.replace('bcsp-sbc-C-native525-v1','bcsp-ncp-C-native525-v1')
    s=s.replace('FORMAL_R_H_B_S_FOLD_C_FC780_TRAINING_MATRIX_FREEZE_PASS','NCP_FOLD_C_RS_KT_TRAINING_FREEZE_PASS')
    s=s.replace("{'R','H','B','S'}","{'R','S','K','T'}")
    s=s.replace("matrix['identical_B_S_band_coefficient']==0.00398726344172444",
                "matrix['lambda_band']==0.00398726344172444 and matrix['lambda_NCP']==0.09999999403953552")
    s=s.replace("row['checkpoint']==scope['checkpoints'][arm]", """row['checkpoint']==scope['checkpoints'][arm] and row['request_sha256']==scope['training_request_sha256'][arm] and row['final_state_map_sha256']==scope['full_state_map_sha256'][arm]""")
    s=s.replace("need([r['case_id'] for r in scope['inputs']]==ids", """need(scope['schedule']==[dict(index=i*105+j+1,arm=a,case_id=c) for i,a in enumerate(ARMS) for j,c in enumerate(ids)],'exact prediction schedule')
 need([r['case_id'] for r in scope['inputs']]==ids""")
    s=s.replace(" # N identity is its independently audited", """ if arm=='N':
  need(ck.get('scq_prime_run_identity')==dict(variant='A',fold='C',seed=2026112101) and ck.get('epoch')==99 and ck.get('updates')==3900,'exact native C donor identity')
 # N identity is its independently audited""")
    s=s.replace("and ck.get('counts')==scope['training_counts'][arm]", """and ck.get('counts')==scope['training_counts'][arm] and ck.get('reference_index_sha256')==scope['reference_index_sha256']""")
    s=s.replace("def load(name,p):\n s=", """_SOURCE_POLICY=None
def load(name,p):
 if _SOURCE_POLICY is not None:return _SOURCE_POLICY.load(name,p)
 s=""")
    s=s.replace("s.loader.exec_module(m);return m", "exec(compile(Path(p).read_bytes(),str(p),'exec'),m.__dict__);return m")
    s=s.replace(" parent=q['parent'];parent['identity'].update(q['identity']);", " parent=q['parent'];need(parent['identity']==q['identity'],'parent identity');")
    s=s.replace('SBC_NATIVE525_COMPLETE','NCP_NATIVE525_COMPLETE').replace('SBC_NRHBS_C_native525.tar.gz','NCP_NRSKT_C_native525.tar.gz')
    s=s.replace("def main():\n p=", "def main():\n global _SOURCE_POLICY\n p=")
    s=s.replace(" group=q['group_budget'];need(time.time()+group['time_budget']['total_remaining_phase_seconds']<=datetime.fromisoformat(group['time_budget']['hard_deadline_UTC']).timestamp(),'whole-matrix deadline');need(os.statvfs(out.parent).f_bavail*os.statvfs(out.parent).f_frsize>=group['resource_budget']['conservative_total_remaining_storage_bytes'],'whole-matrix storage')",
                """ group=json.loads(support.exact(q['bindings']['group_budget']).read_bytes())
 need(group['user_GPU_reservation_confirmed'] and group['GPU_reserved_seconds']>=21600 and group['GPU_UUID']==i['gpu_uuid'],'same GPU reservation')
 need(group['total_remaining_seconds']==72000 and time.time()+72000<=datetime.fromisoformat(group['deadline_UTC']).timestamp(),'whole-matrix deadline')
 need(os.statvfs(out.parent).f_bavail*os.statvfs(out.parent).f_frsize>=group['required_group_free_bytes']==20132659200,'whole-matrix storage')""")
    s=s.replace("  thread.start();sys.path.insert(0,q['parent']['site_packages']);result,saved=run(q,scope,support,out,emit,sample)",
                """  thread.start()
  sys.path.insert(0,q['parent']['site_packages'])
  loader=load('ncp_native_source_policy',support.exact(q['bindings']['source_loader']))
  _SOURCE_POLICY=loader.install(q)
  try:
   result,saved=run(q,scope,support,out,emit,sample)
  finally:
   _SOURCE_POLICY.close();_SOURCE_POLICY=None""")
    ast.parse(s)
    return s


def build_cpu():
    s=(SBC/'verify_C_native525_CPU_v2.py').read_text(encoding='utf-8')
    s=s.replace('sbc_C_native525_v1.py',ENTRY).replace('SBC_NRHBS_C_native525_scope_v2.json',SCOPE)
    s=s.replace('C1_four_arm_training_matrix_freeze_receipt_v1.json',MATRIX)
    s=s.replace("HERE.parent/'p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py'",
                "HERE.parent/'r_c_final_preparation_v1/payload_v1/bcsp_sbc_fc_capture_v3.py'")
    s=s.replace('bcsp-sbc-C-native525-v1','bcsp-ncp-C-native525-v1')
    s=s.replace("def identity():", """def identity():
  fake=dict(base_model={'x':torch.ones(1)},scq_prime_run_identity=dict(variant='A',fold='C',seed=2026112101),epoch=99,updates=3900)
  m.validate_checkpoint(fake,'N',scope)
  bad=copy.deepcopy(fake);bad['scq_prime_run_identity']['fold']='D';rejected(lambda:m.validate_checkpoint(bad,'N',scope))""")
    s=s.replace("request_sha256=scope['training_request_sha256'][a]);m.validate_checkpoint",
                "request_sha256=scope['training_request_sha256'][a],reference_index_sha256=scope['reference_index_sha256']);m.validate_checkpoint")
    s=s.replace("('request_sha256','0'*64)", "('request_sha256','0'*64),('reference_index_sha256','0'*64)")
    s=s.replace("full_state_map_sha256={})","full_state_map_sha256={},reference_index_sha256=scope['reference_index_sha256'])")
    s=s.replace("request_sha256=scope['training_request_sha256'].get(a))",
                "request_sha256=scope['training_request_sha256'].get(a),reference_index_sha256=scope['reference_index_sha256'])\n   if a=='N':checkpoints[a].update(scq_prime_run_identity=dict(variant='A',fold='C',seed=2026112101),epoch=99,updates=3900)")
    s=s.replace("OUT=HERE/'CPU_validation_v2'","OUT=HERE/'CPU_validation_v3'")
    ast.parse(s)
    return s


def freeze():
    q=read(O/'candidate.json')
    ready=O/'device_and_targets.json'; r=read(ready)
    assert r['budget_pass'] and r['targets_absent']
    cpu=O/'CPU_validation_v3/receipt_v1.json'; c=read(cpu)
    assert c['status']=='NATIVE525_CPU_CONTRACT_PASS_TOY_ONLY_NOT_GPU_OR_PERFORMANCE_PASS'
    assert len(c['checks'])==6 and all(x['status']=='PASS' for x in c['checks'])
    assert not c['CUDA_initialized'] and c['real_model_forwards']==c['real_checkpoint_loads']==c['parameter_updates']==0
    assert all(rec(Path(r['path']))==r for r in c['sources'])
    q['status']='AWAITING_EXPLICIT_USER_AUTHORIZATION'
    phases=('development_inputs','training_R','training_S','training_K','training_T','native_dependencies','device_and_targets')
    q['evidence']=dict(CPU=rec(cpu),readiness=[rec(O/(p+'.json')) for p in phases],
                       training_audits={a:r['audit'] for a,r in read(O/MATRIX)['arms'].items()})
    for k,name in [('worker',ENTRY),('scope',SCOPE),('matrix',MATRIX)]:
        assert rec(O/name,q['bindings'][k]['path'])==q['bindings'][k]
    pending=O/'pending_request_v1';pending.mkdir()
    request=pending/REQUEST
    save(request,q)
    files=[dict(local=str(p),remote=remote,bytes=p.stat().st_size,sha256=rec(p)['sha256'])
           for p,remote in [(O/ENTRY,q['bindings']['worker']['path']),(O/SCOPE,q['bindings']['scope']['path']),
                            (O/MATRIX,q['bindings']['matrix']['path']),(request,q['control_paths'][0])]]
    save(pending/'future_payload_sources_v1.json',dict(files=files,files_count=4,
         new_directories=[q['install_root']],reused_assets=q['reused_assets'],
         paths_must_remain_absent=[q['install_root'],q['output'],*q['control_paths']],
         installation_authorized=False,prediction_authorized=False))
    receipt=dict(status='PASS_NCP_C_NATIVE525_P3_REQUEST_FROZEN',request=rec(request),
                 forward_budget=525,reused_files=len(q['reused_assets']),payload_files=4,
                 CPU=rec(cpu),readiness=rec(ready),server_writes=0,prediction_authorized=False)
    save(pending/'P3_NCP_C_Native525_receipt_v1.json',receipt)
    print(json.dumps(receipt))


if __name__=='__main__':
    {'readiness': readiness, 'stage':stage, 'freeze':freeze}[sys.argv[1]]()
