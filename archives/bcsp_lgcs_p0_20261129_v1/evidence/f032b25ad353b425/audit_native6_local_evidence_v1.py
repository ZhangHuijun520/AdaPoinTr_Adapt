"""Read existing local audit artifacts only. No model, forward, PCA or graph replay."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
import torch

D=Path(__file__).resolve().parent
E=D/'post_diagnostic_freeze_audit_v1'
ROOT=D.parents[2]
load=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def tsha(x):
    return hashlib.sha256(x.detach().cpu().contiguous().numpy().tobytes()).hexdigest()
def record(p):return dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p))
def put(name,v):
    with (E/name).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False)
def equal(a,b):
    if isinstance(a,torch.Tensor):return isinstance(b,torch.Tensor) and a.shape==b.shape and a.dtype==b.dtype and torch.equal(a,b)
    if isinstance(a,dict):return set(a)==set(b) and all(equal(a[k],b[k]) for k in a)
    if isinstance(a,(list,tuple)):return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return a==b

def main():
    torch.set_num_threads(2)
    try:
        download=load(E/'download_verification_receipt_v1.json')
        assert download['status']=='ALL_EXISTING_AUDIT_FILES_LOCAL_HASH_VERIFIED' and len(download['files'])==18
        for r in download['files']:
            p=Path(r['path']);assert p.stat().st_size==r['bytes'] and sha(p)==r['sha256']
        out=E/'evidence/output';launch=E/'evidence/launch';controls=E/'evidence/controls'
        qp=D/'final_freeze_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json'
        H=sha(qp);q=load(qp);assert H=='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0'
        c=load(out/'completion.json');l=load(launch/'launch_result.json')
        assert l==dict(returncode=0,timed_out=False,attempts=1)
        assert c['status']=='PILOT_IDENTITY_REFERENCE_RESOURCE_PASS_REQUIRES_FREEZE_AUDIT' and c['request_sha256']==H
        assert c['started']==c['completed']==6 and all(c[k]==0 for k in ('loss','backward','optimizer_step'))
        assert c['state_before']==c['state_after'] and len(c['state_before'])==416
        assert c['RNG_before']==c['RNG_after'] and len(c['RNG_before']['torch_cuda'])==1
        auth=load(controls/'authorization.json');runtime=load(controls/'runtime.json')
        assert auth['request_sha256']==H and auth['explicit_user_authorization'] is True and H in auth['user_authorization_text']
        assert runtime==dict(schema='lgcs-p0-runtime-v1',request_sha256=H,authorization_sha256=sha(controls/'authorization.json'))
        manifest=load(out/'manifest.json');assert len(manifest)==11
        for r in manifest:
            p=out/r['file'];assert p.stat().st_size==r['bytes'] and sha(p)==r['sha256']
        assert {p.name for p in out.iterdir()}=={r['file'] for r in manifest}|{'manifest.json','completion.json'}
        events=[json.loads(x) for x in (out/'events.jsonl').read_bytes().splitlines()]
        starts=[v for v in events if v['event']=='forward_start'];ends=[v for v in events if v['event']=='forward_complete']
        expected=[(r['case_id'],mode) for r in q['cases'] for mode in ('baseline','observed1','observed2')]
        assert [(r['case_id'],r['mode']) for r in starts]==[(r['case_id'],r['mode']) for r in ends]==expected
        assert [r['started'] for r in starts]==[r['completed'] for r in ends]==list(range(1,7))
        assert [r['event'] for r in events if r['event'].startswith('forward_')]==['forward_start','forward_complete']*6
        assert not any(v['event'] in ('failure','resource_failure') for v in events)
        replay_events={v['case_id']:v for v in events if v['event']=='D_row_replay_pass'};assert set(replay_events)==set(r['case_id'] for r in q['cases'])
        resource=[r for r in events if r['event']=='resources'];assert resource
        peaks={k:max(r[k] for r in resource) for k in ('rss_bytes','used_MiB','output_bytes')}
        assert peaks['rss_bytes']<=q['resources']['rss_bytes'] and peaks['used_MiB']<=q['resources']['device_used_MiB'] and peaks['output_bytes']<=q['resources']['output_bytes']
        assert min(r['disk_free_bytes'] for r in resource)>=q['resources']['minimum_disk_bytes']
        finalbytes=sum(p.stat().st_size for p in out.iterdir());assert finalbytes<=q['resources']['output_bytes']
        # Independent tensor-map comparison with the preserved frozen donor, no model construction.
        donor=load(D.parent/'p0a_local_readonly_v1/P0a_local_readonly_receipt_v1.json')['donor']
        dp=Path(donor['path']);assert dp.stat().st_size==donor['bytes'] and sha(dp)==donor['sha256']==q['checkpoint']['sha256']
        checkpoint=torch.load(dp,map_location='cpu',weights_only=True)
        modelstate=checkpoint['base_model'];assert {k:tsha(v) for k,v in modelstate.items()}==c['state_before']
        del checkpoint,modelstate
        selected=load(D.parent/'p0a_local_readonly_v1/selected_case_asset_inventory_v1.json')['cases'];selected={r['case_id']:r for r in selected}
        case_checks=[]
        for row in q['cases']:
            cid=row['case_id'];completion=next(v for v in c['cases'] if v['case_id']==cid)
            assert completion['ordered_D_replay'] and completion['observed_identity'] and completion['full_centers']==8192 and completion['reference_seconds']<=600
            point=selected[cid]['point'];pp=Path(point['path']);assert sha(pp)==row['point']['sha256']
            with np.load(pp,allow_pickle=False) as z:partial=z['partial']
            replay=out/(cid+'_D_rows.npz')
            with np.load(replay,allow_pickle=False) as z:
                assert set(z.files)=={'row','face_index','face_key','uv'}
                rows=z['row'];faces=z['face_index'];keys=z['face_key'];uv=z['uv']
            assert np.array_equal(rows,np.arange(8192)) and keys.shape==(8192,5) and uv.shape==(8192,2) and faces.shape==(8192,)
            assert np.all((keys[:,3]>=0)&(keys[:,3]<=2)) and set(np.unique(keys[:,4]))<={-1,1}
            assert np.all(np.isfinite(uv)) and np.all((uv>=-.5)&(uv<.5))
            provenance=replay_events[cid];A=np.asarray(provenance['affine_rows']);o=np.asarray(provenance['origin'])
            p=keys[:,:3].astype(np.float64);p[np.arange(8192),keys[:,3]]+=.5*keys[:,4]
            world=p@A+o
            for axis in range(3):
                mask=keys[:,3]==axis
                world[mask]+=uv[mask,0,None]*A[(axis+1)%3]+uv[mask,1,None]*A[(axis+2)%3]
            reconstructed=((world-np.asarray(row['center']))/row['scale']).astype(np.float32)
            assert reconstructed.tobytes()==partial.tobytes()
            assert hashlib.sha256(partial.tobytes()).hexdigest()==provenance['partial_sha256']
            traces=[torch.load(out/(cid+'_'+mode+'_trace.pt'),map_location='cpu',weights_only=True) for mode in ('observed1','observed2')]
            a,b=traces;assert equal(a,b)
            native=a['native'];calls=a['calls'];fps=a['fps'];pool=a['pool'];norm=a['norm']
            assert set(native)=={'first_coarse','Memory_F','Memory_S','decoder_Q','input_xyz','Q','P'}
            assert native['input_xyz'].shape==(1,8192,3) and np.array_equal(native['input_xyz'][0].numpy(),partial)
            assert native['Q'].shape==native['first_coarse'].shape==native['decoder_Q'].shape==(1,256,3) and native['P'].shape==(1,8192,3)
            assert native['Memory_S'].shape==(1,256,3) and native['Memory_F'].shape==(1,256,384)
            assert all(bool(torch.isfinite(x).all()) for x in native.values())
            assert len(calls)==4 and len(fps)==2
            first=torch.arange(8192);firstfps=fps[0]['indices'][0].long();secondfps=fps[1]['indices'][0].long()
            assert torch.equal(fps[0]['original_rows'],firstfps)
            assert torch.equal(fps[1]['original_rows'],firstfps[secondfps])
            expected_rows=[first,firstfps,firstfps,firstfps[secondfps]]
            expected_donors=[first,first,firstfps,firstfps]
            for k,call in enumerate(calls):
                centers=expected_rows[k];source=expected_donors[k]
                assert call['call']==k+1 and torch.equal(call['center_input_rows'],centers)
                assert torch.equal(call['donor_input_rows'],source[call['indices'][0]])
                assert tsha(native['input_xyz'][:,centers,:].transpose(1,2).contiguous())==call['center_xyz_sha256']
                assert tsha(native['input_xyz'][:,source,:].transpose(1,2).contiguous())==call['donor_xyz_sha256']
            assert torch.equal(native['Memory_S'],native['input_xyz'][:,expected_rows[-1],:])
            assert torch.equal(calls[0]['center_xyz'],calls[0]['donor_xyz'])
            assert pool['z_shape']==[1,32,8192,16] and pool['top1'].shape==(1,32,8192)
            assert tsha(pool['top1'])==pool['pooled_sha256']
            ties=pool['winner_tie_mask'].long();bits=1<<torch.arange(16)
            bitcount=((ties[:,:,:,None]&bits)>0).sum(-1)
            assert torch.equal(bitcount,pool['tie_count']) and bool(((bitcount>=1)&(bitcount<=16)).all())
            firstarg=pool['native_first_argmax'];assert bool(((ties&(1<<firstarg))>0).all())
            assert torch.equal(pool['margin'],pool['top1']-pool['top2']) and bool((pool['margin']>=0).all())
            subset=pool['sample_center_rows'];assert len(subset)==128 and pool['sample_z'].shape==(1,32,128,16)
            expected_subset=sorted(range(8192),key=lambda r:(hashlib.sha256((cid+'|'+str(r)).encode()).hexdigest(),r))[:128]
            assert subset.tolist()==expected_subset
            z=pool['sample_z'];top1=z.max(-1).values;top2=z.topk(2,dim=-1).values[:,:,:,-1]
            assert torch.equal(top1,pool['top1'][:,:,subset]) and torch.equal(top2,pool['top2'][:,:,subset])
            mask=((z==top1[:,:,:,None]).long()*bits).sum(-1)
            assert torch.equal(mask,ties[:,:,subset])
            assert norm['groupnorm']['input_sha256']==norm['conv']['output_sha256']
            with np.load(out/(cid+'_point_weights.npz'),allow_pickle=False) as z:
                assert set(z.files)=={'C','L','C0','U','rho','valid','reason'}
                C,L,U=z['C'],z['L'],z['U'];valid=z['valid'];rho=z['rho'];reason=z['reason']
                assert C.shape==L.shape==U.shape==(8192,16) and valid.shape==rho.shape==reason.shape==(8192,)
                assert np.isfinite(C).all() and np.isfinite(L).all() and np.all(C>=0) and np.all(L>=0)
                assert np.allclose(C[valid].sum(1),1,atol=1e-12) and np.allclose(L[valid].sum(1),1,atol=1e-12)
                assert np.array_equal(C[~valid],L[~valid])
                assert np.all((rho>=0)&(rho<=1))
                matched_count=int(valid.sum())
            with np.load(out/(cid+'_reference.npz'),allow_pickle=False) as z:
                assert set(z.files)=={'label_codes','reason_names','J_D','graph_faces','reference_seconds','full_centers'}
                codes,names=z['label_codes'],z['reason_names']
                assert codes.shape==(8192,16) and np.all((codes>=0)&(codes<len(names)))
                assert z['full_centers']==8192 and z['reference_seconds']==completion['reference_seconds']
                assert z['J_D'].shape==(int(z['graph_faces']),) and z['J_D'].dtype==np.bool_
                assert np.all((faces>=0)&(faces<int(z['graph_faces'])))
            case_checks.append(dict(case_id=cid,trace_pair_all_saved_fields_byte_equal=True,exact_D_rows_reconstructed_from_saved_keys_UV=True,source_row_FPS_composition_verified=True,Memory_S_input_row_identity_verified=True,max_ties_all_centers_and_sample128_verified=True,reference_centers=8192,reference_seconds=completion['reference_seconds'],point_weight_defined_centers=matched_count,trace_files=[record(out/(cid+'_'+mode+'_trace.pt')) for mode in ('observed1','observed2')]))
            del traces,a,b
        receipt=dict(status='FORMAL_READONLY_POST_DIAGNOSTIC_FREEZE_AUDIT_PASS_WITH_DOCUMENTED_EVIDENCE_LIMITS',request_sha256=H,all18_downloaded_files_hash_verified=True,manifest11_members_plus_manifest_and_completion_exact=True,remote_frozen_assets_rehashed=68,complete_forward_started=6,complete_forward_completed=6,loss=0,backward=0,optimizer_step=0,checkpoint_tensor_map_entries_independently_compared=416,state_before_after_matches_frozen_donor=True,RNG_before_after_equal=True,launch_exit=dict(returncode=0,attempts=1,timed_out=False),cases=case_checks,resource_samples=len(resource),sampled_peak=peaks,minimum_sampled_disk_bytes=min(r['disk_free_bytes'] for r in resource),final_output_bytes=finalbytes,processes_exited=True,server_writes=0,new_forward=0,new_geometry_computation=False,scientific_gates_decided=False,P0A_READY=False,evidence_limits=['Unobserved baseline Q/P tensors were not separately serialized; baseline-vs-observed byte equality is attested by hashed worker assertions plus successful event/completion records. Observed1/2 equality independently verified from saved tensors.','Full prepool z is retained only for fixed128 centers; all-center exact ties/top1/top2/margins retained, not independent reconstruction of every discarded z value.','GPU peak allocated was checked during runtime but its scalar is not serialized; resource maxima here are monitor samples, not continuous true peaks.','Per-case reference elapsed is saved; independent wall timestamps for graph start/end are not present.','No G0-G7/G4S science decision, no direction-null full analysis or candidate GPU kernel timing in this pilot.'])
        put('formal_post_diagnostic_freeze_receipt_v1.json',receipt)
        put('audit_evidence_hash_index_v1.json',dict(files=[record(p) for p in sorted(E.rglob('*')) if p.is_file()],includes_self=False))
        print(json.dumps(dict(status=receipt['status'],cases=2,forwards=6,tensor_map_entries=416,resource_samples=len(resource),sampled_peak=peaks,final_output_bytes=finalbytes)))
    except BaseException as e:
        put('local_audit_failure_receipt_v1.json',dict(status='AUDIT_FAILED_HOLD',error_type=type(e).__name__,error=str(e),server_writes=0,new_forward=0,automatic_retry=False))
        raise

if __name__=='__main__':main()
