"""Freeze constructor-only correction; no server writes or authorization creation."""
from pathlib import Path,PurePosixPath
import copy,hashlib,json
HERE=Path(__file__).resolve().parent
OUT=HERE/'constructor_request_v2'
OLD_SHA='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f'
def load(p):return json.loads(p.read_bytes())
def record(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(name,v):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
    oldpath=HERE/'SBC_P0b_pilot15_execution_request_mt93wz_v1.json';assert record(oldpath)['sha256']==OLD_SHA
    old=load(oldpath);q=copy.deepcopy(old)
    cpu=HERE/'constructor_cpu_regression_v1/CPU_receipt_v1.json';c=load(cpu)
    assert c['status']=='REAL_SEED_BUILDER_CPU_REGRESSION_PASS_NOT_CUDA_ADMISSION'
    assert len(c['checks'])==7 and all(r['status']=='PASS' for r in c['checks']) and not c['CUDA_initialized']
    source_index=load(HERE/'constructor_cpu_regression_v1/source_bindings_v1.json')
    for r in source_index:assert record(Path(r['path']))==r
    audit=HERE/'failed_pilot_freeze_audit_v1/formal_failure_freeze_receipt_v1.json'
    assert load(audit)['status']=='FORMAL_READONLY_FAILURE_FREEZE_AUDIT_PASS'
    adapter=HERE/'sbc_constructor_adapter_v1.py'
    install=PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2')
    name='SBC_P0b_pilot15_execution_request_mt93wz_v2.json'
    q.update(schema='bcsp-sbc-p0b-pilot15-v2',install_root=str(install),
        output='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2',
        control_paths=[str(install/n) for n in (name,'authorization_v2.json','runtime_v2.json')])
    q['bindings']['prefix']=dict(record(adapter),path=str(install/adapter.name))
    q['evidence']['constructor_CPU']=record(cpu);q['evidence']['prior_failure_freeze_audit']=record(audit)
    q['revision']=dict(previous_consumed_request_sha256=OLD_SHA,
        change='Replace RBSS seed-rewriting constructor with isolated SBC adapter preserving original registered donor seed guard.',
        initialization='Original frozen parent _build is returned by identity; no seed tuple rewriting.',
        preserved='Mother checkpoint, original parent/RBSS sources, fifteen cases and labels, graph, FC boundary, resources and15/15/0/0/0 counts.',
        fresh_paths='New install/control and output roots; preserve all old failure artifacts.',
        current_server_probe_performed=False,revalidate_identity_assets_resources_targets_before_installation_and_execution=True)
    q['qualification']='Constructor-only CPU regression passed through actual frozen seed-builder guard; complete model/Mamba/CUDA and real band support remain unverified.'
    assert q['parent']==old['parent'] and q['cases']==old['cases'] and q['checkpoint']==old['checkpoint']
    assert q['counts']==old['counts'] and q['resources']==old['resources'] and q['identity']==old['identity'] and q['boundary']==old['boundary']
    assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized']
    assert not set(q['control_paths'])&set(old['control_paths']) and q['output']!=old['output']
    for k in q['bindings']:
        if k!='prefix':assert q['bindings'][k]==old['bindings'][k]
    OUT.mkdir(exist_ok=False);save(name,q)
    request=record(OUT/name)
    save('minimal_new_payload_sources_v2.json',dict(status='LOCAL_SOURCE_LIST_ONLY_TRANSPORT_NOT_CREATED',
        files=[dict(local=record(adapter),target=q['bindings']['prefix']['path']),dict(local=request,target=q['control_paths'][0])],
        new_install_directory=str(install),reused_installed_bindings={k:r for k,r in q['bindings'].items() if k!='prefix'},
        reused_labels=[r['labels'] for r in q['cases']],request_sha256=request['sha256']))
    save('constructor_revision_review_v2.json',dict(status='ISOLATED_CONSTRUCTOR_CPU_AND_NEW_REQUEST_LOCAL_FREEZE_PASS',
        review_type='Bounded local review; no independent review or real CUDA pass claimed',
        constructor=record(adapter),CPU=record(cpu),old_failure_audit=record(audit),new_request=request,
        preserved_contracts=['unchanged original parent guard and function identity','same LQI/SCQ-B/OASG assembly body and39907012 parameter assertion',
            'fixed donor2026112102/head2026112402','strict full checkpoint loading in unchanged worker',
            'same15 cases/labels/data hashes and15full+15FC, zero loss/backward/update',
            'unchanged resources and no retry/resume','old failure/code/request retained'],
        regression_scope='Real original _source/_compile/_build and old seed_builder plus actual SBC build_model-to-parent path. Legacy constructor is stopped deliberately before a full model or Mamba is created.',
        transport_frozen=False,server_operations=0,GPU_runs=0,new_execution_authorized=False))
    save('evidence_sha256_index_v2.json',dict(files=[record(p) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
    print(json.dumps(dict(status='NEW_REQUEST_FROZEN_AWAITING_AUTHORIZATION',request_sha256=request['sha256'],constructor_CPU_pass='7/7',server_operations=0)))
if __name__=='__main__':main()
