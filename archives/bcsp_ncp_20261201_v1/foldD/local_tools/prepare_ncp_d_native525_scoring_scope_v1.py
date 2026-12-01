"""Bind downloaded Native525 evidence and prepare the local scoring scope."""
import hashlib
import io
import json
from pathlib import Path
import tarfile

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
NCP=ROOT/'outputs/bcsp_ncp_p0_20261130_v2'
BASE=NCP/'training_preparation_v1/d_native525_preparation_v1'
OUT=BASE/'cpu_scoring_preparation_v1'
SBC=ROOT/'outputs/bcsp_sbc_20261128_v2/cpu_scoring_nrhbs525_preparation_v1'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def rec(path):
    p=Path(path)
    assert p.is_file() and not any(x.is_symlink() for x in (p,*p.parents))
    raw=p.read_bytes()
    return dict(path=str(p.resolve()),bytes=len(raw),sha256=sha(raw))


def checked(binding):
    assert rec(binding['path'])==binding
    return binding


def load(path):
    return json.loads(Path(path).read_bytes())


def archive(path):
    records={}
    with tarfile.open(path,'r:gz') as t:
        for m in t:
            assert m.isreg() and m.name not in records and 0<m.size<=2**21
            records[m.name]=t.extractfile(m).read()
    return records


def arrays(raw):
    with np.load(io.BytesIO(raw),allow_pickle=False) as data:
        assert set(data.files)=={'coarse','prediction','S','delta','parent_index','token_index'}
        result={k:data[k] for k in data.files}
    for k,shape in [('coarse',(256,3)),('S',(256,3)),('delta',(256,3)),('prediction',(8192,3))]:
        assert result[k].shape==shape and result[k].dtype==np.float32 and np.isfinite(result[k]).all()
    assert np.array_equal(result['S']+result['delta'],result['coarse'])
    assert np.array_equal(result['parent_index'],np.repeat(np.arange(256),32))
    assert np.array_equal(result['token_index'],np.arange(256))
    return result


def main():
    scope_file=BASE/'NCP_NRSKT_D_native525_scope_v1.json'
    scope=load(scope_file)
    frozen=BASE/'post_prediction_freeze_audit_v1/formal_post_prediction_freeze_receipt_v1.json'
    audit=load(frozen)
    local_file=BASE/'local_download_verification_v1/local_download_verification_receipt_v1.json'
    local=load(local_file)
    assert local['status']=='NCP_D_NATIVE525_LOCAL_DOWNLOAD_AND_ALL_MEMBERS_VERIFIED'
    assert local['formal_remote_audit_sha256']==rec(frozen)['sha256']
    assert local['request_sha256']==audit['request_sha256'] and local['archive_members']==530
    assert audit['results']['case_pairing']['common_FC_input_cases']==105
    backup=Path(local['backup_directory'])
    attachments={}
    for row in local['files']:
        r=rec(backup/row['name'])
        assert (r['bytes'],r['sha256'])==(row['bytes'],row['sha256'])
        attachments[row['name']]=r
    packed=attachments['NCP_NRSKT_D_native525.tar.gz']
    old_request=SBC/'SBC_NRHBS_D_CPU_scoring_execution_request_v1.json'
    old=load(old_request)
    index=checked(old['case_index'])
    cases=load(index['path'])['cases']
    assert [r['case_id'] for r in cases]==scope['case_ids'] and len(cases)==105
    refs=[]
    for case,partial in zip(cases,scope['inputs']):
        assert all(case[k]==partial[k] for k in ('case_id','source_id','normalization'))
        assert case['normalization_source']=='defective_bbox'
        assert all(case['point_file'][k]==partial['input'][k] for k in ('bytes','sha256'))
        refs.extend(checked(case[k]) for k in ('reference','point_file'))
    assert len({r['path'] for r in refs})==210
    history={k:checked(old[k]) for k in ('historical_archive','historical_prediction_audit',
                                       'historical_score_audit','historical_scoring_request','historical_scores')}
    assert history['historical_prediction_audit']==scope['historical_N_reference']
    historical_request=load(history['historical_scoring_request']['path'])
    assert historical_request['case_index']==index and historical_request['archive']==history['historical_archive']
    hold=archive(history['historical_archive']['path'])
    here=archive(packed['path'])
    assert len(hold)==214 and len(here)==530
    old_rows=[r for r in map(json.loads,hold['inference_manifest.jsonl'].splitlines()) if r['variant']=='A']
    old_by_id={r['case_id']:r for r in old_rows}
    assert set(old_by_id)==set(scope['case_ids']) and len(old_rows)==105
    tolerance=old['identity_tolerances']['normalized_coordinate_max_abs']
    errors={}
    for case in cases:
        cid=case['case_id']
        old_row=old_by_id[cid]; pred=old_row['prediction']
        assert old_row['fold']=='D' and old_row['checkpoint_sha256']==scope['checkpoints']['N']['sha256']
        assert old_row['input_sha256']==case['point_file']['sha256'] and old_row['normalization']==case['normalization']
        raw=hold[pred['name']]
        assert (len(raw),sha(raw))==(pred['bytes'],pred['sha256'])
        old_a=arrays(raw)
        curr={a:arrays(here[f'predictions/{a}_D__{cid}.npz']) for a in 'NRSKT'}
        for a in 'RSKT':
            for k in ('coarse','S','delta','parent_index','token_index'):
                assert curr[a][k].tobytes()==curr['N'][k].tobytes(),(cid,a,k)
        assert all(np.array_equal(curr['N'][k],old_a[k]) for k in ('parent_index','token_index'))
        errors[cid]={k:float(np.max(np.abs(curr['N'][k].astype(np.float64)-old_a[k])))
                     for k in ('coarse','prediction','S','delta')}
    observed={k:max(row[k] for row in errors.values()) for k in next(iter(errors.values()))}
    history_pass=max(observed.values())<=tolerance
    bootstrap=rec(SBC/'cpu_scored_once_v1/source_bootstrap_indices.npy')
    p0=load(NCP/'full_scope_preparation_v1/NCP_P0_Cfirst_full_CPU_execution_request_v1.json')
    assert bootstrap['sha256'] in json.dumps(p0['folds']['D'])
    bs=np.load(bootstrap['path'],allow_pickle=False)
    assert bs.shape==(2000,21) and np.issubdtype(bs.dtype,np.integer) and 0<=bs.min()<=bs.max()<21
    sources=sorted({r['source_id'] for r in cases})
    source_rows=[r['source_id'] for r in cases]
    assert len(sources)==21 and all(source_rows.count(s)==5 for s in sources)

    OUT.mkdir(exist_ok=False)
    identity=OUT/'coordinate_identity_receipt_v1.json'
    report=dict(five_arm_common_coarse_and_parent_byte_identity_cases=105,
                five_arm_common_FC_input_cases=105,historical_N_coordinate_tolerance=tolerance,
                historical_N_coordinate_pass=history_pass,historical_N_max_abs=observed,
                historical_N_per_case=errors,geometry_scores_computed=0)
    with identity.open('x',encoding='utf-8') as f:
        json.dump(report,f,indent=2,allow_nan=False)
    comparisons=dict(primary=['T_minus_N','T_minus_R','T_minus_S','T_minus_K','K_minus_R'],
                     descriptive=['R_minus_N','S_minus_R'])
    plan=ROOT/'outputs/BCSP-NCP-P0_原生覆盖恢复与流失诊断_正式实验计划_2026-11-30_v2.md'
    ready=dict(status='LOCAL_SCORING_SCOPE_PREPARED' if history_pass else 'HOLD_HISTORICAL_COORDINATE_IDENTITY',
        executable_request=False,execution_authorized=False,fold='D',arms=list('NRSKT'),
        case_ids=scope['case_ids'],sources=sources,counts=dict(model_rows=525,coarse_dense_stage_rows=1050,
        case_pairs=105,sources=21,historical_identity_replay_rows=105,comparisons=7,bootstrap_replicates=2000),
        files=attachments,prediction_scope=rec(scope_file),prediction_freeze=rec(frozen),
        local_download=rec(local_file),coordinate_identity=rec(identity),case_index=index,
        reference_and_original_point_files=refs,scorer=checked(old['scorer']),metrics=checked(old['metrics']),
        historical_N=history,numeric_versions=old['numeric_versions'],identity_tolerances=old['identity_tolerances'],
        protocol=rec(plan),protocol_time_boundary=rec(NCP/'p1_target_time_lock_v1/NCP_保持目标与整组时间边界锁定_v1.md'),
        endpoint_policy=old['endpoint_policy'],comparisons=comparisons,
        coverage_transitions=dict(native_arm='N',candidate_arms=list('RSKT'),regions=['E','J'],
                                 thresholds_mm=[0.5,1,2,3],trained_keep_thresholds_mm=[2,3],
                                 quantities=['Gain','Loss','Retained','Net'],units='area percentage points',
                                 shared_frozen_A1_rows=True,reuse_forward_distance_vectors=True),
        bootstrap=dict(indices=bootstrap,sources=sources,replicates=2000,defects_per_source=5,
                       common_draws=True,leave_one_source_out=True),
        diagnostic_core=rec(NCP/'cpu_implementation_v1/ncp_core_v1.py'),
        time_cap_seconds=7200,geometry_scores_computed=0,
        next_stage='Adapt the five-arm scorer with CPU contract validation and freeze an executable request. Historical score replay and scientific decision remain separate.')
    target=OUT/'NCP_D_Native525_CPU_scoring_scope_v1.json'
    with target.open('x',encoding='utf-8') as f:
        json.dump(ready,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(json.dumps(dict(status=ready['status'],scope=rec(target),geometry_files=len(refs),
                          common_coarse_cases=105,historical_N_max_abs=observed,scoring_started=False)))


if __name__=='__main__':
    main()
