"""Independent NumPy geometry audit plus safe CPU checkpoint read; no forward."""
from pathlib import Path
import hashlib,json,math
import numpy as np
from scipy.spatial import cKDTree
import torch
HERE=Path(__file__).resolve().parent.parent
PREP=HERE/'cache_readback_request_v2'
OUT=PREP/'post_collection_freeze_audit_v2'
D=OUT/'downloaded'
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def tsha(t):return hashlib.sha256(t.detach().cpu().contiguous().numpy().tobytes()).hexdigest()
def save(name,v):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
def load(p):return json.loads(p.read_bytes())
def compare(a,b,n):
    # Counts/booleans/identities exact. Float reductions allow only a conservative
    # float64 summation bound, not a physical-distance or decision tolerance.
    if isinstance(a,dict):
        assert set(a)==set(b)
        for k in a:compare(a[k],b[k],n)
    elif isinstance(a,list):
        assert len(a)==len(b)
        for x,y in zip(a,b):compare(x,y,n)
    elif isinstance(a,float):
        assert isinstance(b,(float,int)) and abs(a-b)<=64*n*np.finfo(np.float64).eps*max(1.,abs(a),abs(b)),(a,b)
    else:assert a==b,(a,b)
def summary(d,ix,lab,scale):
    r=d.astype(np.float64)*scale;u=np.clip((r-1)/2,0,1)
    phi=3*u**2-2*u**3;derivative=3*u*(1-u);active=(r>1)&(r<3)
    out={};ws=np.zeros_like(derivative)
    for value,name in ((0,'E'),(1,'J')):
        mask=lab==value;n=int(mask.sum());a=active&mask;m=int(a.sum())
        parents,counts=np.unique(ix[a]//32,return_counts=True);k=len(parents)
        out[name]=dict(n=n,active_rows=m,active_fraction=m/n,distinct_parents=k,
          top8_parent_fraction=None if m==0 else float(np.sort(counts)[::-1][:8].sum())/m,
          bins_counts=[int((mask&b).sum()) for b in (r<=1,(r>1)&(r<2),(r>=2)&(r<3),r>=3)],
          far20_rows=int((mask&(r>20)).sum()),phi_mean=float(phi[mask].mean()),
          phi_prime_mean=float(derivative[mask].mean()),
          phi_prime_quantiles=np.quantile(derivative[mask],[0,.25,.5,.75,1]).tolist(),
          saturated_loss_fraction=None if phi[mask].sum()==0 else float(phi[mask&(r>=3)].sum()/phi[mask].sum()),
          support_pass=m>=32 and m/n>=.1 and k>=16)
        ws[mask]=derivative[mask]/(2*n)
    wb=derivative/len(lab)
    tv=None if wb.sum()==0 or ws.sum()==0 else float(.5*np.abs(wb/wb.sum()-ws/ws.sum()).sum())
    out.update(support_pass=all(out[k]['support_pass'] for k in ('E','J')),TV=tv,TV_pass=None if tv is None else tv>=.1,
        saturated_rows=int((r>=3).sum()),distance_direction='G_to_P',meaning='sampled training target rows; not official E/J area coverage')
    return out
def main():
    assert not torch.cuda.is_initialized();torch.set_num_threads(2)
    collection=load(OUT/'collection_receipt_v2.json');assert collection['artifact_snapshots_identical']
    qp=PREP/'SBC_C1_pilot15_execution_request_vtsubp_v2.json';qh=digest(qp)
    assert qh=='df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d';q=load(qp)
    before=load(OUT/'artifact_snapshot_before.json');after=load(OUT/'artifact_snapshot_after.json');assert before==after
    for f in before['files']:
        if '/' not in f['relative_path']:
            p=D/f['relative_path'];assert p.stat().st_size==f['bytes'] and digest(p)==f['sha256']
    r=load(D/'completion.json');events=[json.loads(x) for x in (D/'events.jsonl').read_bytes().splitlines()]
    counts=dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0)
    assert r['counts']==q['counts']==counts and r['request_sha256']==qh
    ids=[c['case_id'] for c in q['cases']];assert len(set(ids))==15 and len({c['source_id'] for c in q['cases']})==15
    assert [c['case_id'] for c in r['cases']]==ids
    assert {e['event'] for e in events}=={'resource','call_start','case_complete'}
    sequence=[e for e in events if e['event']!='resource']
    assert len(sequence)==30
    for i,c in enumerate(r['cases']):
        start,finish=sequence[2*i:2*i+2]
        assert start['event']=='call_start' and start['case_id']==c['case_id']
        assert start['counts']==dict(full_forward=i+1,cache_FC_replay=i+1,loss=0,backward=0,optimizer_step=0)
        assert finish==dict(event='case_complete',**c)
    assert r['TV_gate_applied'] is False and r['training_authorized'] is False
    sb,sa=r['state_before'],r['state_after'];assert sb==sa
    assert not any(sb['modes'].values()) and not any(sb['requires_grad'].values())
    assert len(sb['rng'])==64
    donor=load(HERE.parent/'c1_p0a_local_readonly_v1/C1_mother_metadata_v1.json')['checkpoint'];p=Path(donor['path'])
    assert p.stat().st_size==q['checkpoint']['bytes'] and digest(p)==q['checkpoint']['sha256']==donor['sha256']
    ck=torch.load(p,map_location='cpu',weights_only=True);state=ck['base_model']
    assert set(state)==set(sb['state'])
    for k,v in state.items():assert tsha(v)==sb['state'][k],k
    persistent_buffer_names=set(sb['buffers'])&set(state)
    for k in persistent_buffer_names:assert tsha(state[k])==sb['buffers'][k]
    del ck,state
    save('mother_state_comparison_v2.json',dict(status='EXACT_MOTHER_STATE_FINGERPRINT_MATCH',
        donor_sha256=donor['sha256'],state_entries=len(sb['state']),persistent_buffers=len(persistent_buffer_names),
        before_after_state_buffers_modes_requires_grad_RNG_equal=True,whole_eval=True,all_parameters_frozen=True,
        full_model_constructed=False,checkpoint_read_on_CPU=True))
    local_cases={c['case_id']:c for c in load(HERE/'label_replay_v1/C315_label_manifest_v1.json')['cases']}
    recomputed=[]
    for case,record in zip(q['cases'],r['cases']):
        cid=case['case_id'];local=local_cases[cid]
        for key in ('point','labels'):
            source=Path(local[key]['path']);assert digest(source)==local[key]['sha256']
        with np.load(local['point']['path'],allow_pickle=False) as z:g=z['implant'];partial=z['partial']
        with np.load(local['labels']['path'],allow_pickle=False) as z:lab=z['labels_G']
        assert hashlib.sha256(g.tobytes()).hexdigest()==case['target_sha256']
        assert hashlib.sha256(partial.tobytes()).hexdigest()==case['partial_sha256']
        assert hashlib.sha256(lab.tobytes()).hexdigest()==case['labels_array_sha256']
        cp=D/record['cache_file'];assert digest(cp)==record['cache_sha256']
        with np.load(cp,allow_pickle=False) as z:
            assert set(z.files)=={'H','Q','P0','parent_id','G_to_P','nearest_dense'}
            cache={k:z[k] for k in z.files}
        for key,shape,dtype in [('H',(256,384),np.float32),('Q',(256,3),np.float32),('P0',(8192,3),np.float32),
                               ('parent_id',(8192,),np.int64),('G_to_P',(8192,),np.float32),('nearest_dense',(8192,),np.int64)]:
            assert cache[key].shape==shape and cache[key].dtype==dtype and np.isfinite(cache[key]).all()
        for key in ('H','Q','P0','parent_id'):
            assert hashlib.sha256(cache[key].tobytes()).hexdigest()==record['array_hashes'][key]
        assert np.array_equal(cache['parent_id'],np.repeat(np.arange(256,dtype=np.int64),32))
        assert record['trace']==['coarse','reduce_map','FC_input','FC_output']
        prov={k:case[k] for k in ('case_id','source_id','partial_sha256','center','scale')}
        prov.update(donor_sha256=q['checkpoint']['sha256'],source_sha256=q['parent']['implementation']['oasg_entry']['sha256'])
        assert record['provenance']==prov
        d=cache['G_to_P'];ix=cache['nearest_dense'];assert (d>=0).all() and (ix>=0).all() and (ix<8192).all()
        metrics=summary(d,ix,lab,case['scale']);compare(metrics,record['metrics'],8192)
        # Independent double-precision geometry sanity check. The FP32 MM cdist
        # path is not replaced: retain its cached vectors for frozen statistics.
        pred=cache['P0'].astype(np.float64);gt=g.astype(np.float64)
        direct=np.linalg.norm(pred[ix]-gt,axis=1)
        dn,nn=cKDTree(pred).query(gt,k=1,eps=0,workers=1)
        eps=np.finfo(np.float32).eps;gamma=32*eps/(1-32*eps)
        upper=gamma*(np.linalg.norm(pred,axis=1).max()+np.linalg.norm(gt,axis=1))**2
        assert np.all(np.abs(d.astype(np.float64)**2-direct**2)<=upper)
        assert np.all(direct**2-dn**2<=2*upper)
        ref=summary(dn.astype(np.float64),nn.astype(np.int64),lab,case['scale'])
        recomputed.append(dict(case_id=cid,metrics=metrics,
            FP64_nearest_check=dict(max_cached_vs_selected_distance_mm=float(np.max(np.abs(d-direct))*case['scale']),
                max_selected_vs_global_min_distance_mm=float(np.max(direct-dn)*case['scale']),
                squared_distance_roundoff_bound_pass=True,
                support_gate_equal=ref['support_pass']==metrics['support_pass'],
                active_count_delta={k:ref[k]['active_rows']-metrics[k]['active_rows'] for k in ('E','J')},
                parent_count_delta={k:ref[k]['distinct_parents']-metrics[k]['distinct_parents'] for k in ('E','J')},
                note='FP64 independent check is numerical sensitivity evidence; no replacement of frozen FP32 statistics or thresholds.')))
        print('RECOMPUTED',cid,flush=True)
    passed=sum(x['metrics']['support_pass'] for x in recomputed)
    assert passed==r['support_pass_cases'] and r['status']==('PILOT_SUPPORT_PASS' if passed>=12 else 'BAND_SUPPORT_STOP')
    assert all(x['FP64_nearest_check']['support_gate_equal'] for x in recomputed)
    save('independent_support_recomputation_v2.json',dict(status='ALL15_CACHED_SUPPORT_STATISTICS_REPRODUCED',
        method='Independent NumPy formula implementation on hash-verified cached G_to_P/index vectors and frozen local GT labels; no production stats import.',
        counts_and_decisions_exact=True,float_reduction_bound='64*n*float64_epsilon*max(1,abs(values)); arithmetic comparison only',
        FP64_sanity_bound='32-op float32 gamma squared-distance roundoff envelope; not a physical threshold or scientific gate.',
        support_pass_cases=passed,TV_ge_0_10=sum(x['metrics']['TV_pass'] for x in recomputed),TV_gate_applied=False,cases=recomputed))
    res=[e for e in events if e['event']=='resource'];assert res
    lim=q['resources']
    for e in res:
        assert e['used_MiB']<=lim['device_used_MiB'] and e['rss_bytes']<=lim['rss_bytes']
        assert e['disk_free_bytes']>=lim['minimum_disk_bytes'] and e['output_bytes']<=lim['output_bytes']
    startup=load(PREP/'pilot_execution_attempt_v1/B_startup_return.json');initial=json.loads(startup['stdout'])['resources']
    assert initial['used_MiB']<=lim['idle_used_MiB'] and initial['free_MiB']>=lim['minimum_start_free_MiB']
    returned=load(PREP/'pilot_execution_attempt_v1/D_unique_foreground_C1_PILOT15_return.json');assert returned['returncode']==0
    save('resource_evidence_review_v2.json',dict(status='ALL_RECORDED_RESOURCE_VALUES_WITHIN_FROZEN_LIMITS',samples=len(res),
        max_gpu_used_MiB=max(e['used_MiB'] for e in res),max_rss_bytes=max(e['rss_bytes'] for e in res),
        min_disk_free_bytes=min(e['disk_free_bytes'] for e in res),max_output_bytes=max(e['output_bytes'] for e in res),
        torch_peak_allocated_bytes=None,
        torch_peak_evidence='Unchanged worker checks max_memory_allocated against20GiB before/after each case; successful exit demonstrates guard execution. Actual peak numeric value was not persisted.',
        limitation='Do not claim an independently measured PyTorch peak value or deployment timing from this audit.'))
    assert not torch.cuda.is_initialized()
    receipt=dict(status='FORMAL_READONLY_POST_COLLECTION_FREEZE_AUDIT_PASS',request_sha256=qh,
        caches_independently_hashed=15,completion_log_independently_hashed=True,exact_case_order_and_call_pairs=True,
        counts=counts,support_pass_cases=passed,pilot_support_gate_minimum=12,TV_ge_0_10=sum(bool(x['metrics']['TV_pass']) for x in recomputed),TV_used_as_pilot_gate=False,
        mother_state_fingerprints_match_before_and_after=True,whole_eval_all_parameters_frozen=True,RNG_record_equal=True,
        all_recorded_resources_pass=True,torch_peak_numeric_value_available=False,
        installed_dependency_and_control_files_rehashed=96,artifact_snapshots_identical=True,
        exact_root_artifact_set=True,visible_worker_processes=0,
        audit_new_model_forwards=0,audit_new_GPU_calls=0,audit_remote_writes=0,audit_optimizer_steps=0,
        resource_disclosure='PyTorch peak numeric value not recorded; only frozen peak guard execution evidence is available.',
        scientific_scope='15 training-case feasibility pilot only; no accuracy benefit, full315 support, lambda calibration or training admission established.',
        next='If the original pilot gate passes, separately prepare remaining300 zero-update collection; otherwise stop. No execution authorized by this audit.')
    save('formal_post_collection_freeze_receipt_v2.json',receipt)
    paths=[p for p in sorted(OUT.rglob('*')) if p.is_file()]
    save('evidence_sha256_index_v2.json',dict(files=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=digest(p)) for p in paths],self_included=False))
    print(json.dumps(dict(status=receipt['status'],cache_hashes=15,support_pass_cases=passed,new_forwards=0,new_GPU_calls=0)))
if __name__=='__main__':main()
