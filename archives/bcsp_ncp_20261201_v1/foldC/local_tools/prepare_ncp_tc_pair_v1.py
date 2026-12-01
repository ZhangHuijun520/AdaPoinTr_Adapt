"""Prepare a local T_C candidate, exercise its FC path, and freeze after readiness."""
import ast
import base64
import copy
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shlex
import subprocess
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
P = ROOT/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1'
B = P/'r_c_final_preparation_v1'
R = B/'checkpoint_readback_revision_v6'
S = P/'s_c_pair_preparation_v1'
S_AUDIT = S/'post_training_freeze_audit_v1/verified_attempt_v2/formal_post_training_freeze_receipt_v1.json'
S_HASH = '1281ce87982ee1edac658a2dd28c8015a59ff8609c45d1c2cc219997ae6f59f7'
K = P/'k_c_pair_preparation_v1'
K_AUDIT = K/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json'
K_HASH = '005a3c0e577862ade6899c60e378177d3fab71aa0d158d82013a7c15bc410f0f'
O = P/'t_c_pair_preparation_v1'
R_HASH = 'd529bcf0df883896f815b36c15c155832b9df736079906212b017c18d531dafc'
PAIR_CHECK = """ pair=J('R_C_freeze')
 rr=pair['results'];ledger=rr['order_and_counts'];state=rr['initial_and_rng']
 need(pair['status']=='PASS_FORMAL_R_C_V6_POST_TRAINING_FREEZE' and pair['request_sha256']=='R_HASH','audited R_C pair')
 need(ledger['steps']==780 and state['starting_rng_sha256']==initial['starting_RNG_sha256'],'R_C starting RNG and 780 steps')
 keys=order['batch_content_sha256_by_step']
 need(ledger['batch_content_keys_sha256']==hashlib.sha256(json.dumps(keys,separators=(',',':')).encode()).hexdigest(),'R_C complete paired batch content')
 emit(dict(event='R_C_pair_binding',receipt_sha256=q['bindings']['R_C_freeze']['sha256'],R_C_request_sha256=pair['request_sha256'],starting_rng_sha256=state['starting_rng_sha256'],batch_content_keys_sha256=ledger['batch_content_keys_sha256']))
""".replace('R_HASH', R_HASH)
PAIR_CHECK += ''' sp=J('S_C_freeze')
 sr=sp['results'];sl=sr['order_and_counts'];si=sr['initial_and_rng']
 need(sp['status']=='PASS_FORMAL_S_C_POST_TRAINING_FREEZE' and sp['request_sha256']=='S_HASH','audited S_C pair')
 need(sl['steps']==780 and si['starting_rng_sha256']==state['starting_rng_sha256'] and sl['batch_content_keys_sha256']==ledger['batch_content_keys_sha256'],'S_C paired RNG and complete batch content')
 need(sr['R_C_pair']['R_C_request_sha256']==pair['request_sha256'],'S_C baseline receipt linkage')
 emit(dict(event='S_C_pair_binding',receipt_sha256=q['bindings']['S_C_freeze']['sha256'],S_C_request_sha256=sp['request_sha256'],starting_rng_sha256=si['starting_rng_sha256'],batch_content_keys_sha256=sl['batch_content_keys_sha256']))
'''.replace('S_HASH', S_HASH)

PAIR_CHECK += ''' kp=J('K_C_freeze')
 kr=kp['results'];kl=kr['order_and_counts'];ki=kr['initial_and_rng']
 need(kp['status']=='PASS_FORMAL_K_C_POST_TRAINING_FREEZE' and kp['request_sha256']=='K_HASH','audited K_C pair')
 need(kl['steps']==780 and ki['starting_rng_sha256']==state['starting_rng_sha256'] and kl['batch_content_keys_sha256']==ledger['batch_content_keys_sha256'],'K_C paired RNG and complete batch content')
 need(kr['R_C_pair']['prior_request_sha256']==pair['request_sha256'] and kr['S_C_pair']['prior_request_sha256']==sp['request_sha256'],'K_C prior receipt linkage')
 emit(dict(event='K_C_pair_binding',receipt_sha256=q['bindings']['K_C_freeze']['sha256'],K_C_request_sha256=kp['request_sha256'],starting_rng_sha256=ki['starting_rng_sha256'],batch_content_keys_sha256=kl['batch_content_keys_sha256']))
'''.replace('K_HASH', K_HASH)



def record(p, remote=None):
    raw = p.read_bytes()
    return dict(path=remote or str(p), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def save(p, value):
    with p.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)


def stage():
    rp = R/'pending_request_v6/NCP_R_C_FC780_execution_request_v6.json'
    assert record(rp)['sha256'] == R_HASH
    old = json.loads(rp.read_bytes())
    audit = R/'post_training_freeze_audit_v6/formal_post_training_freeze_receipt_v6.json'
    a = json.loads(audit.read_bytes())
    assert a['status']=='PASS_FORMAL_R_C_V6_POST_TRAINING_FREEZE' and a['request_sha256']==R_HASH
    assert a['results']['outputs']['counts']==old['counts']
    worker = R/'ncp_R_C_training_entry_v6.py'
    assert record(worker)['sha256']==old['bindings']['worker']['sha256']
    O.mkdir(exist_ok=False)
    raw = worker.read_bytes()
    edits = [
        ('NCP R_C only','NCP T_C only'),
        ('bcsp-ncp-R-C-FC780-training-v1','bcsp-ncp-T-C-FC780-training-v1'),
        ('new pending R training request','new pending T training request'),
        ("q['arm']=='R'", "q['arm']=='T'"),
        ('R_C request only','T_C request only'),
        ("arm='R',fold='C'","arm='T',fold='C'"),
        ("adapter.FCOnlyAdapter,'R',order", "adapter.FCOnlyAdapter,'T',order"),
        (" data.content_keys(manifest['folds']['C'],order,'C')",
         PAIR_CHECK.rstrip()+"\n data.content_keys(manifest['folds']['C'],order,'C')"),
    ]
    for src, dst in edits:
        assert raw.count(src.encode())==1,src
        raw=raw.replace(src.encode(),dst.encode(),1)
    ast.parse(raw)
    entry=O/'ncp_T_C_training_entry_v1.py'
    entry.write_bytes(raw)
    q=copy.deepcopy(old)
    root=q['install_root']
    q.update(schema='bcsp-ncp-T-C-FC780-training-v1',arm='T')
    q['counts']['autograd_grad']=10
    q['output']=str(PurePosixPath(old['output']).with_name('NCP_T_C_FC780_o1g2ql_20261201_v1'))
    q['checkpoint_readback_paths']=[q['output']+'/'+n for n in ('initial-FC-state.pth','ckpt-last.pth')]
    q['control_paths']=[root+'/'+n for n in ('NCP_T_C_FC780_execution_request_v1.json',
                                           'T_C_authorization_once_v1.json','T_C_runtime_once_v1.json')]
    for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):
        q['parent']['environment'][k]=q['output']+'/'+k
    q['bindings']['worker']=record(entry,root+'/'+entry.name)
    q['bindings']['R_C_freeze']=record(audit,root+'/NCP_R_C_v6_pair_freeze.json')
    q['bindings']['S_C_freeze']=record(S_AUDIT,root+'/NCP_S_C_v1_pair_freeze.json')
    s_request=S/'pending_request_v1/NCP_S_C_FC780_execution_request_v1.json'
    assert record(s_request)['sha256']==S_HASH
    sq=json.loads(s_request.read_bytes());sa=json.loads(S_AUDIT.read_bytes())
    assert sa['status']=='PASS_FORMAL_S_C_POST_TRAINING_FREEZE' and sa['request_sha256']==S_HASH
    assert sa['results']['outputs']['counts']==sq['counts']==q['counts']
    for k in ('initial','initial_rng','order','reference_index','manifest','group_budget'):
        assert sq['bindings'][k]==old['bindings'][k]
    assert sq['identity']==old['identity'] and sq['checkpoint']==old['checkpoint']
    assert sa['results']['R_C_pair']['R_C_request_sha256']==R_HASH
    q['bindings']['K_C_freeze']=record(K_AUDIT,root+'/NCP_K_C_v1_pair_freeze.json')
    k_request=K/'pending_request_v1/NCP_K_C_FC780_execution_request_v1.json'
    assert record(k_request)['sha256']==K_HASH
    kq=json.loads(k_request.read_bytes());ka=json.loads(K_AUDIT.read_bytes())
    assert ka['status']=='PASS_FORMAL_K_C_POST_TRAINING_FREEZE' and ka['request_sha256']==K_HASH
    assert ka['results']['outputs']['counts']==kq['counts']==q['counts']
    for key in ('initial','initial_rng','order','reference_index','manifest','group_budget','R_C_freeze','S_C_freeze'):
        assert kq['bindings'][key]==q['bindings'][key]
    assert kq['identity']==q['identity'] and kq['checkpoint']==q['checkpoint']
    assert ka['results']['R_C_pair']['prior_request_sha256']==R_HASH
    assert ka['results']['S_C_pair']['prior_request_sha256']==S_HASH
    reuse={r['path']:r for r in kq['reused_assets']}
    prior=[kq['bindings'][key] for key in ('worker','S_C_freeze')]
    for path,r in zip(kq['control_paths'],ka['results']['outputs']['controls']):
        assert PurePosixPath(path).name==r['file']
        prior.append(dict(path=path,bytes=r['bytes'],sha256=r['sha256']))
    for r in ka['results']['outputs']['files'].values():
        prior.append(dict(path=kq['output']+'/'+r['file'],bytes=r['bytes'],sha256=r['sha256']))
    for r in prior:
        assert r['path'] not in reuse
        reuse[r['path']]=r
    assert len(reuse)==1340
    q['reused_assets']=list(reuse.values())
    q['revision']=dict(version=1,paired_R_C_request_sha256=R_HASH,paired_S_C_request_sha256=S_HASH,paired_K_C_request_sha256=K_HASH,arm='T',
                       project_cache_permission_expansion=False)
    q['evidence'].update(R_C_formal_training_freeze=record(audit),S_C_formal_training_freeze=record(S_AUDIT),K_C_formal_training_freeze=record(K_AUDIT))
    q['readiness']=dict(status='LOCAL_CANDIDATE_PENDING_READONLY_READINESS',
                        reused_assets_to_rehash=len(reuse),required_group_free_bytes=20132659200)
    q['qualification']='T_C FC780 paired from the original frozen C initial state with frozen band and native coverage preservation terms.'
    save(O/'candidate.json',q)


def cpu():
    import importlib.util
    import numpy as np
    import torch
    from types import SimpleNamespace
    from unittest.mock import patch

    def load(name,path):
        spec=importlib.util.spec_from_file_location(name,path)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    fixture=load('ncp_fixture',P/'verify_training_CPU_v1.py')
    fixture.Contracts.setUpClass()
    f=fixture.Contracts()
    model,native_bridge,batch=f.fixture()
    class ArtificialDistance:
        def l0(self, q, p, g):
            _, coarse, _, distance=native_bridge.l0(q,p,g)
            # In this fixture the shift puts distances above 2 mm and below
            # the band loss's 3 mm saturation point.
            distance=distance+0.017
            dense=distance.mean()
            return coarse+dense,coarse,dense,distance
    bridge=ArtificialDistance()
    core=fixture.core
    q=json.loads((O/'candidate.json').read_bytes())
    worker=O/'ncp_T_C_training_entry_v1.py'
    mod=load('ncp_tc_entry',worker)
    run=next(n for n in ast.parse(worker.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=='run')
    frozen=R/'post_training_freeze_audit_v6/formal_post_training_freeze_receipt_v6.json'
    order=f.order
    # Test actual runtime authorization and shared gate with the frozen science bindings.
    h='a'*64; ah='b'*64
    a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,
           explicit_user_authorization=True,user_authorization_text=h)
    r=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah)
    mod.authorize(q,h,a,ah,r)
    try:
        mod.authorize(dict(q,schema='bcsp-ncp-R-C-FC780-training-v1'),h,a,ah,r)
    except ValueError:
        pass
    else:
        raise AssertionError('R authorization accepted')
    refs={fold:dict(formal_freeze_pass=True,cases=order['canonical_case_ids']) for fold in ('C','D')}
    group=json.loads((B/'payload_v1/NCP_staged_group_budget_v2.json').read_bytes())
    initial_before=f.fc.fingerprint(model)
    ids=order['steps'][0]['case_ids']
    probe=batch(ids)
    mask=probe['native_reference'].masks
    assert mask.shape[:3]==(8,2,2) and bool(mask.any(dim=-1).all())
    comparator=fixture.adapt.BoundTrainingLoss(f.legacy,'C',order['canonical_case_ids'])
    comparator.bind_batch(probe,ids)
    prediction=(probe['G']+0.02).detach().requires_grad_(True)
    regions=comparator.bind_regions(probe['G'],probe['labels'],ids,probe['region_records'])
    terms=comparator.objective(bridge,probe['Q'],prediction,probe['G'],'T',1.,probe['scale'],regions)
    band=q['lambda_band']*terms['band']
    keep=q['lambda_NCP']*terms['keep']
    torch.testing.assert_close(terms['loss'],(terms['L0']+band)+keep,rtol=0,atol=0)
    torch.testing.assert_close(terms['auxiliary'],band+keep,rtol=0,atol=0)
    for part in (band,keep):
        grad,=torch.autograd.grad(part,prediction,retain_graph=True)
        assert bool(torch.isfinite(grad).all()) and bool(grad.abs().max()>0)
    bad_loss=fixture.adapt.BoundTrainingLoss(f.legacy,'C',order['canonical_case_ids'])
    bad_loss.bind_batch(probe,list(reversed(ids)))
    try:
        bad_loss.objective(bridge,probe['Q'],prediction,probe['G'],'T',1.,probe['scale'],regions)
    except ValueError as exc:
        assert 'reference fold/order' in str(exc)
    else:
        raise AssertionError('mismatched native reference order accepted')
    initial=dict(model_fingerprint_before_FC_unfreeze=initial_before,starting_RNG_sha256=initial_before['rng'],
                 mother=q['checkpoint'])
    manifest=dict(folds={'C':dict(mother_sha256=q['checkpoint']['sha256'])})
    index=dict(status='FORMALLY_AUDITED_LOCAL_DERIVED_BINDINGS_SERVER_RAW_UNCHANGED',folds=refs)
    mod.validate(q,f.contract,dict(order,fold='C'),manifest,index,group,initial,fixture.entry,0,20132659200)
    with tempfile.TemporaryDirectory(prefix='ncp_tc_cpu_') as name:
        root=Path(name).resolve(); out=root/'output'; out.mkdir()
        bogus=out/'extra.pth';bogus.write_bytes(b'fixture')
        testq=dict(q, parent=dict(project=str(root)),control_paths=[],
                   checkpoint_readback_paths=[str(out/n) for n in ('initial-FC-state.pth','ckpt-last.pth')],
                   request_sha256_runtime=h)
        events=[]
        loss=fixture.adapt.BoundTrainingLoss(f.legacy,'C',order['canonical_case_ids'])
        ops=SimpleNamespace(batch=batch)
        calls=0
        def sample():
            nonlocal calls
            calls+=1
            if calls==3: raise ValueError('CPU fixture stops before step 3')
        # Exercise the real pair checks, dispatch, and save callbacks with artificial CPU state.
        pair=json.loads(frozen.read_bytes())
        pair['results']['initial_and_rng']['starting_rng_sha256']=initial_before['rng']
        order=dict(order,batch_content_sha256_by_step=['a'*64]*780)
        pair['results']['order_and_counts']['batch_content_keys_sha256']=hashlib.sha256(
            json.dumps(order['batch_content_sha256_by_step'],separators=(',',':')).encode()).hexdigest()
        s_pair=json.loads(S_AUDIT.read_bytes())
        s_pair['results']['initial_and_rng']['starting_rng_sha256']=initial_before['rng']
        s_pair['results']['order_and_counts']['batch_content_keys_sha256']=pair['results']['order_and_counts']['batch_content_keys_sha256']
        k_pair=json.loads(K_AUDIT.read_bytes())
        k_pair['results']['initial_and_rng']['starting_rng_sha256']=initial_before['rng']
        k_pair['results']['order_and_counts']['batch_content_keys_sha256']=pair['results']['order_and_counts']['batch_content_keys_sha256']
        scope=vars(mod)
        scope.update(q=testq, order=order, initial=initial, J={'R_C_freeze':pair,'S_C_freeze':s_pair,'K_C_freeze':k_pair}.__getitem__, emit=events.append,
                     out=out, torch=torch, np=np, model=model, fc=f.fc, loss=loss, bridge=bridge,
                     adapter=f.adapter, core=core, ops=ops, checked_sample=sample)
        helpers=[n for n in run.body if isinstance(n,ast.FunctionDef) and n.name in
                 ('checkpoint','save_initial','save_final')]
        dispatch=ast.Expression(body=run.body[-1].value)
        pair_start=next(i for i,n in enumerate(run.body) if isinstance(n,ast.Assign)
                        and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='pair')
        pair_end=next(i for i,n in enumerate(run.body) if isinstance(n,ast.Expr)
                      and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute)
                      and n.value.func.attr=='content_keys')
        pair_nodes=run.body[pair_start:pair_end]
        sys.addaudithook(mod.project_file_guard(testq,out))
        exec(compile(ast.Module(body=pair_nodes,type_ignores=[]),str(worker),'exec'),scope)
        exec(compile(ast.Module(body=helpers,type_ignores=[]),str(worker),'exec'),scope)
        with patch.object(torch.cuda,'get_rng_state_all',return_value=[]):
            try: eval(compile(dispatch,str(worker),'eval'),scope)
            except ValueError as exc: assert str(exc)=='CPU fixture stops before step 3'
            else: raise AssertionError('fixture unexpectedly passed stop')
        steps=[e['record'] for e in events if e['event']=='step_complete']
        assert len(steps)==2 and all(s['band_value']>0 and s['lambda_band']==q['lambda_band']
                                     and s['lambda_NCP']==q['lambda_NCP'] and s['keep_value']>0
                                     and all(len(row)==4 and min(row)>0 for row in s['keep_support'])
                                     for s in steps)
        assert {e['event'] for e in events} >= {'R_C_pair_binding','S_C_pair_binding','K_C_pair_binding'}
        assert steps[0]['diagnostic']['auxiliary_FC_norm']>0 and steps[1]['counts']['autograd_grad']==2
        init=next(e['record'] for e in events if e['event']=='initial_checkpoint')
        final=scope['save_final'](model,SimpleNamespace(state_dict=lambda:{}),q['counts'],f.fc.fingerprint(model))
        for rec in (init,final):
            actual=record(out/rec['file'])
            assert (actual['bytes'],actual['sha256'])==(rec['bytes'],rec['sha256'])
        assert torch.load(out/'ckpt-last.pth',map_location='cpu',weights_only=True)['arm']=='T'
        try: bogus.read_bytes()
        except ValueError as exc: assert 'unbound project read' in str(exc)
        else: raise AssertionError('unexpected read permission')
        assert not torch.cuda.is_initialized()
        print(json.dumps(dict(status='PASS',T_artificial_updates=2,monitor_gradient_calls=2,
                              checkpoint_readbacks=2,positive_keep_gradient=True,
                              exact_joint_objective=True,positive_band_gradient=True,
                              mismatched_reference_order_rejected=True,
                              worker_sha256=record(worker)['sha256'],real_GPU_calls=0,real_training_steps=0)))


def readiness_and_freeze():
    q=json.loads((O/'candidate.json').read_bytes())
    entry=O/'ncp_T_C_training_entry_v1.py'
    audit=R/'post_training_freeze_audit_v6/formal_post_training_freeze_receipt_v6.json'
    expected={}
    for frozen in (audit,S_AUDIT,K_AUDIT):
        files=json.loads(frozen.read_bytes())['results']['outputs']['files'].values()
        for f in files:
            path,= [r['path'] for r in q['reused_assets'] if r['sha256']==f['sha256']]
            expected[path]=[f['bytes'],f['sha256']]
    prior_dirs=sorted({str(PurePosixPath(path).parent) for path in expected})
    source=f"""import os,socket,subprocess as s,shutil,time,json,hashlib
from pathlib import Path
i={q['identity']!r}
assert socket.gethostname()==i['hostname'] and os.getuid()==i['uid']
p=Path(i['python_realpath'])
assert str(p.resolve())==i['python_realpath'] and s.check_output([str(p),'--version'],timeout=5).decode().strip()=='Python '+i['python_version']
def smi(query):
 return s.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],query,'--format=csv,noheader,nounits'],timeout=8).decode().strip()
g=[x.strip() for x in smi('--query-gpu=uuid,name,driver_version,memory.total,memory.used').split(',')]
idle=not smi('--query-compute-apps=pid')
root=Path({q['install_root']!r});out=Path({q['output']!r})
names=['ncp_T_C_training_entry_v1.py','NCP_K_C_v1_pair_freeze.json','NCP_T_C_FC780_execution_request_v1.json','T_C_authorization_once_v1.json','T_C_runtime_once_v1.json']
targets=[root/n for n in names]+[out]
assert root.is_dir() and out.parent.is_dir() and not any(p.is_symlink() for p in (root,out.parent,*root.parents,*out.parent.parents))
hashes={{}}
for d in {prior_dirs!r}:
 for name in ('ckpt-last.pth','initial-FC-state.pth','events.jsonl','completion.json'):
  p=Path(d)/name;assert p.is_file() and not any(x.is_symlink() for x in (p,*p.parents))
  h=hashlib.sha256()
  with p.open('rb') as f:
   for chunk in iter(lambda:f.read(2**20),b''):h.update(chunk)
  hashes[str(p)]=(p.stat().st_size,h.hexdigest())
print(json.dumps(dict(gpu=g,idle=idle,free=shutil.disk_usage(out.parent).free,epoch=time.time(),mem=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024,root_entries=sorted(p.name for p in root.iterdir()),absent=all(not os.path.lexists(p) for p in targets),hostname=i['hostname'],paired_artifacts=hashes)))
"""
    ast.parse(source)
    blob=base64.b85encode(zlib.compress(source.encode(),9)).decode()
    cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c',
                    'import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))'])
    assert len(cmd.encode())<=2048
    reply=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000',
                          'exec','--timeout','35','--',cmd],capture_output=True,timeout=45)
    (O/'readiness_verified_stdout.bin').write_bytes(reply.stdout)
    (O/'readiness_verified_stderr.bin').write_bytes(reply.stderr)
    if reply.returncode: raise RuntimeError(reply.stdout.decode(errors='replace')+reply.stderr.decode(errors='replace'))
    r=json.loads(next(x for x in reply.stdout.decode().splitlines() if x.startswith('{')))
    i=q['identity'];g=r['gpu']
    old_names=sorted(PurePosixPath(x['path']).name for x in q['reused_assets']
                     if str(PurePosixPath(x['path']).parent)==q['install_root'])
    assert len(old_names)==25
    checks=dict(same_gpu=g[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')],
                idle_GPU=r['idle'] and int(g[4])<=256 and int(g[3])-int(g[4])>=20480,
                capacity=r['free']>=20132659200 and r['mem']>=8589934592,
                entire_group_deadline=r['epoch']+72000<=1796227140,
                fresh_targets=r['absent'],install_root=r['root_entries']==old_names,
                paired_artifacts=r['paired_artifacts']==expected)
    ready=O/'server_readonly_readiness.json'
    save(ready,dict(observed=r,checks=checks,remote_writes=0))
    print(json.dumps(checks),flush=True)
    freeze(ready)


def freeze(ready):
    evidence=json.loads(ready.read_bytes())
    assert evidence['remote_writes']==0
    if not all(evidence['checks'].values()):
        raise SystemExit(2)
    q=json.loads((O/'candidate.json').read_bytes())
    entry=O/'ncp_T_C_training_entry_v1.py'
    audit=R/'post_training_freeze_audit_v6/formal_post_training_freeze_receipt_v6.json'
    old_names=evidence['observed']['root_entries']
    cpu_path=O/'CPU_T_C_receipt.json'
    cpu_evidence=json.loads(cpu_path.read_bytes())
    assert cpu_evidence['status']=='PASS' and cpu_evidence['worker_sha256']==q['bindings']['worker']['sha256']
    assert record(entry,q['bindings']['worker']['path'])==q['bindings']['worker']
    assert record(audit,q['bindings']['R_C_freeze']['path'])==q['bindings']['R_C_freeze']
    assert record(S_AUDIT,q['bindings']['S_C_freeze']['path'])==q['bindings']['S_C_freeze']
    assert record(K_AUDIT,q['bindings']['K_C_freeze']['path'])==q['bindings']['K_C_freeze']
    q['evidence'].update(T_C_CPU=record(cpu_path),T_C_readiness=record(ready))
    q['readiness']['status']='FROZEN_PENDING_SEPARATE_INSTALL_AND_EXECUTION'
    dest=O/'pending_request_v1';dest.mkdir()
    request=dest/'NCP_T_C_FC780_execution_request_v1.json'
    save(request,q)
    files=[dict(local=str(path),remote=remote,**{k:record(path)[k] for k in ('bytes','sha256')})
           for path,remote in ((entry,q['bindings']['worker']['path']),
                               (K_AUDIT,q['bindings']['K_C_freeze']['path']), (request,q['control_paths'][0]))]
    save(dest/'future_payload_sources_v1.json',dict(files=files,files_count=3,new_directories=[],
         existing_install_root=q['install_root'],expected_existing_root_members=old_names,
         reused_assets=q['reused_assets'],reused_asset_count=len(q['reused_assets']),
         paths_must_remain_absent=[files[0]['remote'],files[1]['remote'],*q['control_paths'],q['output']],
         installation_authorized=False,training_authorized=False))
    save(dest/'P3_T_C_receipt_v1.json',dict(status='PASS_P3_T_C_PENDING_AUTHORIZATION',
         request=record(request),CPU=record(cpu_path),readiness=record(ready),R_C_freeze=record(audit),S_C_freeze=record(S_AUDIT),K_C_freeze=record(K_AUDIT)))
    print(json.dumps(record(request)))


if __name__=='__main__':
    if sys.argv[1]=='stage': stage()
    elif sys.argv[1]=='cpu': cpu()
    elif sys.argv[1]=='freeze': freeze(O/'server_readonly_readiness.json')
    else:
        assert sys.argv[1]=='readiness'
        readiness_and_freeze()
