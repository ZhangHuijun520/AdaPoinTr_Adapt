"""Read-only audit of frozen Fold D scoring outputs. No prediction or scoring imports."""
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean

import numpy as np

ROOT = Path(__file__).resolve().parent
SCORES = ROOT / 'cpu_scored_once_v1'
CONTROL = ROOT / 'cpu_scoring_execution_control_v1'
REQUEST = ROOT / 'NCP_NRSKT_D_CPU_scoring_execution_request_v1.json'
HASH = 'a92ab1ee87f7af807a3e5424a68e5efa7572120f9462e4484dcd28c8130fa0a4'
ARM_ORDER = ('N','R','S','K','T')
CONTRASTS = ('T_minus_N','T_minus_R','T_minus_S','T_minus_K','K_minus_R','R_minus_N','S_minus_R')
THRESHOLDS = ('0.5','1.0','2.0','3.0')
MEASURES = ('Gain','Loss','Retained','Net')


def need(ok, label):
    if not ok:
        raise ValueError(label)


def record(path):
    a = path.stat()
    raw = path.read_bytes()
    b = path.stat()
    need(path.is_file() and not path.is_symlink() and a.st_size == b.st_size == len(raw)
         and a.st_mtime_ns == b.st_mtime_ns, f'stable regular file: {path}')
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def bound(rec):
    p = Path(rec['path'])
    need(record(p) == rec, f'frozen input: {p.name}')
    return p


def read(p):
    return json.loads(p.read_bytes())


def lines(p):
    raw = p.read_bytes()
    need(raw.endswith(b'\n'), f'complete JSONL: {p.name}')
    return [json.loads(line) for line in raw.splitlines()]


def same(a, b, label):
    if isinstance(a, dict) and isinstance(b, dict):
        need(set(a) == set(b), f'{label} keys')
        for k in a:
            same(a[k], b[k], f'{label}/{k}')
    elif isinstance(a, list) and isinstance(b, list):
        need(len(a) == len(b), f'{label} length')
        for i, (x, y) in enumerate(zip(a, b)):
            same(x, y, f'{label}/{i}')
    elif type(a) is float or type(b) is float:
        need(math.isclose(a,b,rel_tol=1e-11,abs_tol=1e-10), f'{label}: {a} vs {b}')
    else:
        need(type(a) is type(b) and a == b, f'{label}: {a} vs {b}')


def stats(values, draws):
    matrix = np.asarray(values, dtype=np.float64)
    sampled = matrix[draws].mean(axis=1)
    ordered = np.sort(sampled)
    ci = []
    for p in (0.025,0.975):
        index = (len(ordered) - 1) * p
        i = math.floor(index)
        ci.append(float(ordered[i] + (index-i)*(ordered[i+1]-ordered[i])))
    loo = [fmean(values[:i]+values[i+1:]) for i in range(len(values))]
    return fmean(values), ci, [min(loo),max(loo)]


def recompute_pair(left, right, by, cases, groups, draws):
    names = {'A':left,'B':right}
    pairs = []
    changes = {}
    for cid, sid in cases:
        l, r = by[left,cid], by[right,cid]
        delta = {s:{k:l[s][k]-r[s][k] for k in l[s]} for s in ('coarse','dense')}
        pairs.append(dict(case_id=cid,source_id=sid,defect=cid.split('__')[-1],
                          B_severe=r['severe_geometry'],A_severe=l['severe_geometry'],delta=delta))
        changes[cid] = delta
    metrics, defects = {}, {}
    for stage in ('coarse','dense'):
        metrics[stage], defects[stage] = {}, {}
        for key in pairs[0]['delta'][stage]:
            factor = 100 if key == 'far20' or 'Cover' in key else 1
            d = [fmean(changes[cid][stage][key] for cid in ids)*factor for ids in groups.values()]
            mean, ci, loo = stats(d,draws)
            per_arm = {a:fmean(fmean(by[arm,cid][stage][key] for cid in ids) for ids in groups.values())*factor
                       for a,arm in names.items()}
            m = dict(unit='pp' if factor==100 else ('ratio' if key.endswith('_ratio') else 'mm'),
                     arm_mean=per_arm,delta_A_minus_B=mean,by_source=d,CI95=ci,leave_one_source_range=loo)
            if key != 'radius_gyration_ratio':
                recorded_d = [float(np.mean([changes[cid][stage][key] for cid in ids]))*factor for ids in groups.values()]
                m['improved_sources'] = sum(int(x>0 if 'Cover' in key else x<0) for x in recorded_d)
            metrics[stage][key]=m
        for defect in sorted({p['defect'] for p in pairs}):
            subgroup=[p for p in pairs if p['defect']==defect]
            need(len(subgroup)==21 and len({p['source_id'] for p in subgroup})==21, 'defect balance')
            defects[stage][defect]={k:fmean(p['delta'][stage][k] for p in subgroup)
                                     for k in subgroup[0]['delta'][stage]}
    flags={(p['A_severe'],p['B_severe']):[] for p in pairs}
    for p in pairs:
        flags[p['A_severe'],p['B_severe']].append(p['case_id'])
    severe={a:[p['case_id'] for p in pairs if p[f'{a}_severe']] for a in ('A','B')}
    severe.update(new=flags.get((True,False),[]),rescued=flags.get((False,True),[]),common=flags.get((True,True),[]))
    return dict(pairs=pairs,summary=dict(comparison=f'{left}_minus_{right}',source_ids=list(groups),
                ratios_and_defect_deltas_native_units=True,metrics=metrics,defect_deltas=defects,
                severe_case_ids=severe,arm_aliases=names))


def transition_summary(by,groups,draws,left,right=None):
    result={}
    for region in ('E','J'):
        result[region]={}
        for tau in THRESHOLDS:
            result[region][tau]={}
            for key in MEASURES:
                def cell(arm,cid):
                    return by[arm,cid]['native_coverage_transitions_pp'][region][tau][key]
                d=[fmean(cell(left,cid)-(cell(right,cid) if right else 0) for cid in ids)
                   for ids in groups.values()]
                mean,ci,loo=stats(d,draws)
                result[region][tau][key]=dict(source_order=list(groups),source_values=d,mean=mean,CI95=ci,
                    LOO_min=loo[0],LOO_max=loo[1],positive_sources=sum(x>0 for x in d))
    return result


def verify_row(row, native):
    dense=row['dense']
    need(row['severe_geometry'] == (dense['E_P95_mm']>20 or dense['J_Cover_at_2']==0), 'severe endpoint')
    for stage in ('coarse','dense'):
        need(all(math.isfinite(x) and x>=0 for x in row[stage].values()), 'nonnegative finite endpoints')
        for region in ('E','J'):
            cov=[row[stage][f'{region}_Cover_at_{key}'] for key in ('0.5','1','2','3')]
            need(cov==sorted(cov) and 0<=cov[0]<=cov[-1]<=1, 'bounded monotone coverage')
    transfer=row['geometry']['far_parent_child']
    need(transfer['near_parent_far_child']+transfer['far_parent_far_child']==transfer['far_children']
         and transfer['children']==8192, 'far parent/child accounting')
    same(dense['far20'],transfer['far_children']/8192,'far20 fraction')
    need(row['coarse']==native['coarse'], 'exact fixed coarse score')
    for region in ('E','J'):
        for tau, suffix in zip(THRESHOLDS,('0.5','1','2','3')):
            t=row['native_coverage_transitions_pp'][region][tau]
            need(set(t)==set(MEASURES), 'exact transfer measures')
            original = 100*native['dense'][f'{region}_Cover_at_{suffix}']
            current = 100*dense[f'{region}_Cover_at_{suffix}']
            same(t['Gain']-t['Loss'], t['Net'], 'transfer gain minus loss')
            same(t['Retained']+t['Loss'],original,'native covered area')
            same(t['Retained']+t['Gain'],current,'current covered area')
            need(min(t['Gain'],t['Loss'],t['Retained'])>=0
                 and t['Gain']+t['Loss']+t['Retained']<=100+1e-10,'transfer area bound')
            if row['arm']=='N':
                need(t['Gain']==t['Loss']==t['Net']==0,'native self comparison')


def verify_replays(replays, cases, by, q):
    source = lines(bound(q['historical_scores']))
    old = {r['case_id']:r for r in source if r['arm']=='A'}
    need(len(source)==210 and len(old)==105,'historical OASG score rows')
    need([(r['case_id'],r['source_id']) for r in replays]==cases,'historical replay order')
    maximum={}
    for replay,(cid,_) in zip(replays,cases):
        native=by['N',cid]; replay_score=replay['historical_scores']
        need(replay['status']=='IDENTITY_PASS' and set(replay['coordinate_identity'])=={'coarse','prediction','S','delta'},
             'coordinate replay identity')
        need(all(r['byte_equal'] and r['max_abs_normalized']==0 for r in replay['coordinate_identity'].values()),
             'normalized replay recorded byte identity')
        need(replay['current_N_severe']==replay['historical_severe']==native['severe_geometry']
             ==replay_score['severe_geometry']==old[cid]['severe_geometry'],'historical severe identity')
        for log,a,b in [('historical_score_reproduction_errors',replay_score,old[cid]),
                         ('current_N_vs_historical_errors',native,replay_score)]:
            errors={}
            for stage in ('coarse','dense'):
                for key,val in b[stage].items():
                    if key=='radius_gyration_ratio' or (log.startswith('historical') and key.endswith(('_at_0.5','_at_1','_at_3'))):
                        continue
                    factor=100 if 'Cover' in key or key=='far20' else 1
                    err=abs(a[stage][key]-val)*factor
                    need(err <= q['identity_tolerances']['coverage_far20_pp_abs_max' if factor==100 else 'distance_mm_abs_max'],
                         f'historical tolerance {cid} {stage} {key}')
                    errors[f'{stage}/{key}']=err
            same(errors,replay[log],f'{log}/{cid}')
            maximum[log]=max(maximum.get(log,0),max(errors.values()))
    return maximum


def main():
    start_names = {'completion.json','historical_identity_replay.jsonl','identity_summary.json','model_scores.jsonl',
                   'native_coverage_transition_summary.json','paired_summary.json','source_bootstrap_indices.npy'}
    control_names = {'execution_exit.json','resources.jsonl','single_attempt_claim.json','worker.log'}
    need({p.name for p in SCORES.iterdir()}==start_names and {p.name for p in CONTROL.iterdir()}==control_names,'exact output sets')
    files=[SCORES/n for n in sorted(start_names)]+[CONTROL/n for n in sorted(control_names)]
    auth=ROOT/'NCP_D_CPU_scoring_user_authorization_v1.json'
    files += [auth,REQUEST,ROOT/(REQUEST.name+'.sha256')]
    before=[record(p) for p in files]
    need(record(REQUEST)['sha256']==HASH and files[-1].read_text().split()==[HASH,REQUEST.name],'request SHA256 and sidecar')
    q=read(REQUEST)
    need(q['output']==str(SCORES) and q['control']==str(CONTROL)
         and q['fold']=='D' and q['arms']==list(ARM_ORDER) and q['comparisons']==list(CONTRASTS),'request paths/arms/contrasts')
    for rec in q.values():
        if isinstance(rec,dict) and set(rec)=={'path','bytes','sha256'}:
            bound(rec)
    claim=read(CONTROL/'single_attempt_claim.json')
    done=read(SCORES/'completion.json')
    exit_info=read(CONTROL/'execution_exit.json')
    need(claim==dict(request_sha256=HASH,authorization_sha256=record(auth)['sha256'],reference_files_verified=210)
         and read(auth)['request_sha256']==HASH and read(auth)['explicit_user_authorization'] is True
         and HASH in read(auth)['user_authorization_text'],'authorization and single claim')
    need(exit_info['worker_exit']==0 and exit_info['status']=='CPU_SCORING_PROCESS_EXIT_ZERO_AWAITING_FREEZE'
         and exit_info['request_sha256']==done['request_sha256']==HASH
         and done['status']=='SCORED_AWAITING_READ_ONLY_FREEZE' and done['counts']==q['counts']
         and done['formal_gate_executed'] is False,'successful worker')
    resource=lines(CONTROL/'resources.jsonl')
    limits=q['limits']
    peaks={key:max(r[key] for r in resource) for key in ('elapsed_seconds','RSS_bytes','output_bytes')}
    need(peaks['elapsed_seconds']<=exit_info['elapsed_seconds']<=limits['wall_seconds']
         and 0<peaks['RSS_bytes']<=limits['RSS_bytes'] and sum(p.stat().st_size for p in SCORES.iterdir())<=limits['output_bytes']
         and peaks['output_bytes']<=limits['output_bytes'] and (CONTROL/'worker.log').stat().st_size==0,'resource and error evidence')
    need(all(a['elapsed_seconds']<=b['elapsed_seconds'] and a['output_bytes']<=b['output_bytes']
             for a,b in zip(resource,resource[1:])),'monotone resource observations')
    official_index=read(bound(q['case_index']))['cases']
    cases=[(c['case_id'],c['source_id']) for c in official_index]
    groups={s:[c for c,source in cases if source==s] for s in q['source_ids']}
    need([c for c,_ in cases]==q['case_ids'] and list(groups)==sorted(groups)
         and len(groups)==21 and all(len(ids)==5 for ids in groups.values()),'frozen source balance')
    rows=lines(SCORES/'model_scores.jsonl')
    need([(r['case_id'],r['source_id'],r['arm'],r['fold']) for r in rows]==
         [(c,s,a,'D') for c,s in cases for a in ARM_ORDER],'525 exact ordered rows and 105 five-arm pairs')
    by={(r['arm'],r['case_id']):r for r in rows}
    need(len(by)==525,'unique rows')
    for (arm,cid),r in by.items():
        verify_row(r,by['N',cid])
    replays=lines(SCORES/'historical_identity_replay.jsonl')
    replay_errors=verify_replays(replays,cases,by,q)
    identity=read(SCORES/'identity_summary.json')
    need(identity['status']=='ALL105_HISTORICAL_N_AND_FIVE_ARM_COARSE_IDENTITY_PASS'
         and identity['cases']==identity['historical_replays']==105 and identity['all_severe_states_match']
         and identity['all_coarse_and_FC_input_byte_identity'] and identity['coordinate_tolerances']==q['identity_tolerances'],
         'identity summary')
    idx=SCORES/'source_bootstrap_indices.npy'
    need(idx.read_bytes()==bound(q['bootstrap_indices']).read_bytes(),'exact frozen source draws')
    draws=np.load(idx,allow_pickle=False)
    need(draws.shape==(2000,21) and draws.dtype==np.int64 and 0<=draws.min()<=draws.max()<21,'bootstrap shape and range')
    saved_pairs=read(SCORES/'paired_summary.json')
    saved_transition=read(SCORES/'native_coverage_transition_summary.json')
    pairs={}
    paired_cover={}
    for contrast in CONTRASTS:
        left,right=contrast.split('_minus_')
        pairs[contrast]=recompute_pair(left,right,by,cases,groups,draws)
        paired_cover[contrast]=transition_summary(by,groups,draws,left,right)
    same(saved_pairs,pairs,'pair and source summaries')
    arm_cover={a:transition_summary(by,groups,draws,a) for a in ARM_ORDER}
    same(saved_transition,dict(units='area percentage points',reference_arm='N',stage='dense',
                              arm_statistics=arm_cover,paired_statistics=paired_cover),'coverage summary')
    need(before==[record(p) for p in files],'all audited artifact bytes unchanged while reading')
    figures={}
    for key,result in pairs.items():
        s=result['summary']
        figures[key]=dict(dense={k:dict(mean=v['delta_A_minus_B'],ci=v['CI95'],loo=v['leave_one_source_range'])
                                for k,v in s['metrics']['dense'].items()},severe=s['severe_case_ids'],
                          coverage={r:{tau:{k:dict(mean=v['mean'],ci=v['CI95']) for k,v in paired_cover[key][r][tau].items()}
                                       for tau in ('2.0','3.0')} for r in ('E','J')})
    receipt=dict(status='PASS_FORMAL_READ_ONLY_NCP_D_CPU_POST_SCORE_FREEZE',
                 request_sha256=HASH,auditor=record(Path(__file__).resolve()),files=before,
                 counts=q['counts'],resource_samples=len(resource),sampled_peaks=peaks,
                 identity_replay_max_errors=replay_errors,
                 arm_coverage_means={a:{r:{tau:{k:v['mean'] for k,v in result[r][tau].items()}
                                          for tau in ('2.0','3.0')} for r in ('E','J')}
                                     for a,result in arm_cover.items()},
                 independently_recomputed=figures,model_forward_calls=0,score_prediction_calls=0,
                 formal_scientific_gate_executed=False)
    audit=ROOT/'post_score_freeze_audit_v1'
    audit.mkdir()
    with (audit/'formal_post_score_freeze_receipt_v1.json').open('x',encoding='utf-8',newline='\n') as f:
        json.dump(receipt,f,allow_nan=False,indent=2);f.write('\n')
    print(receipt['status'])


if __name__=='__main__':
    main()
