"""Freeze local candidate identities; no connection, package, install or execution."""
import copy,hashlib,json
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
    with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,allow_nan=False)
def main():
    previous=HERE.parent/'p0c_remaining300_preparation_v1';old=load(previous/'SBC_P0c_remaining300_execution_request_mt93wz_v1.json')
    lock=load(HERE/'P1_fixed40_batches_v1.json');ledger=load(HERE/'P1_remaining_call_ledger_v1.json')
    pilot=load(HERE.parent/'p0b_pilot15_preparation_v1/constructor_request_v2/SBC_P0b_pilot15_execution_request_mt93wz_v2.json')
    cpu=load(HERE/'CPU_validation_v2/receipt_v1.json');assert cpu['status']=='ARTIFICIAL_CPU_CONTRACT_PASS_NOT_CUDA_OR_SCIENCE_PASS'
    for name,h in cpu['source_sha256'].items():assert rec(HERE/name)['sha256']==h
    install=PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1')
    output='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P1_calibration_mt93wz_v1'
    bindings={};sources={}
    for key,p in dict(worker=HERE/'sbc_p1_entry_v1.py',core=HERE/'sbc_p1_core_v1.py',launcher=HERE/'sbc_p1_launcher_v1.py',
                      loss=HERE.parent/'p1_isolated_cpu_v1/bcsp_sbc_loss_v1.py',batches=HERE/'P1_fixed40_batches_v1.json',ledger=HERE/'P1_remaining_call_ledger_v1.json').items():
        r=rec(p);bindings[key]=dict(r,path=str(install/p.name));sources[key]=r
    bindings.update({k:old['bindings'][k] for k in ('constructor','native','capture')})
    refs=load(previous/'server_readonly_mt93wz_v1/reused_assets_to_bind_v1.json');refs={p:r for p,r in refs.items() if '/points/' not in p}
    def add(r):
        v={k:r[k] for k in ('bytes','sha256')};assert r['path'] not in refs or refs[r['path']]==v;refs[r['path']]=v
    cases=copy.deepcopy(lock['cases']);seen={r['case_id'] for r in cases};pilotcache={r['case_id']:r for r in old['pilot']['caches']}
    for r in pilot['cases']:
        if r['case_id'] not in seen:
            rr=copy.deepcopy(r);rr['cache']=pilotcache[rr['case_id']];cases.append(rr);seen.add(rr['case_id'])
    needed=set(sum(lock['batches'],[]))|set(sum(lock['B8_replay_batches'],[]));cases=[r for r in cases if r['case_id'] in needed];assert len(cases)==len(needed)
    for r in cases:
        for k in ('point','labels','cache'):add(r[k])
    for r in (old['checkpoint'],*old['bindings'].values()):
        if r not in (old['bindings']['worker'],old['bindings']['stats']):add(r)
    chamfer=[dict(path=p,**r) for p,r in refs.items() if p.endswith('/extensions/chamfer_dist/__init__.py')];assert len(chamfer)==1
    q=dict(schema='bcsp-sbc-p1-cuda-v1',status='LOCAL_CANDIDATE_PENDING_READONLY_READINESS',execution_authorized=False,training_authorized=False,
        parent=old['parent'],identity=old['identity'],resources=old['resources'],install_root=str(install),output=output,
        control_paths=[str(install/n) for n in ('SBC_P1_calibration_execution_request_mt93wz_v1.json','authorization_v1.json','runtime_v1.json')],
        bindings=bindings,checkpoint=old['checkpoint'],chamfer=chamfer[0],cases=cases,
        reused_assets=[dict(path=p,**r) for p,r in sorted(refs.items())],model_seed=2026112102,head_seed=2026112402,
        counts=dict(full_forward=20,native_FC_calls=20,extra_FC_forward=35,autograd_grad=23,backward=28,optimizer_step=0),
        lambda_values=dict(lambda_H=None,lambda_band=None),
        loss_evaluations=dict(L0=36,H=12,B=12,S=12),
        protocol=load(HERE/'SBC_P1_calibration_preparation_request_v1.json'),
        evidence=dict(CPU=rec(HERE/'CPU_validation_v2/receipt_v1.json'),full315_audit=rec(previous/'post_collection_freeze_audit_v1/formal_post_collection_freeze_receipt_v1.json')),
        boundary=dict(new_full_model_forward=20,optimizer_updates=0,training=False,development=False,BNCal=False,automatic_retry=False,resume=False))
    save('local_candidate_v1.json',q);save('minimal_future_payload_sources_v1.json',sources)
    print(json.dumps(dict(status=q['status'],unique_cases=len(cases),reused_asset_files=len(refs),new_payload_files=6)))
if __name__=='__main__':main()
