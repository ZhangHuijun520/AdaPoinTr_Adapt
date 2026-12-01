"""Prepare a local T_D candidate, exercise its FC path, and freeze after readiness."""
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
R = P/'r_d_preparation_v1'
S = P/'s_d_pair_preparation_v1'
S_AUDIT = S/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json'
S_HASH = 'f316213d377f8ba3c12fe9fa0cade230d60ad89185a17a559787ef12d72804f5'
K = P/'k_d_pair_preparation_v1'
K_AUDIT = K/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json'
K_HASH = '3c86a048a111fb696f2a44a05451310de0edd4b21c5f8f5a2322407204258400'
O = P/'t_d_pair_preparation_v1'
R_HASH = 'f1a35c12accf368d115eba685ca7866f389e6bf720ae76c07ed2728f5f62ffad'
PAIR_DHECK = """ pair=J('R_D_freeze')
 rr=pair['results'];ledger=rr['order_and_counts'];state=rr['initial_and_rng']
 need(pair['status']=='PASS_FORMAL_NCP_R_D_POST_TRAINING_FREEZE' and pair['request_sha256']=='R_HASH','audited R_D pair')
 need(ledger['steps']==780 and state['starting_rng_sha256']==initial['starting_RNG_sha256'],'R_D starting RNG and 780 steps')
 keys=order['batch_content_sha256_by_step']
 need(ledger['batch_content_keys_sha256']==hashlib.sha256(json.dumps(keys,separators=(',',':')).encode()).hexdigest(),'R_D complete paired batch content')
 emit(dict(event='R_D_pair_binding',receipt_sha256=q['bindings']['R_D_freeze']['sha256'],R_D_request_sha256=pair['request_sha256'],starting_rng_sha256=state['starting_rng_sha256'],batch_content_keys_sha256=ledger['batch_content_keys_sha256']))
""".replace('R_HASH', R_HASH)
PAIR_DHECK += ''' sp=J('S_D_freeze')
 sr=sp['results'];sl=sr['order_and_counts'];si=sr['initial_and_rng']
 need(sp['status']=='PASS_FORMAL_NCP_S_D_POST_TRAINING_FREEZE' and sp['request_sha256']=='S_HASH','audited S_D pair')
 need(sl['steps']==780 and si['starting_rng_sha256']==state['starting_rng_sha256'] and sl['batch_content_keys_sha256']==ledger['batch_content_keys_sha256'],'S_D paired RNG and complete batch content')
 need(sr['R_D_pair']['R_D_request_sha256']==pair['request_sha256'],'S_D baseline receipt linkage')
 emit(dict(event='S_D_pair_binding',receipt_sha256=q['bindings']['S_D_freeze']['sha256'],S_D_request_sha256=sp['request_sha256'],starting_rng_sha256=si['starting_rng_sha256'],batch_content_keys_sha256=sl['batch_content_keys_sha256']))
'''.replace('S_HASH', S_HASH)

PAIR_DHECK += ''' kp=J('K_D_freeze')
 kr=kp['results'];kl=kr['order_and_counts'];ki=kr['initial_and_rng']
 need(kp['status']=='PASS_FORMAL_NCP_K_D_POST_TRAINING_FREEZE' and kp['request_sha256']=='K_HASH','audited K_D pair')
 need(kl['steps']==780 and ki['starting_rng_sha256']==state['starting_rng_sha256'] and kl['batch_content_keys_sha256']==ledger['batch_content_keys_sha256'],'K_D paired RNG and complete batch content')
 need(kr['R_D_pair']['prior_request_sha256']==pair['request_sha256'] and kr['S_D_pair']['prior_request_sha256']==sp['request_sha256'],'K_D prior receipt linkage')
 emit(dict(event='K_D_pair_binding',receipt_sha256=q['bindings']['K_D_freeze']['sha256'],K_D_request_sha256=kp['request_sha256'],starting_rng_sha256=ki['starting_rng_sha256'],batch_content_keys_sha256=kl['batch_content_keys_sha256']))
'''.replace('K_HASH', K_HASH)



def record(p, remote=None):
    raw = p.read_bytes()
    return dict(path=remote or str(p), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def save(p, value):
    with p.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)


def stage():
    rp = R/'NCP_R_D_FC780_execution_request_v1.json'
    assert record(rp)['sha256'] == R_HASH
    old = json.loads(rp.read_bytes())
    audit = R/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json'
    a = json.loads(audit.read_bytes())
    assert a['status']=='PASS_FORMAL_NCP_R_D_POST_TRAINING_FREEZE' and a['request_sha256']==R_HASH
    assert a['results']['outputs']['counts']==old['counts']
    assert record(audit)['sha256']=='c58c873c984cc75df37c11140894837fff495b5592e551cbf9e1a724fad8137c'
    worker = R/'payload_v1/ncp_R_D_training_entry_v1.py'
    assert record(worker)['sha256']==old['bindings']['worker']['sha256']
    O.mkdir(exist_ok=False)
    raw = worker.read_bytes()
    edits = [
        ('NCP R_D only','NCP T_D only'),
        ('bcsp-ncp-R-D-FC780-training-v1','bcsp-ncp-T-D-FC780-training-v1'),
        ('new pending R training request','new pending T training request'),
        ("q['arm']=='R'", "q['arm']=='T'"),
        ('R_D request only','T_D request only'),
        ("arm='R',fold='D'","arm='T',fold='D'"),
        ("adapter.FCOnlyAdapter,'R',order", "adapter.FCOnlyAdapter,'T',order"),
        (" data.content_keys(manifest['folds']['D'],order,'D')",
         PAIR_DHECK.rstrip()+"\n data.content_keys(manifest['folds']['D'],order,'D')"),
    ]
    for src, dst in edits:
        assert raw.count(src.encode())==1,src
        raw=raw.replace(src.encode(),dst.encode(),1)
    ast.parse(raw)
    entry=O/'ncp_T_D_training_entry_v1.py'
    entry.write_bytes(raw)
    q=copy.deepcopy(old)
    root=q['install_root']
    q.update(schema='bcsp-ncp-T-D-FC780-training-v1',arm='T')
    q['counts']['autograd_grad']=10
    q['tmux_session']='ncp_T_D_FC780_o1g2ql_v1'
    q['output']=str(PurePosixPath(old['output']).with_name('NCP_T_D_FC780_o1g2ql_20261201_v1'))
    q['checkpoint_readback_paths']=[q['output']+'/'+n for n in ('initial-FC-state.pth','ckpt-last.pth')]
    q['control_paths']=[root+'/'+n for n in ('NCP_T_D_FC780_execution_request_v1.json',
                                           'T_D_authorization_once_v1.json','T_D_runtime_once_v1.json')]
    for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):
        q['parent']['environment'][k]=q['output']+'/'+k
    q['bindings']['worker']=record(entry,root+'/'+entry.name)
    q['bindings']['R_D_freeze']=record(audit,root+'/NCP_R_D_pair_freeze_v1.json')
    q['bindings']['S_D_freeze']=record(S_AUDIT,root+'/NCP_S_D_pair_freeze_v1.json')
    s_request=S/'pending_request_v1/NCP_S_D_FC780_execution_request_v1.json'
    assert record(s_request)['sha256']==S_HASH
    sq=json.loads(s_request.read_bytes());sa=json.loads(S_AUDIT.read_bytes())
    assert record(S_AUDIT)['sha256']=='2d19faf78ab99a75f1abef5cf149abc766b4ff488b6dbebb9b48d21185a6f55b'
    assert sa['status']=='PASS_FORMAL_NCP_S_D_POST_TRAINING_FREEZE' and sa['request_sha256']==S_HASH
    assert sa['results']['outputs']['counts']==sq['counts']==q['counts']
    for k in ('initial','initial_rng','order','reference_index','manifest','group_budget'):
        assert sq['bindings'][k]==old['bindings'][k]
    assert sq['identity']==old['identity'] and sq['checkpoint']==old['checkpoint']
    assert sa['results']['R_D_pair']['R_D_request_sha256']==R_HASH
    q['bindings']['K_D_freeze']=record(K_AUDIT,root+'/NCP_K_D_pair_freeze_v1.json')
    k_request=K/'pending_request_v1/NCP_K_D_FC780_execution_request_v1.json'
    assert record(k_request)['sha256']==K_HASH
    kq=json.loads(k_request.read_bytes());ka=json.loads(K_AUDIT.read_bytes())
    assert record(K_AUDIT)['sha256']=='6cda246d163074b926c4f56be829f3d1be4bf9e34a40d27f88dc7835a152b050'
    assert ka['status']=='PASS_FORMAL_NCP_K_D_POST_TRAINING_FREEZE' and ka['request_sha256']==K_HASH
    assert ka['results']['outputs']['counts']==kq['counts']==q['counts']
    for key in ('initial','initial_rng','order','reference_index','manifest','group_budget','R_D_freeze','S_D_freeze'):
        assert kq['bindings'][key]==q['bindings'][key]
    assert kq['identity']==q['identity'] and kq['checkpoint']==q['checkpoint']
    assert ka['results']['R_D_pair']['prior_request_sha256']==R_HASH
    assert ka['results']['S_D_pair']['prior_request_sha256']==S_HASH
    reuse={r['path']:r for r in kq['reused_assets']}
    prior=[kq['bindings'][key] for key in ('worker','S_D_freeze')]
    for path,r in zip(kq['control_paths'],ka['results']['outputs']['controls']):
        assert PurePosixPath(path).name==r['file']
        prior.append(dict(path=path,bytes=r['bytes'],sha256=r['sha256']))
    for r in ka['results']['outputs']['files'].values():
        prior.append(dict(path=kq['output']+'/'+r['file'],bytes=r['bytes'],sha256=r['sha256']))
    for r in prior:
        assert r['path'] not in reuse
        reuse[r['path']]=r
    assert len(reuse)==1346
    q['reused_assets']=list(reuse.values())
    for key in ('R_D_freeze','S_D_freeze'):
        assert reuse[q['bindings'][key]['path']]==q['bindings'][key]
    assert (q['lambda_band'],q['lambda_NCP'])==(kq['lambda_band'],kq['lambda_NCP'])
    q['revision']=dict(version=1,paired_R_D_request_sha256=R_HASH,paired_S_D_request_sha256=S_HASH,paired_K_D_request_sha256=K_HASH,arm='T',
                       project_cache_permission_expansion=False)
    q['evidence'].update(R_D_formal_training_freeze=record(audit),S_D_formal_training_freeze=record(S_AUDIT),K_D_formal_training_freeze=record(K_AUDIT))
    q['readiness']=dict(status='LOCAL_CANDIDATE_PENDING_READONLY_READINESS',
                        reused_assets_to_rehash=len(reuse),required_group_free_bytes=20132659200)
    q['qualification']='T_D FC780 paired from the original frozen D initial state with frozen band and native coverage preservation terms.'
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
    f.order=json.loads((R/'payload_v1/NCP_D_shared_order_with_content_keys_v1.json').read_bytes())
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
    worker=O/'ncp_T_D_training_entry_v1.py'
    mod=load('ncp_td_entry',worker)
    run=next(n for n in ast.parse(worker.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=='run')
    frozen=R/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json'
    order=f.order
    # Test actual runtime authorization and shared gate with the frozen science bindings.
    h='a'*64; ah='b'*64
    a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,
           explicit_user_authorization=True,user_authorization_text=h)
    r=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah)
    mod.authorize(q,h,a,ah,r)
    try:
        mod.authorize(dict(q,schema='bcsp-ncp-R-D-FC780-training-v1'),h,a,ah,r)
    except ValueError:
        pass
    else:
        raise AssertionError('R authorization accepted')
    refs={fold:dict(formal_freeze_pass=True,cases=order['canonical_case_ids']) for fold in ('C','D')}
    group=json.loads((B/'payload_v1/NCP_staged_group_budget_v2.json').read_bytes())
    initial_before=f.fc.fingerprint(model)
    data=load('ncp_D_data',B/'payload_v1/ncp_training_data_v1.py')
    rows={}
    for step in order['steps'][:2]:
        ids=step['case_ids']
        sample_batch=batch(ids)
        ref=sample_batch['native_reference']
        for i,cid in enumerate(ids):
            rows[cid]={k:sample_batch[k][i].numpy().copy() for k in ('H','Q','G','labels')}
            rows[cid].update(scale=sample_batch['scale'][i:i+1].numpy().copy(),
                             native=ref.native[i].numpy().copy(),masks=ref.masks[i].numpy().copy())
    fake_manifest={'folds':{'D':dict(canonical_ids=order['canonical_case_ids'],mother_sha256='a'*64,
                               cases={cid:dict(cache_sha256='b'*64,target_sha256=hashlib.sha256(v['G'].tobytes()).hexdigest())
                                      for cid,v in rows.items()})}}
    from ncp_reference_binding_v1 import bind_native, KERNEL_SHA256
    ops=data.make_ops(torch,np,SimpleNamespace(bind_native=bind_native,KERNEL_SHA256=KERNEL_SHA256),
                      rows,fake_manifest,'D',device='cpu')
    ids=order['steps'][0]['case_ids']
    probe=ops.batch(ids)
    assert probe['native_reference'].fold=='D'
    mask=probe['native_reference'].masks
    expected=torch.stack([torch.stack([(probe['labels']==region)&(probe['scale'][:,None]*probe['native_reference'].native<=tau) for tau in (2.,3.)],dim=1) for region in (0,1)],dim=1)
    assert mask.shape==(8,2,2,8192) and bool(mask.any(dim=-1).all()) and torch.equal(mask,expected)
    comparator=fixture.adapt.BoundTrainingLoss(f.legacy,'D',order['canonical_case_ids'])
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
    bad_loss=fixture.adapt.BoundTrainingLoss(f.legacy,'D',order['canonical_case_ids'])
    bad_loss.bind_batch(probe,list(reversed(ids)))
    try:
        bad_loss.objective(bridge,probe['Q'],prediction,probe['G'],'T',1.,probe['scale'],regions)
    except ValueError as exc:
        assert 'reference fold/order' in str(exc)
    else:
        raise AssertionError('mismatched native reference order accepted')
    initial=dict(model_fingerprint_before_FC_unfreeze=initial_before,starting_RNG_sha256=initial_before['rng'],
                 mother=q['checkpoint'])
    manifest=dict(folds={'D':dict(mother_sha256=q['checkpoint']['sha256'])})
    index=dict(status='FORMALLY_AUDITED_LOCAL_DERIVED_BINDINGS_SERVER_RAW_UNCHANGED',folds=refs)
    contract=json.loads((R/'payload_v1/NCP_D_shared_FC780_contract_v1.json').read_bytes())
    cleanup=json.loads((R/'payload_v1/NCP_C_formal_post_cleanup_receipt_v1.json').read_bytes())
    mod.validate(q,contract,order,manifest,index,group,initial,fixture.entry,0,20132659200,cleanup)
    with tempfile.TemporaryDirectory(prefix='ncp_td_cpu_') as name:
        root=Path(name).resolve(); out=root/'output'; out.mkdir()
        bogus=out/'extra.pth';bogus.write_bytes(b'fixture')
        testq=dict(q, parent=dict(project=str(root)),control_paths=[],
                   checkpoint_readback_paths=[str(out/n) for n in ('initial-FC-state.pth','ckpt-last.pth')],
                   request_sha256_runtime=h)
        events=[]
        loss=fixture.adapt.BoundTrainingLoss(f.legacy,'D',order['canonical_case_ids'])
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
        scope.update(q=testq, order=order, initial=initial, J={'R_D_freeze':pair,'S_D_freeze':s_pair,'K_D_freeze':k_pair}.__getitem__, emit=events.append,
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
        assert {e['event'] for e in events} >= {'R_D_pair_binding','S_D_pair_binding','K_D_pair_binding'}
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
                              mismatched_reference_order_rejected=True,fold_D_EJ_masks_exact_2_3_mm=True,
                              worker_sha256=record(worker)['sha256'],real_GPU_calls=0,real_training_steps=0)))


def rehash_reused(q):
    old=json.loads((K/'pending_request_v1/NCP_K_D_FC780_execution_request_v1.json').read_bytes())
    old_bound={r['path']:r for r in old['reused_assets']+list(old['bindings'].values())}
    extras=[r for r in q['reused_assets'] if r['path'] not in old_bound]
    assert len(old_bound)==1339 and len(extras)==7
    expected=hashlib.sha256(json.dumps(sorted((r['path'],r['bytes'],r['sha256']) for r in q['reused_assets']),
                                       separators=(',',':')).encode()).hexdigest()
    relative=[]
    for row in extras:
        p=PurePosixPath(row['path'])
        if str(p.parent)==old['install_root']: group='root'
        else:
            assert str(p.parent)==old['output']
            group='out'
        relative.append((group,p.name,row['bytes'],row['sha256']))
    body=f'''import os,socket,hashlib,json,time
from pathlib import Path
assert (socket.gethostname(),os.getuid())==({q['identity']['hostname']!r},1000)
p=Path({old['control_paths'][0]!r});assert p.resolve(strict=True)==p
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=={K_HASH!r}
q=json.loads(b);rr=q['reused_assets']+list(q['bindings'].values())
for group,name,size,h in {relative!r}:
 root=p.parent if group=='root' else Path(q['output']);rr.append(dict(path=str(root/name),bytes=size,sha256=h))
rr=list({{r['path']:r for r in rr}}.values());assert len(rr)==1346
start=time.monotonic();total=0
for r in rr:
 path=Path(r['path']);assert path.resolve(strict=True)==path and path.is_file(),str(path)
 a=path.stat();assert a.st_size==r['bytes'],str(path);h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):h.update(b);total+=len(b);assert time.monotonic()-start<45
 z=path.stat();assert h.hexdigest()==r['sha256'] and (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns),str(path)
index=hashlib.sha256(json.dumps(sorted((r['path'],r['bytes'],r['sha256']) for r in rr),separators=(',',':')).encode()).hexdigest()
print(json.dumps(dict(status='PASS_TD_REUSE_1346',files=len(rr),verified_index_sha256=index,hashed_bytes=total,remote_writes=0)))
'''
    compile(body,'<read-only-reuse>','exec')
    blob=base64.b85encode(zlib.compress(body.encode(),9)).decode()
    command=shlex.join(['/usr/bin/python3','-I','-S','-B','-c',f'import base64,zlib;exec(zlib.decompress(base64.b85decode({blob!r})))'])
    assert len(command.encode())<=2048,len(command.encode())
    (O/'reused_asset_readonly_source.py').write_text(body,encoding='utf-8')
    answer=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000',
                           'exec','--timeout','55','--',command],capture_output=True,timeout=65)
    (O/'reused_asset_readonly_stdout.bin').write_bytes(answer.stdout)
    (O/'reused_asset_readonly_stderr.bin').write_bytes(answer.stderr)
    if answer.returncode:
        raise RuntimeError((answer.stdout+answer.stderr).decode(errors='replace'))
    report=json.loads(answer.stdout)
    assert report['status']=='PASS_TD_REUSE_1346' and report['verified_index_sha256']==expected
    result=O/'reused_asset_readonly_receipt_v1.json'
    save(result,report)
    return result


def readiness_and_freeze():
    q=json.loads((O/'candidate.json').read_bytes())
    entry=O/'ncp_T_D_training_entry_v1.py'
    audit=R/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json'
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
g=[x.strip() for x in smi('--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free').split(',')]
idle=not smi('--query-compute-apps=pid')
root=Path({q['install_root']!r});out=Path({q['output']!r})
names=['ncp_T_D_training_entry_v1.py','NCP_K_D_pair_freeze_v1.json','NCP_T_D_FC780_execution_request_v1.json','T_D_authorization_once_v1.json','T_D_runtime_once_v1.json']
targets=[root/n for n in names]+[out]
assert root.is_dir() and out.parent.is_dir() and root.resolve()==root and out.parent.resolve()==out.parent
assert os.access(root,os.W_OK) and os.access(out.parent,os.W_OK)
assert s.run(['tmux','has-session','-t','=ncp_T_D_FC780_o1g2ql_v1'],capture_output=True,timeout=8).returncode!=0
hashes={{}}
for d in {prior_dirs!r}:
 for name in ('ckpt-last.pth','initial-FC-state.pth','events.jsonl','completion.json'):
  p=Path(d)/name;assert p.is_file() and not any(x.is_symlink() for x in (p,*p.parents))
  a=p.stat();h=hashlib.sha256()
  with p.open('rb') as f:
   for chunk in iter(lambda:f.read(2**20),b''):h.update(chunk)
  z=p.stat();assert (a.st_size,a.st_ino,a.st_mtime_ns)==(z.st_size,z.st_ino,z.st_mtime_ns)
  hashes[str(p)]=(z.st_size,h.hexdigest())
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
    assert len(old_names)==20
    checks=dict(same_gpu=g[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')],
                idle_GPU=r['idle'] and int(g[4])<=256 and int(g[5])>=20480,
                capacity=r['free']>=20132659200 and r['mem']>=8589934592,
                entire_group_deadline=r['epoch']+72000<=1796227140,
                fresh_targets=r['absent'],install_root=r['root_entries']==old_names,
                paired_artifacts=r['paired_artifacts']==expected)
    ready=O/'server_readonly_readiness.json'
    save(ready,dict(observed=r,checks=checks,remote_writes=0))
    print(json.dumps(checks),flush=True)
    if not all(checks.values()): raise SystemExit(2)
    reuse=rehash_reused(q)
    freeze(ready,reuse)


def freeze(ready,reuse):
    evidence=json.loads(ready.read_bytes())
    assert evidence['remote_writes']==0
    if not all(evidence['checks'].values()):
        raise SystemExit(2)
    q=json.loads((O/'candidate.json').read_bytes())
    entry=O/'ncp_T_D_training_entry_v1.py'
    audit=R/'post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json'
    old_names=evidence['observed']['root_entries']
    cpu_path=O/'CPU_T_D_receipt.json'
    cpu_evidence=json.loads(cpu_path.read_bytes())
    assert cpu_evidence['status']=='PASS' and cpu_evidence['worker_sha256']==q['bindings']['worker']['sha256']
    assert record(entry,q['bindings']['worker']['path'])==q['bindings']['worker']
    assert record(audit,q['bindings']['R_D_freeze']['path'])==q['bindings']['R_D_freeze']
    assert record(S_AUDIT,q['bindings']['S_D_freeze']['path'])==q['bindings']['S_D_freeze']
    assert record(K_AUDIT,q['bindings']['K_D_freeze']['path'])==q['bindings']['K_D_freeze']
    q['evidence'].update(T_D_CPU=record(cpu_path),T_D_readiness=record(ready),T_D_reused_assets=record(reuse))
    q['readiness']['status']='FROZEN_PENDING_SEPARATE_INSTALL_AND_EXECUTION'
    dest=O/'pending_request_v1';dest.mkdir()
    request=dest/'NCP_T_D_FC780_execution_request_v1.json'
    save(request,q)
    files=[dict(local=str(path),remote=remote,**{k:record(path)[k] for k in ('bytes','sha256')})
           for path,remote in ((entry,q['bindings']['worker']['path']),
                               (K_AUDIT,q['bindings']['K_D_freeze']['path']), (request,q['control_paths'][0]))]
    save(dest/'future_payload_sources_v1.json',dict(files=files,files_count=3,new_directories=[],
         existing_install_root=q['install_root'],expected_existing_root_members=old_names,
         reused_assets=q['reused_assets'],reused_asset_count=len(q['reused_assets']),
         paths_must_remain_absent=[files[0]['remote'],files[1]['remote'],*q['control_paths'],q['output']],
         installation_authorized=False,training_authorized=False))
    save(dest/'P3_T_D_receipt_v1.json',dict(status='PASS_P3_T_D_PENDING_AUTHORIZATION',
         request=record(request),CPU=record(cpu_path),readiness=record(ready),R_D_freeze=record(audit),S_D_freeze=record(S_AUDIT),K_D_freeze=record(K_AUDIT),reused_asset_rehash=record(reuse)))
    request_record=record(request)
    with (dest/(request.name+'.sha256')).open('x',encoding='ascii',newline='\n') as f:
        f.write(request_record['sha256']+'  '+request.name+'\n')
    assert record(request)==request_record
    print(json.dumps(request_record))


if __name__=='__main__':
    if sys.argv[1]=='stage': stage()
    elif sys.argv[1]=='cpu': cpu()
    elif sys.argv[1]=='cpu-validation':
        run=subprocess.run([sys.executable,'-I','-B',__file__,'cpu'],capture_output=True,timeout=45)
        (O/'CPU_T_D_validation_stdout.bin').write_bytes(run.stdout)
        (O/'CPU_T_D_validation_stderr.bin').write_bytes(run.stderr)
        if run.returncode: raise RuntimeError(run.stderr.decode(errors='replace'))
        result=json.loads(run.stdout.splitlines()[-1]); assert result['status']=='PASS'
        save(O/'CPU_T_D_receipt.json',result)
        print(json.dumps(result))
    else:
        assert sys.argv[1]=='readiness'
        readiness_and_freeze()
