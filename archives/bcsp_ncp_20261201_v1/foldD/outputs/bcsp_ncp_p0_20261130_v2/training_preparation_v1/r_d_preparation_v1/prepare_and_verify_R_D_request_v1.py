"""Versioned D-only binding and CPU contract regression before the final pending request."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[4]
T=Path(__file__).resolve().parent.parent
D=T/'r_d_preparation_v1'
C=T/'r_c_final_preparation_v1/checkpoint_readback_revision_v6'
SBC=ROOT/'outputs/bcsp_sbc_20261128_v2/d1_training_preparation_v1'
ARCHIVE=Path('E:/ResearchBackups/AdaPoinTr/BCSP_NCP/2026-12-01_foldC_archive_v1')
DEPLOY='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_D_FC780_o1g2ql_20261201_v1'
OUT='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/NCP_R_D_FC780_o1g2ql_20261201_v1'
C_REQUEST_SHA='d529bcf0df883896f815b36c15c155832b9df736079906212b017c18d531dafc'
C_CLEANUP_SHA='98c1cd22ec27bfcd6731bc30169a81c6fe46fddd1135fd868ffdbf99e1f4b18d'
D_MOTHER_SHA='90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048'


def read(p):
    return json.loads(Path(p).read_bytes())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def record(p):
    p=Path(p).resolve()
    with p.open('rb') as f:
        return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(p,v):
    with p.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(v,f,indent=2,allow_nan=False,ensure_ascii=False);f.write('\n')
    return record(p)


def load(p,name):
    spec=importlib.util.spec_from_file_location(name,p)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def checked_asset(rec):
    assert record(rec['path'])==rec
    return Path(rec['path'])


def dict_digest(records):
    return sha(json.dumps(sorted((r['path'],r['bytes'],r['sha256']) for r in records),
                          separators=(',',':')).encode())


def write_worker(target):
    s=(C/'ncp_R_C_training_entry_v6.py').read_text(encoding='utf-8-sig')
    def change(old,new):
        nonlocal s
        assert old in s,old
        s=s.replace(old,new)
    change('NCP R_C only.','NCP R_D only.')
    change('bcsp-ncp-R-C-FC780-training-v1','bcsp-ncp-R-D-FC780-training-v1')
    change("'C'","'D'")
    change('2026112101','2026112102')
    change('d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022',D_MOTHER_SHA)
    change('R_C request only','R_D request only')
    change('frozen C donor','frozen D donor')
    change('C mother metadata','D mother metadata')
    change('ncp_C_constructor','ncp_D_constructor')
    change('sbc_RD_support','ncp_RD_support')
    change('def validate(q,contract,order,manifest,index,group,initial,gate,now,free):',
           '''def validate_handoff(q,cleanup):
 need(q['bindings']['C_cleanup_receipt']['sha256']==##CLEANUP## and cleanup['status']=='VERIFIED_EXACT_551_C_FILE_CLEANUP' and cleanup['removed_files']==551 and cleanup['removed_directories']==0 and cleanup['free_space_gate_pass'] and cleanup['hostname']==q['identity']['hostname'],'C archive-and-cleanup handoff')

def validate(q,contract,order,manifest,index,group,initial,gate,now,free,cleanup):'''.replace('##CLEANUP##',repr(C_CLEANUP_SHA)))
    change(' gate.validate(q,contract,order,index,group,now,free)',
           ''' gate.validate(q,contract,order,index,group,now,free)
 validate_handoff(q,cleanup)
 need(contract['fold']=='D' and contract['arms']==['R','S','K','T'] and order['source_order_sha256']==q['D_source_order_sha256'] and len(order['batch_content_sha256_by_step'])==780,'exact D matrix and inherited batch order')''')
    change(" parent=q['parent'];torch,np,helper,_=native.prepare_models(parent,support);helper._MONITOR=None",
           " parent=q['parent'];torch,np,helper,_=native.prepare_models(parent,support);helper._MONITOR=None")
    change("disk.f_bavail*disk.f_frsize)\n data.content_keys","disk.f_bavail*disk.f_frsize,J('C_cleanup_receipt'))\n data.content_keys")
    change(" group_feasible(group,disk.f_bavail*disk.f_frsize,time.time())\n sys.addaudithook",
           " group_feasible(group,disk.f_bavail*disk.f_frsize,time.time())\n validate_handoff(q,json.loads(support.exact(q['bindings']['C_cleanup_receipt']).read_bytes()))\n sys.addaudithook")
    # Make the already-audited D seed explicit in the original constructor call.
    change('constructor.build_model(parent,support,torch,helper,2026112102,2026112402)',
           "constructor.build_model(parent,support,torch,helper,q['mother_seed'],2026112402)")
    compile(s,str(target),'exec')
    with target.open('x',encoding='utf-8',newline='\n') as f:
        f.write(s)


def main():
    prereq=read(D/'D_initial_checkpoint_CPU_verification_v1.json')
    assert prereq['status']=='PASS_FROZEN_D_MOTHER_AND_INITIAL_FC_RNG_CPU'
    c_req=C/'pending_request_v6/NCP_R_C_FC780_execution_request_v6.json'
    assert record(c_req)['sha256']==C_REQUEST_SHA
    old=read(c_req)
    q=deepcopy(old)
    shared=read(T/'NCP_twofold_shared_training_contract_v1.json')
    d=shared['matrix']['D']
    assert d['mother_sha256']==D_MOTHER_SHA
    assert [d[k] for k in ('per_arm_steps','exposures_each','drops_each')]==[780,6240,60]
    assert d['arms']==['R','S','K','T'] and d['restart_from_N_each_arm'] and not d['reuse_historical_R_S_as_paired_arms']
    assert q['lambda_band']==shared['lambda_band'] and q['lambda_NCP']==shared['lambda_NCP']
    cleanup=ARCHIVE/'server_cleanup_execution_v1/formal_post_cleanup_receipt_v1.json'
    assert record(cleanup)['sha256']==C_CLEANUP_SHA
    handoff=read(cleanup)
    assert handoff['status']=='VERIFIED_EXACT_551_C_FILE_CLEANUP' and handoff['free_space_gate_pass']
    backup=read(ARCHIVE/'server_training_backup_receipt_v1.json')
    assert backup['status']=='FOLD_C_REMOTE_TRAINING_EVIDENCE_BACKED_UP_AND_VERIFIED'
    for f in backup['final_checkpoints']:
        rec=record(f['local'])
        assert (rec['bytes'],rec['sha256'])==(f['remote']['bytes'],f['remote']['sha256'])
    archive_record=read(ARCHIVE/'local_code_results_archive_receipt_v1.json')['archive']
    checked_asset(archive_record)

    readiness=read(D/'resource_readonly_receipt_v1.json')
    stage_reuse=read(D/'reuse_readonly_receipt_v1.json')
    assert readiness['status']=='PASS_D_TARGETS_SAME_GPU_RESOURCES' and readiness['missing_targets']==[DEPLOY,OUT]
    assert readiness['gpu'][0]==q['identity']['gpu_uuid']==read(T/'group_budget_and_reservation_v1.json').get('GPU_UUID',q['identity']['gpu_uuid'])
    assert readiness['epoch']+72000<readiness['deadline_epoch'] and readiness['free_bytes']>=20132659200
    assert shutil.disk_usage('E:/').free>=38654705664

    original_order=checked_asset(d['shared_order'])
    order=read(original_order)
    ids=order['canonical_case_ids']
    assert len(ids)==len(set(ids))==315 and len(order['permutations_20x315'])==len(order['drops'])==20
    assert (order['batch_size'],order['epochs'],order['updates'],order['exposures'],order['drops_count'])==(8,20,780,6240,60)
    for epoch,perm in enumerate(order['permutations_20x315']):
        assert sorted(perm)==list(range(315))
        for step in range(39):
            i=epoch*39+step
            indices=perm[step*8:step*8+8]
            assert order['steps'][i]==dict(step=i+1,epoch=epoch,batch_index=step,indices=indices,case_ids=[ids[x] for x in indices])
        assert order['drops'][epoch]==dict(epoch=epoch,indices=perm[312:],case_ids=[ids[x] for x in perm[312:]])
    initial_path=checked_asset(d['shared_initial_authority'])
    assert record(initial_path)==prereq['initial_contract']
    initial=read(initial_path)
    assert initial['mother']['sha256']==D_MOTHER_SHA and initial['model_seed']==2026112102 and initial['construction_seed']==2026112807
    assert len(initial['common_FC_tensor_sha256'])==4

    c_payload=T/'r_c_final_preparation_v1/payload_v1'
    def existing_binding(k):
        r=old['bindings'][k]
        path=c_payload/Path(r['path']).name
        assert all(record(path)[f]==r[f] for f in ('bytes','sha256'))
        return path
    manifest=read(existing_binding('manifest'))
    index=read(existing_binding('reference_index'))
    fold=manifest['folds']['D']
    assert fold['canonical_ids']==ids and fold['mother_sha256']==D_MOTHER_SHA
    for f in ('C','D'):
        refs=index['folds'][f]
        assert refs['formal_freeze_pass'] and len(refs['cases'])==315 and set(refs['cases'])==set(manifest['folds'][f]['cases'])
    for cid in ids:
        x,ref=fold['cases'][cid],index['folds']['D']['cases'][cid]
        assert (x['case_id'],x['fold'],x['role'],x['mother_sha256'],x['target_sha256'])==(ref['case_id'],'D','train',ref['mother_sha256'],ref['target_sha256'])
    keys=[]
    for row in order['steps']:
        ledgers=[]
        for case in row['case_ids']:
            v=fold['cases'][case]
            ledgers.append({'case_id':case,'source_id':v['source_id'],'cache':v['cache_sha256'],
                            **{k:v['array_hashes'][k] for k in ('H','Q','labels')},'G':v['target_sha256']})
        keys.append(sha(json.dumps(ledgers,sort_keys=True,separators=(',',':')).encode()))
    assert len(keys)==780
    order.update(fold='D',source_order_sha256=d['shared_order']['sha256'],batch_content_sha256_by_step=keys)
    data=load(existing_binding('data'),'bound_ncp_training_data')
    assert data.content_keys(fold,order,'D')==keys

    legacy_request=read(SBC/'SBC_R_D_FC780_execution_request_mt93wz_v1.json')
    sbc_contract_path=SBC/'D1_shared_contract_v1.json'
    contract=read(sbc_contract_path)
    assert record(sbc_contract_path)['sha256']==legacy_request['bindings']['contract']['sha256']
    assert contract['optimizer']==d['optimizer'] and contract['fold']=='D' and not contract['execution_authorized']
    contract.update(arms=d['arms'],NCP_lambda_band=shared['lambda_band'],NCP_lambda_keep=shared['lambda_NCP'],
                    source_SBC_contract_sha256=record(sbc_contract_path)['sha256'],
                    NCP_twofold_contract_sha256=record(T/'NCP_twofold_shared_training_contract_v1.json')['sha256'])
    constructor=ROOT/'outputs/bcsp_sbc_20261128_v2/p0b_pilot15_preparation_v1/sbc_constructor_adapter_v1.py'
    assert record(constructor)['sha256']==legacy_request['bindings']['constructor']['sha256']
    assert constructor.read_text(encoding='utf-8-sig').replace('SEED = 2026112102','SEED = 2026112101')==existing_binding('constructor').read_text(encoding='utf-8-sig')
    deployed=D/'payload_v1'
    deployed.mkdir(exist_ok=True)
    assert not any(deployed.iterdir())
    payload={}
    def mapped(k,name,src=None,obj=None):
        p=deployed/name
        if obj is not None:
            r=save(p,obj)
        elif src:
            with Path(src).open('rb') as f,p.open('xb') as g:
                shutil.copyfileobj(f,g)
            r=record(p)
        else:
            r=record(p)
        binding=dict(r,path=DEPLOY+'/'+name)
        payload[k]=dict(local=r['path'],remote=binding)
        q['bindings'][k]=binding

    write_worker(deployed/'ncp_R_D_training_entry_v1.py')
    mapped('worker','ncp_R_D_training_entry_v1.py')
    mapped('constructor','sbc_constructor_adapter_v1.py',src=constructor)
    mapped('contract','NCP_D_shared_FC780_contract_v1.json',obj=contract)
    mapped('order','NCP_D_shared_order_with_content_keys_v1.json',obj=order)
    mapped('initial','D1_shared_initial_state_v1.json',src=initial_path)
    mapped('initial_rng','SBC_R_D_initial_FC_rng.pth',src=checked_asset(prereq['initial_rng']))
    mapped('C_cleanup_receipt','NCP_C_formal_post_cleanup_receipt_v1.json',src=cleanup)

    rd_mother=initial['mother']
    prior={r['path']:r for r in old['reused_assets']+list(old['bindings'].values())+[rd_mother]}
    assert stage_reuse['status']=='PASS_C_WORKER_REUSE_AND_D_MOTHER' and stage_reuse['source_request_sha256']==C_REQUEST_SHA
    assert len(prior)==stage_reuse['verified_files']==1315 and dict_digest(prior.values())==stage_reuse['verified_paths_digest']
    eligible={r['path']:r for r in old['reused_assets']+list(q['bindings'].values())+[rd_mother]}
    reused=[r for p,r in eligible.items() if p in prior]
    assert all(prior[r['path']]==r for r in reused)
    forbidden={row['remote']['path'] for row in read(ARCHIVE/'candidate_cleanup_scope_C_v1.json')['files']}
    assert not set(eligible).intersection(forbidden), 'No dependency on deleted C artifacts'
    q.update(schema='bcsp-ncp-R-D-FC780-training-v1',fold='D',mother_seed=2026112102,checkpoint=rd_mother,
             output=OUT, install_root=DEPLOY, D_source_order_sha256=d['shared_order']['sha256'],
             reused_assets=reused,transport_not_yet_frozen=True,tmux_session='ncp_R_D_FC780_o1g2ql_v1',
             control_paths=[DEPLOY+'/'+n for n in ('NCP_R_D_FC780_execution_request_v1.json',
                 'R_D_authorization_once_v1.json','R_D_runtime_once_v1.json')],
             checkpoint_readback_paths=[OUT+'/initial-FC-state.pth',OUT+'/ckpt-last.pth'])
    for key in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):
        q['parent']['environment'][key]=OUT+'/'+key
    q['readiness']=dict(status='LOCAL_AND_REMOTE_READONLY_D_READY_PENDING_INSTALL_AND_EXECUTION_AUTHORIZATION',
        same_container_and_GPU_as_C=True,reused_assets_verified=len(reused),required_group_free_bytes=20132659200,
        deadline_Beijing='2026-12-02 23:59',scheduling_reservation=record(T/'group_budget_and_reservation_v1.json'),
        earliest_stage='R_D_only',D_matrix_arms=d['arms'],new_remote_targets_absent=[DEPLOY,OUT],server_writes=0)
    q['revision']=dict(version=1,baseline_R_C_v6_sha256=C_REQUEST_SHA,project_cache_permission_expansion=False,
        fold_delta='D mother, saved initial bytes, historical exact order plus derived content keys, new D paths and authenticated C handoff')
    q['qualification']='GPU already admitted for frozen FC/loss graph; D-only control and data-binding checks are CPU tests.'
    q['evidence']=dict(C_v6_request=record(c_req),C_cleanup=record(cleanup),C_backup=record(ARCHIVE/'server_training_backup_receipt_v1.json'),
        D_mother_CPU=record(D/'D_initial_checkpoint_CPU_verification_v1.json'),D_original_order=d['shared_order'],
        matrix=record(T/'NCP_twofold_shared_training_contract_v1.json'),server_reuse=record(D/'reuse_readonly_receipt_v1.json'),
        server_resource=record(D/'resource_readonly_receipt_v1.json'),**{k:old['evidence'][k] for k in
                ('CUDA_weighted_graph','CPU_actual_four_provider_sources','CPU_actual_metadata','CPU_checkpoint_readback_v6','reference630')})

    worker=load(payload['worker']['local'],'ncp_RD_worker')
    gate=load(existing_binding('gate'),'ncp_RD_gate')
    group=read(existing_binding('group_budget'))
    checks=[]
    def valid(candidate=q, order_doc=order, cleanup_doc=handoff, early=readiness['epoch'], free=readiness['free_bytes']):
        worker.validate(candidate,contract,order_doc,manifest,index,group,initial,gate,early,free,cleanup_doc)
    def reject(fn,message):
        try:
            fn()
        except ValueError as e:
            assert message in str(e),(message,str(e))
        else:
            raise AssertionError(message)
        checks.append(message)
    valid()
    checks.append('D validation with frozen inputs')
    reject(lambda:valid(dict(q,mother_seed=2026112101)),'R_D request only')
    reject(lambda:valid(dict(q,checkpoint=old['checkpoint'])),'frozen D donor')
    reject(lambda:valid(order_doc=dict(order,source_order_sha256='0'*64)),'exact D matrix')
    reject(lambda:valid(cleanup_doc=dict(handoff,removed_files=550)),'C archive-and-cleanup handoff')
    reject(lambda:valid(free=20132659199),'whole-group storage')
    reject(lambda:valid(early=readiness['deadline_epoch']-71999),'whole-group deadline')
    bad=deepcopy(order)
    bad['steps'][0]['case_ids'][0],bad['steps'][0]['case_ids'][1]=reversed(bad['steps'][0]['case_ids'][:2])
    reject(lambda:data.content_keys(fold,bad,'D'),'all780 actual content keys')
    fixture_root=D/'artificial_windows_project'
    fixture_out=fixture_root/'D_output'
    fixture_checkpoint_reads=[str(fixture_out/name) for name in ('initial-FC-state.pth','ckpt-last.pth')]
    guard_q=dict(q, parent=dict(q['parent'],project=str(fixture_root)),checkpoint_readback_paths=fixture_checkpoint_reads)
    guard=worker.project_file_guard(guard_q,fixture_out)
    for p in fixture_checkpoint_reads:
        guard('open',(p,'xb',0))
        guard('open',(p,'rb',0))
    reject(lambda:guard('open',(str(fixture_root/'C_output/initial-FC-state.pth'),'rb',0)),'unbound project read')
    reject(lambda:guard('open',(str(fixture_out/'other.pth'),'wb',0)),'unbound training write')
    checks.append('D exact checkpoint save/readback path rules')
    h='a'*64;ah='b'*64
    a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,
           user_authorization_text='Artificial CPU authorization check '+h)
    r=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah)
    worker.authorize(q,h,a,ah,r)
    reject(lambda:worker.authorize(q,h,dict(a,request_sha256='c'*64),ah,r),'separate exact hash authorization')
    reject(lambda:worker.authorize(q,h,a,ah,dict(r,authorization_sha256='c'*64)),'runtime binding')
    checks.append('D artificial exact authorization only')
    cpu=save(D/'R_D_CPU_contract_receipt_v1.json',dict(status='PASS_TARGETED_D_ENTRY_CPU_CONTRACT',
        checks=checks,validated_existing_D_checkpoint=True,steps_verified=780,exposures=6240,dropped_positions=60,
        CUDA_calls=0,forwards=0,training_steps=0,payload=payload))
    p3=save(D/'R_D_P3_freeze_review_v1.json',dict(status='PASS_R_D_PREPARATION_ORIGINAL_CONTRACT',
        worker=q['bindings']['worker'],CPU=cpu,server_reuse=q['evidence']['server_reuse'],resources=q['evidence']['server_resource'],
        C_handoff=q['evidence']['C_cleanup'],scientific_changes=False,training_authorized=False))
    q['evidence'].update(D_CPU=cpu,D_P3=p3)
    path=D/'NCP_R_D_FC780_execution_request_v1.json'
    request=save(path,q)
    with (D/(path.name+'.sha256')).open('x',encoding='ascii',newline='\n') as f:
        f.write(request['sha256']+'  '+path.name+'\n')
    assert read(path)==q and record(path)==request
    save(D/'R_D_pending_request_freeze_receipt_v1.json',dict(status='FROZEN_R_D_PENDING_INSTALLATION_AND_SEPARATE_EXECUTION_AUTHORIZATION',
        request=request,CPU=cpu,P3=p3,new_payload=payload,reused_assets=len(reused),fresh_target_readonly=readiness,
        training=False,server_writes=0))
    print(json.dumps(dict(request=request,checks=len(checks),reused_assets=len(reused),new_payload_files=len(payload)+1)))


if __name__=='__main__':
    main()
