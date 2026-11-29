"""Local data identity lock for request preparation. No model or GPU execution."""
from pathlib import Path,PurePosixPath
import copy,hashlib,json
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PILOT=HERE.parent/'p0b_pilot15_preparation_v1'
FROZEN=PILOT/'constructor_request_v2'
def load(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(name,v):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
    oldp=FROZEN/'SBC_P0b_pilot15_execution_request_mt93wz_v2.json';assert rec(oldp)['sha256']=='c785139a4cde429ecabfcd9287e5f616127a8ed70ef2d47cb1908c12e2c61892'
    old=load(oldp);auditroot=FROZEN/'post_collection_freeze_audit_v2'
    audit=load(auditroot/'formal_post_collection_freeze_receipt_v2.json')
    assert audit['status']=='FORMAL_READONLY_POST_COLLECTION_FREEZE_AUDIT_PASS' and audit['support_pass_cases']==15
    pcpath=auditroot/'downloaded/completion.json';pc=load(pcpath)
    assert rec(pcpath)['sha256']=='608aa72179e6cd3102cd4b992b64bd8f0954eb55374c9776c33bc48d0acdf821'
    pilotids=[c['case_id'] for c in pc['cases']];assert pilotids==[r['case_id'] for r in old['cases']]
    foldp=ROOT/'outputs/cranial_bcsp_geov1_20261024/consolidated_binding_v1/fold_binding.json'
    assert rec(foldp)['sha256']=='cbd96c29002b959e6a05e0ccbf6d57e7a6134e4394f2013472c3944b1a641f90'
    fold=load(foldp)['folds']['D'];ids=fold['train_case_ids']
    assert len(ids)==315 and len(set(ids))==315 and not set(ids)&set(fold['dev_case_ids'])
    newids=[cid for cid in ids if cid not in set(pilotids)];assert len(newids)==300
    originals={r['case_id']:r for r in load(HERE.parent/'p0a_readonly_v1/D315_label_point_identity_readonly_v1.json')['files']}
    install=PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1')
    q=copy.deepcopy(old);q.update(schema='bcsp-sbc-p0c-remaining300-v1',status='LOCAL_DRAFT_PENDING_SERVER_READINESS',execution_authorized=False,
        install_root=str(install),output='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1',
        control_paths=[str(install/n) for n in ('SBC_P0c_remaining300_execution_request_mt93wz_v1.json','authorization_v1.json','runtime_v1.json')],
        counts=dict(full_forward=300,native_FC_calls=300,cache_FC_replay=0,loss=0,backward=0,optimizer_step=0),
        canonical_case_ids_315=ids,
        support_gate=dict(active_rows_min=32,active_fraction_min=.1,distinct_parent_groups_min=16,TV_min=.1,
            joint_cases_min=252,sources_ge3_joint_min=50,joint_per_source_min=3,joint_per_type_min=45))
    cases=[];local=[]
    for cid in newids:
        r=originals[cid]
        for key in ('point','labels','record'):assert rec(Path(r[key]['path']))==r[key]
        proof=load(Path(r['record']['path']))
        with np.load(r['point']['path'],allow_pickle=False) as z:x=z['partial'];g=z['implant']
        with np.load(r['labels']['path'],allow_pickle=False) as z:lab=z['labels_G'];face=z['face_key'];index=z['face_index']
        assert x.shape==g.shape==(8192,3) and x.dtype==g.dtype==np.float32 and np.isfinite(x).all() and np.isfinite(g).all()
        assert hashlib.sha256(g.tobytes()).hexdigest()==r['target_sha256']==proof['target_ordered_fp32_sha256']
        assert lab.dtype==np.uint8 and lab.shape==(8192,) and set(np.unique(lab))=={0,1}
        assert hashlib.sha256(lab.tobytes()).hexdigest()==proof['labels_sha256']
        assert hashlib.sha256(face.tobytes()).hexdigest()==proof['face_key_sha256']
        assert hashlib.sha256(index.tobytes()).hexdigest()==proof['face_index_sha256']
        assert min(int((lab==0).sum()),int((lab==1).sum()))>=32
        point=dict(r['point'],path=old['parent']['data_root']+'/points/'+Path(r['point']['path']).name)
        labels=dict(r['labels'],path=str(install/'labels'/Path(r['labels']['path']).name))
        cases.append(dict(case_id=cid,source_id=r['source_id'],point=point,labels=labels,target_sha256=r['target_sha256'],
            partial_sha256=hashlib.sha256(x.tobytes()).hexdigest(),labels_array_sha256=proof['labels_sha256'],**proof['normalization']))
        local.append(dict(case_id=cid,labels=rec(Path(r['labels']['path'])),point=rec(Path(r['point']['path'])),row_replay_record=rec(Path(r['record']['path']))))
    q['cases']=cases
    prior_snap=load(auditroot/'artifact_snapshot_after.json');inventory={r['relative_path']:r for r in prior_snap['files']}
    caches=[]
    for c in pc['cases']:
        row=inventory[c['cache_file']];assert row['sha256']==c['cache_sha256']
        caches.append(dict(case_id=c['case_id'],path=old['output']+'/'+c['cache_file'],bytes=row['bytes'],sha256=row['sha256']))
    q['pilot']=dict(request_sha256=pc['request_sha256'],case_ids=pilotids,caches=caches,
        completion=dict(rec(pcpath),path=old['output']+'/completion.json'),
        formal_freeze_audit=rec(auditroot/'formal_post_collection_freeze_receipt_v2.json'),
        numerical_resource_disclosure=rec(auditroot/'numerical_resource_disclosure_v2.json'),
        reuse_only_no_new_forward=True,no_copy_or_overwrite=True)
    q['bindings']=dict(worker=dict(rec(HERE/'sbc_remaining300_entry_v1.py'),path=str(install/'sbc_remaining300_entry_v1.py')),
        capture=dict(rec(HERE/'bcsp_sbc_fc_capture_v3.py'),path=str(install/'bcsp_sbc_fc_capture_v3.py')),
        constructor=old['bindings']['prefix'],native=old['bindings']['native'],stats=old['bindings']['stats'])
    q['total_with_verified_pilot']=dict(full_forward=315,native_FC_calls=315,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0)
    q['qualification']='Preparation only. Pilot fifteen passed; full315 support/TV, calibration and training admission NOT established.'
    q['revision']=dict(base_request_sha256=pc['request_sha256'],changes=['exact remaining300 whitelist','no extra cachedFC replay',
        'reuse verified fifteen without forwarding','record numeric PyTorch peak','apply existing full315 joint/source/type gates'],
        scientific_formula_or_threshold_changed=False,old_failure_artifacts_preserved=True)
    q['boundary'].update(remaining300_only=True,training=False)
    q['evidence'].update(fold=rec(foldp),CPU_remaining300=rec(HERE/'CPU_validation_v1/receipt_v1.json'))
    assert q['resources']==old['resources'] and q['checkpoint']==old['checkpoint'] and q['parent']==old['parent'] and q['identity']==old['identity']
    save('local_request_draft_v1.json',q)
    save('new300_local_source_manifest_v1.json',dict(status='LOCAL300_ORDERED_DATA_AND_LABEL_IDENTITIES_VERIFIED',cases=local,
        rows=300*8192,fold=rec(foldp),pilot_case_ids=pilotids,new_case_ids=newids,
        labels_bytes=sum(c['labels']['bytes'] for c in cases),server_operations=0))
    save('new300_preparation_contract_v1.json',dict(status='LOCAL_PREPARATION_COMPLETE_PENDING_READONLY_SERVER_BINDING',
        counts=q['counts'],total_with_pilot=q['total_with_verified_pilot'],new_cases=300,reuse_cases=15,
        resources_unchanged=True,checkpoint_unchanged=True,labels_rows_verified=2457600,
        canonical_fold_D_only=True,CPU=rec(HERE/'CPU_validation_v1/receipt_v1.json'),server_operations=0))
    print(json.dumps(dict(new_cases=300,reused_cases=15,label_rows=2457600,additional_FC_replays=0,status='AWAITING_READONLY_SERVER_CHECK')))
if __name__=='__main__':main()
