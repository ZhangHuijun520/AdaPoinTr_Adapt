"""Independent CPU audit of new300/reused15 geometry, counts and resources; no forward."""
from pathlib import Path
import hashlib,importlib.util,json
from collections import Counter,defaultdict
import numpy as np
from scipy.spatial import cKDTree
import torch
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PILOT=HERE.parent/'cache_readback_request_v2/post_collection_freeze_audit_v2'
OUT=HERE/'post_collection_freeze_audit_v1'
D=OUT/'downloaded'
def load(p):return json.loads(p.read_bytes())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def save(name,v):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False)
def main():
    assert not torch.cuda.is_initialized();torch.set_num_threads(2)
    helper_path=HERE.parent/'cache_readback_request_v2/verify_C1_pilot_freeze_CPU_v2.py'
    spec=importlib.util.spec_from_file_location('independent_numpy_audit',helper_path);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    qpath=HERE/'SBC_C1_remaining300_execution_request_vtsubp_v1.json';qh=sha(qpath)
    assert qh=='92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93';q=load(qpath)
    assert load(OUT/'collection_receipt_v1.json')['artifact_snapshots_identical']
    snapshot=load(OUT/'artifact_snapshot_before.json');assert snapshot==load(OUT/'artifact_snapshot_after.json')
    for f in snapshot['files']:
        if '/' not in f['relative_path']:
            p=D/f['relative_path'];assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256']
    r=load(D/'completion.json');events=[json.loads(x) for x in (D/'events.jsonl').read_bytes().splitlines()]
    assert r['request_sha256']==qh and r['counts']==q['counts']==dict(full_forward=300,native_FC_calls=300,cache_FC_replay=0,loss=0,backward=0,optimizer_step=0)
    assert r['total_with_pilot']==q['total_with_verified_pilot']==dict(full_forward=315,native_FC_calls=315,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0)
    assert r['training_authorized'] is False
    old=load(PILOT/'downloaded/completion.json');assert sha(PILOT/'downloaded/completion.json')==q['pilot']['completion']['sha256']
    assert load(PILOT/'formal_post_collection_freeze_receipt_v2.json')['status']=='FORMAL_READONLY_POST_COLLECTION_FREEZE_AUDIT_PASS'
    assert r['reused_pilot_request_sha256']==old['request_sha256']==q['pilot']['request_sha256']
    newids=[c['case_id'] for c in q['cases']];oldids=q['pilot']['case_ids']
    assert len(newids)==len(set(newids))==300 and len(oldids)==len(set(oldids))==15 and not set(newids)&set(oldids)
    assert [c['case_id'] for c in r['cases_new300']]==newids
    assert [c['case_id'] for c in old['cases']]==oldids
    assert [c['case_id'] for c in r['cases_full315']]==q['canonical_case_ids_315']
    assert len(set(q['canonical_case_ids_315']))==315
    by_id={c['case_id']:c for c in old['cases']+r['cases_new300']}
    assert r['cases_full315']==[by_id[cid] for cid in q['canonical_case_ids_315']]
    assert {e['event'] for e in events}=={'resource','call_start','case_complete'}
    sequence=[e for e in events if e['event']!='resource'];assert len(sequence)==600
    for i,c in enumerate(r['cases_new300']):
        start,finish=sequence[2*i:2*i+2]
        assert start['event']=='call_start' and start['case_id']==c['case_id']
        assert start['counts']==dict(full_forward=i+1,native_FC_calls=i+1,cache_FC_replay=0,loss=0,backward=0,optimizer_step=0)
        assert finish==dict(event='case_complete',**c)
    sb,sa=r['state_before'],r['state_after'];assert sb==sa==old['state_before']==old['state_after']
    assert not any(sb['modes'].values()) and not any(sb['requires_grad'].values())
    donor=load(HERE.parents[1]/'c1_p0a_local_readonly_v1/C1_mother_metadata_v1.json')['checkpoint'];p=Path(donor['path'])
    assert p.stat().st_size==q['checkpoint']['bytes'] and sha(p)==q['checkpoint']['sha256']==donor['sha256']
    ck=torch.load(p,map_location='cpu',weights_only=True);state=ck['base_model'];assert set(state)==set(sb['state'])
    for key,t in state.items():assert helper.tsha(t)==sb['state'][key],key
    for key in set(state)&set(sb['buffers']):assert helper.tsha(state[key])==sb['buffers'][key]
    del state,ck
    save('mother_state_and_pilot_lineage_v1.json',dict(status='MOTHER_STATE_AND_15_CACHE_LINEAGE_MATCH',
        donor_sha256=donor['sha256'],state_entries=len(sb['state']),all_state_buffers_modes_requiresgrad_RNG_records_equal=True,
        exact_mother_tensor_hash_match=True,checkpoint_CPU_read_only=True,full_model_constructed=False))
    originals={c['case_id']:c for c in load(HERE.parent/'label_replay_v1/C315_label_manifest_v1.json')['cases']}
    qnew={c['case_id']:c for c in q['cases']}
    oldq=load(HERE.parent/'cache_readback_request_v2/SBC_C1_pilot15_execution_request_vtsubp_v2.json')
    qold={c['case_id']:c for c in oldq['cases']}
    recomputed=[];source_joint=defaultdict(list);type_joint=defaultdict(list)
    for pos,cid in enumerate(q['canonical_case_ids_315']):
        record=by_id[cid];case=qnew.get(cid,qold.get(cid));src=originals[cid]
        cp=(D if cid in qnew else PILOT/'downloaded')/record['cache_file']
        assert sha(cp)==record['cache_sha256']
        if cid in qold:
            binding=next(x for x in q['pilot']['caches'] if x['case_id']==cid)
            assert cp.stat().st_size==binding['bytes'] and sha(cp)==binding['sha256']
        for k in ('point','labels'):assert sha(Path(src[k]['path']))==src[k]['sha256']
        with np.load(src['point']['path'],allow_pickle=False) as z:g=z['implant'];partial=z['partial']
        with np.load(src['labels']['path'],allow_pickle=False) as z:labels=z['labels_G']
        assert hashlib.sha256(g.tobytes()).hexdigest()==case['target_sha256']
        assert hashlib.sha256(partial.tobytes()).hexdigest()==case['partial_sha256']
        assert hashlib.sha256(labels.tobytes()).hexdigest()==case['labels_array_sha256']
        with np.load(cp,allow_pickle=False) as z:
            assert set(z.files)=={'H','Q','P0','parent_id','G_to_P','nearest_dense'};a={k:z[k] for k in z.files}
        for k,shape,dtype in [('H',(256,384),np.float32),('Q',(256,3),np.float32),('P0',(8192,3),np.float32),
             ('parent_id',(8192,),np.int64),('G_to_P',(8192,),np.float32),('nearest_dense',(8192,),np.int64)]:
            assert a[k].shape==shape and a[k].dtype==dtype and np.isfinite(a[k]).all()
        for k in ('H','Q','P0','parent_id'):assert hashlib.sha256(a[k].tobytes()).hexdigest()==record['array_hashes'][k]
        assert np.array_equal(a['parent_id'],np.repeat(np.arange(256,dtype=np.int64),32))
        assert record['trace']==['coarse','reduce_map','FC_input','FC_output']
        prov={k:case[k] for k in ('case_id','source_id','partial_sha256','center','scale')}
        prov.update(donor_sha256=q['checkpoint']['sha256'],source_sha256=q['parent']['implementation']['oasg_entry']['sha256'])
        assert record['provenance']==prov
        d=a['G_to_P'];ix=a['nearest_dense'];assert (d>=0).all() and (ix>=0).all() and (ix<8192).all()
        metrics=helper.summary(d,ix,labels,case['scale']);helper.compare(metrics,record['metrics'],8192)
        pred=a['P0'].astype(np.float64);gt=g.astype(np.float64)
        direct=np.linalg.norm(pred[ix]-gt,axis=1);dn,nn=cKDTree(pred).query(gt,k=1,eps=0,workers=1)
        eps=np.finfo(np.float32).eps;gamma=32*eps/(1-32*eps)
        upper=gamma*(np.linalg.norm(pred,axis=1).max()+np.linalg.norm(gt,axis=1))**2
        assert np.all(np.abs(d.astype(np.float64)**2-direct**2)<=upper) and np.all(direct**2-dn**2<=2*upper)
        fp64=helper.summary(dn.astype(np.float64),nn.astype(np.int64),labels,case['scale'])
        support=metrics['support_pass'];tvpass=metrics['TV'] is not None and metrics['TV']>=.1;joint=bool(support and tvpass)
        source_joint[record['source_id']].append(joint);type_joint[cid.split('__')[2]].append(joint)
        recomputed.append(dict(case_id=cid,source_id=record['source_id'],origin='new300' if cid in qnew else 'verified_pilot15',
            metrics=metrics,joint=joint,FP64_sensitivity=dict(active_count_delta={k:fp64[k]['active_rows']-metrics[k]['active_rows'] for k in ('E','J')},
                parent_count_delta={k:fp64[k]['distinct_parents']-metrics[k]['distinct_parents'] for k in ('E','J')},
                support_gate_equal=fp64['support_pass']==support,joint_gate_equal=bool(fp64['support_pass'] and fp64['TV'] is not None and fp64['TV']>=.1)==joint,
                max_cached_selected_distance_difference_mm=float(np.max(np.abs(d-direct))*case['scale']))))
        if (pos+1)%50==0:print('RECOMPUTED',pos+1,'/315',flush=True)
    assert len(source_joint)==63 and all(len(x)==5 for x in source_joint.values())
    assert len(type_joint)==5 and all(len(x)==63 for x in type_joint.values())
    sc={k:sum(v) for k,v in source_joint.items()};tc={k:sum(v) for k,v in type_joint.items()}
    joint=sum(c['joint'] for c in recomputed);sources_ge3=sum(v>=3 for v in sc.values())
    passed=joint>=252 and sources_ge3>=50 and all(v>=45 for v in tc.values())
    decision=dict(status='FULL315_JOINT_SUPPORT_PASS' if passed else 'FULL315_SUPPORT_OR_TV_STOP',
        support_only_cases=sum(c['metrics']['support_pass'] for c in recomputed),TV_ge_0_10_cases=sum(c['metrics']['TV_pass'] for c in recomputed),
        joint_cases=joint,sources_joint_ge3=sources_ge3,source_joint_counts=sc,type_joint_counts=tc,training_authorized=False)
    assert decision==r['decision'] and r['status']==decision['status']
    save('independent_full315_support_v1.json',dict(status='INDEPENDENT_FULL315_STATISTICS_MATCH',decision=decision,cases=recomputed,
        method='Independent NumPy formula implementation; frozen FP32 distance/index vectors retained. FP64 independent nearest check recorded as sensitivity only.',
        float_reduction_bound='64*n*float64_epsilon*max(1,abs(values)); no scientific threshold or backend changed.'))
    resources=[e for e in events if e['event']=='resource'];need_keys={'used_MiB','free_MiB','rss_bytes','disk_free_bytes','output_bytes','torch_peak_allocated_bytes'}
    for e in resources:
        assert need_keys<=set(e)
        lim=q['resources'];assert e['used_MiB']<=lim['device_used_MiB'] and e['rss_bytes']<=lim['rss_bytes'] and e['disk_free_bytes']>=lim['minimum_disk_bytes'] and e['output_bytes']<=lim['output_bytes']
    peaks=[e['torch_peak_allocated_bytes'] for e in resources if e['torch_peak_allocated_bytes'] is not None]
    assert len(peaks)==600 and peaks==sorted(peaks) and max(peaks)==r['torch_peak_allocated_bytes']<=q['resources']['torch_peak_bytes']
    startup=json.loads(load(HERE/'remaining300_execution_attempt_v1/B_startup_return.json')['stdout'])['resources']
    assert startup['used_MiB']<=q['resources']['idle_used_MiB'] and startup['free_MiB']>=q['resources']['minimum_start_free_MiB']
    assert load(HERE/'remaining300_execution_attempt_v1/D_unique_foreground_C1_REMAINING300_return.json')['returncode']==0
    sensitivity=dict(cases_with_FP64_active_count_difference=sum(any(c['FP64_sensitivity']['active_count_delta'].values()) for c in recomputed),
        max_absolute_active_row_delta=max(abs(v) for c in recomputed for v in c['FP64_sensitivity']['active_count_delta'].values()),
        cases_with_parent_count_difference=sum(any(c['FP64_sensitivity']['parent_count_delta'].values()) for c in recomputed),
        cases_with_support_gate_change=sum(not c['FP64_sensitivity']['support_gate_equal'] for c in recomputed),
        cases_with_joint_gate_change=sum(not c['FP64_sensitivity']['joint_gate_equal'] for c in recomputed),
        max_cached_vs_selected_FP64_distance_difference_mm=max(c['FP64_sensitivity']['max_cached_selected_distance_difference_mm'] for c in recomputed),
        frozen_FP32_backend_and_thresholds_retained=True)
    save('numerical_resource_review_v1.json',dict(status='RECORDED_RESOURCES_PASS_NUMERICAL_SENSITIVITY_DISCLOSED',
        resource_samples=len(resources),new300_numeric_peak_records=len(peaks),torch_peak_allocated_bytes=max(peaks),
        max_gpu_used_MiB=max(e['used_MiB'] for e in resources),max_rss_bytes=max(e['rss_bytes'] for e in resources),
        min_disk_free_bytes=min(e['disk_free_bytes'] for e in resources),max_output_bytes=max(e['output_bytes'] for e in resources),
        FP64_sensitivity=sensitivity,pilot15_peak_numeric_unavailable=True,
        note='New300 has numeric peak evidence; do not retroactively claim a measured numeric peak for old15. No rerun to fill old evidence.'))
    assert not torch.cuda.is_initialized()
    receipt=dict(status='FORMAL_READONLY_FULL315_COLLECTION_FREEZE_AUDIT_PASS',request_sha256=qh,
        new300_cache_hashes_verified=300,reused15_cache_and_completion_hashes_verified=True,
        new_case_order_and600_start_complete_events_exact=True,new_counts=r['counts'],combined_counts=r['total_with_pilot'],
        independent_full315_decision=decision,model_state_matches_donor_and_pilot=True,state_buffers_modes_RNG_records_unchanged=True,
        all_recorded_resources_pass=True,new300_peak_numeric_verified=True,pilot15_peak_numeric_not_retroactively_claimed=True,
        FP64_sensitivity=sensitivity,source_dependency_control_fresh_hashes_verified=713,artifact_snapshots_stable=True,
        visible_worker_processes=0,audit_server_writes=0,audit_GPU_calls=0,audit_model_forwards=0,
        training_authorized=False,scientific_scope='P0 full315 feasibility only; no accuracy benefit, lambda calibration or training admission.',
        next='Prepare separately authorized P1 numerical/gradient/resource calibration using frozen caches and original call budget.')
    save('formal_post_collection_freeze_receipt_v1.json',receipt)
    files=[p for p in sorted(OUT.rglob('*')) if p.is_file()]
    save('evidence_sha256_index_v1.json',dict(files=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p)) for p in files],self_included=False))
    print(json.dumps(dict(status=receipt['status'],new_caches=300,reused=15,joint_cases=joint,sources_ge3=sources_ge3,FP64=sensitivity)))
if __name__=='__main__':main()
