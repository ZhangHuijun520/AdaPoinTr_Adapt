"""Independent arithmetic and archive reconstruction. No scorer imports or NN calls."""
from pathlib import Path
import datetime,hashlib,io,json,math,sys,tarfile,traceback
import numpy as np
import psutil

D=Path(__file__).resolve().parent;OUT=D/'cpu_scored_once_v1';E=D/'post_score_freeze_audit_v1'
H='f182fd382208951970ef784dc2cb49c9c80178c87bf2befb8b8f3541dc21b287'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
def rec(p):
 p=Path(p);a=p.stat();b=p.read_bytes();z=p.stat();assert (a.st_size,a.st_mtime_ns)==(z.st_size,z.st_mtime_ns)
 assert p.is_file() and not p.is_symlink() and p.resolve()==p
 return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def exact(r):assert rec(r['path'])==r;return Path(r['path'])
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
def equal(a,b):
 if isinstance(a,dict):assert isinstance(b,dict) and set(a)==set(b);[equal(a[k],b[k]) for k in a]
 elif isinstance(a,list):assert isinstance(b,list) and len(a)==len(b);[equal(x,y) for x,y in zip(a,b)]
 elif isinstance(a,(float,int)) and not isinstance(a,bool):assert isinstance(b,(float,int)) and not isinstance(b,bool) and math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12),(a,b)
 else:assert a==b,(a,b)
def finite(x):
 if isinstance(x,dict):[finite(v) for v in x.values()]
 elif isinstance(x,list):[finite(v) for v in x]
 elif isinstance(x,(int,float)) and not isinstance(x,bool):assert math.isfinite(x)
def inventory():
 assert OUT.resolve()==OUT and not OUT.is_symlink()
 assert all(p.is_file() and not p.is_symlink() for p in OUT.iterdir())
 return {p.name:rec(p) for p in sorted(OUT.iterdir())}
def archive(path,count):
 blobs={}
 with tarfile.open(path,'r:gz') as t:
  for a in t:
   assert a.isfile() and a.name not in blobs and len(blobs)<count and 0<a.size<=2097152
   assert not a.name.startswith('/') and '..' not in a.name.split('/')
   b=t.extractfile(a).read();assert len(b)==a.size;blobs[a.name]=b
 assert len(blobs)==count;return blobs
def arrays(b):
 with np.load(io.BytesIO(b),allow_pickle=False) as z:return {k:z[k] for k in z.files}
def metric_errors(a,b,added):
 out={}
 for stage in ('coarse','dense'):
  for k,v in b[stage].items():
   if not added and any(t in k for t in ('Cover_at_3','Cover_at_1','Cover_at_0.5')):continue
   if k=='radius_gyration_ratio':continue
   factor=100 if k=='far20' or 'Cover' in k else 1
   out[stage+'/'+k]=abs(a[stage][k]-v)*factor
 return out

def main():
 E.mkdir(exist_ok=False);qpath=D/'SBC_NRHBS_C_CPU_scoring_execution_request_v1.json';assert sha(qpath.read_bytes())==H;q=load(qpath)
 assert str(Path(sys.executable).resolve())==q['interpreter']['path']
 assert q['arms']==['N','R','H','B','S'] and q['counts']==dict(model_rows=525,stage_values=1050,historical_identity_replay_rows=105,total_score_prediction_calls=630,case_pairs=105,sources=21,comparisons=7,bootstrap_replicates=2000)
 first=inventory();assert set(first)==set(q['expected_outputs']) and len(first)==6
 ex=load(D/'score525_execution_exit_v1.json');done=load(OUT/'completion.json')
 assert ex['status']=='CPU_SCORING_PROCESS_EXIT_ZERO_AWAITING_FREEZE_AUDIT' and ex['exit_code']==0 and ex['request_sha256']==H
 assert done['status']=='SCORED_AWAITING_READ_ONLY_FREEZE' and done['counts']==q['counts'] and done['request_sha256']==H and not done['formal_gate_executed'] and done['original_training_to_inference_same_GPU_criterion_met'] is False
 auth=load(D/'score525_user_authorization_v1.json');claim=load(D/'score525_single_attempt_claim_v1.json')
 assert auth['request_sha256']==H and auth['explicit_user_authorization'] is True and H in auth['user_authorization_text']
 assert claim['request_sha256']==H and claim['single_attempt_claimed'] and claim['asset_and_runtime_recheck_pass'] and claim['reference_files_verified']==210
 controls=[D/n for n in ('score525_user_authorization_v1.json','score525_single_attempt_claim_v1.json','score525_single_attempt_v1.log','score525_resource_monitor_v1.jsonl','score525_execution_exit_v1.json','launch_C_score525_once_v1.py')]
 controls_before={p.name:rec(p) for p in controls}
 live=[]
 for p in psutil.process_iter(['pid','cmdline']):
  try:
   argv=p.info['cmdline'] or []
   if any(str(Path(a).resolve()) in {q['entry']['path'],str((D/'launch_C_score525_once_v1.py').resolve())} for a in argv if a.endswith('.py')):live.append(p.info['pid'])
  except (psutil.AccessDenied,psutil.NoSuchProcess,OSError):continue
 assert not live
 for r in q.values():
  if isinstance(r,dict) and {'path','bytes','sha256'}<=r.keys():exact(r)
 case_index=load(exact(q['case_index']))['cases'];sources=q['source_ids'];assert len(case_index)==len(q['case_ids'])==105 and len(sources)==21 and sources==sorted(sources)
 for c in case_index:exact(c['reference']);exact(c['point_file'])
 assert [c['case_id'] for c in case_index]==q['case_ids'] and all(sum(c['source_id']==s for c in case_index)==5 for s in sources)
 monitor=[json.loads(l) for l in (D/'score525_resource_monitor_v1.jsonl').read_bytes().splitlines()];assert monitor
 assert all(0<=r['elapsed_seconds']<=q['limits']['wall_seconds'] and r['RSS_bytes']<=q['limits']['RSS_bytes'] and r['output_bytes']<=q['limits']['output_bytes'] and 0<=r['model_rows']<=525 and 0<=r['historical_identity_replay_rows']<=105 for r in monitor)
 for key in ('elapsed_seconds','model_rows','historical_identity_replay_rows'):assert [r[key] for r in monitor]==sorted(r[key] for r in monitor)
 assert ex['seconds']<=q['limits']['wall_seconds'] and done['seconds']<=ex['seconds'] and sum(r['bytes'] for r in first.values())<=q['limits']['output_bytes']
 rows=[json.loads(l) for l in (OUT/'model_scores.jsonl').read_bytes().splitlines()];finite(rows)
 assert len(rows)==525 and [(r['arm'],r['case_id']) for r in rows]==[(a,c) for c in q['case_ids'] for a in q['arms']]
 by={(r['arm'],r['case_id']):r for r in rows};assert len(by)==525
 for c in case_index:
  for a in q['arms']:
   r=by[a,c['case_id']];assert r['fold']=='C' and r['source_id']==c['source_id']
   assert r['severe_geometry']==(r['dense']['E_P95_mm']>20 or r['dense']['J_Cover_at_2']==0)
   g=r['geometry']['far_parent_child'];assert g['near_parent_far_child']+g['far_parent_far_child']==g['far_children'] and g['children']==8192 and g['far_children']/8192==r['dense']['far20']
   equal(r['coarse'],by['N',c['case_id']]['coarse'])
   for stage in ('coarse','dense'):
    for region in ('E','J'):
     values=[r[stage][region+'_Cover_at_'+str(t)] for t in (.5,1,2,3)]
     assert 0<=values[0]<=values[1]<=values[2]<=values[3]<=1
     stats=r['geometry'][stage]['forward_A1'][region];assert stats['status']=='OK' and stats['p95_mm']==r[stage][region+'_P95_mm']
     for k,t in enumerate(('0.5','1.0','2.0','3.0')):assert stats['coverage'][t]==values[k]
 indices=np.load(OUT/'source_bootstrap_indices.npy',allow_pickle=False);expected=np.random.Generator(np.random.PCG64(2026112811)).integers(0,21,size=(2000,21),dtype=np.int64)
 assert indices.dtype==np.int64 and indices.shape==(2000,21) and np.array_equal(indices,expected)
 summary=load(OUT/'paired_summary.json');finite(summary);pairs_list=[('S','N'),('S','R'),('S','H'),('S','B'),('R','N'),('H','R'),('B','R')]
 assert set(summary)==set(q['comparisons'])=={a+'_minus_'+b for a,b in pairs_list}
 rebuilt={}
 for left,right in pairs_list:
  saved=summary[left+'_minus_'+right];pairs=[]
  for cid in q['case_ids']:
   a,b=by[left,cid],by[right,cid]
   pairs.append(dict(case_id=cid,source_id=a['source_id'],defect=cid.split('__')[-1],B_severe=b['severe_geometry'],A_severe=a['severe_geometry'],delta={stage:{k:a[stage][k]-b[stage][k] for k in a[stage]} for stage in ('coarse','dense')}))
  equal(pairs,saved['pairs']);s=saved['summary'];assert s['source_ids']==sources and s['arm_aliases']=={'A':left,'B':right} and s['comparison']==left+'_minus_'+right
  calculated={}
  for stage in ('coarse','dense'):
   assert set(s['metrics'][stage])==set(by[left,q['case_ids'][0]][stage]);calculated[stage]={}
   for k,v in s['metrics'][stage].items():
    factor=100 if k=='far20' or 'Cover' in k else 1
    delta=np.array([np.mean([p['delta'][stage][k] for p in pairs if p['source_id']==src]) for src in sources])*factor
    arms={alias:float(np.mean([np.mean([by[arm,c['case_id']][stage][k] for c in case_index if c['source_id']==src]) for src in sources])*factor) for alias,arm in [('A',left),('B',right)]}
    leave=(delta.sum()-delta)/20
    expect=dict(unit='pp' if factor==100 else ('ratio' if k.endswith('_ratio') else 'mm'),arm_mean=arms,delta_A_minus_B=float(delta.mean()),by_source=delta.tolist(),CI95=np.percentile(delta[indices].mean(axis=1),[2.5,97.5]).tolist(),leave_one_source_range=[float(leave.min()),float(leave.max())])
    if k!='radius_gyration_ratio':expect['improved_sources']=int((delta>0 if 'Cover' in k else delta<0).sum())
    equal(expect,v);calculated[stage][k]=expect
   assert set(s['defect_deltas'][stage])=={p['defect'] for p in pairs}
   for defect,v in s['defect_deltas'][stage].items():
    p=[r for r in pairs if r['defect']==defect];assert len(p)==21;equal(v,{k:float(np.mean([r['delta'][stage][k] for r in p])) for k in p[0]['delta'][stage]})
  severe=dict(B=[p['case_id'] for p in pairs if p['B_severe']],A=[p['case_id'] for p in pairs if p['A_severe']],new=[p['case_id'] for p in pairs if p['A_severe'] and not p['B_severe']],rescued=[p['case_id'] for p in pairs if p['B_severe'] and not p['A_severe']],common=[p['case_id'] for p in pairs if p['A_severe'] and p['B_severe']])
  equal(severe,s['severe_case_ids']);rebuilt[left+'_minus_'+right]=dict(pairs=pairs,metrics=calculated,severe_case_ids=severe)
 print('Seven pair/source/CI/LOO/defect/severe reconstructions PASS',flush=True)
 # Independently inspect existing arrays, without computing any point-to-surface distance.
 newarc=archive(q['archive']['path'],530);oldarc=archive(q['historical_archive']['path'],214)
 listing=load(q['member_listing']['path'])
 assert [dict(name=k,bytes=len(v),sha256=sha(v)) for k,v in newarc.items()]==listing
 manifests=[json.loads(l) for l in newarc['manifest.jsonl'].splitlines()];assert len(manifests)==525
 manifest={(r['arm'],r['case_id']):r for r in manifests}
 history=[json.loads(l) for l in (OUT/'historical_identity_replay.jsonl').read_bytes().splitlines()];finite(history)
 assert len(history)==105 and [r['case_id'] for r in history]==q['case_ids']
 oldscores={r['case_id']:r for r in [json.loads(l) for l in Path(q['historical_scores']['path']).read_bytes().splitlines()] if r['arm']=='A'}
 coord_max={k:0. for k in ('coarse','prediction','S','delta')};error_max_mm=0.;error_max_pp=0.
 for c,r in zip(case_index,history):
  cid=c['case_id'];assert r['source_id']==c['source_id'] and r['status']=='IDENTITY_PASS'
  n=arrays(newarc['predictions/N_C__'+cid+'.npz']);a=arrays(oldarc['predictions/A_C__'+cid+'.npz'])
  coordinates={}
  for k in coord_max:
   d=float(np.abs(n[k].astype(np.float64)-a[k].astype(np.float64)).max());assert d<=q['identity_tolerances']['normalized_coordinate_max_abs'];coord_max[k]=max(coord_max[k],d)
   coordinates[k]=dict(byte_equal=n[k].tobytes()==a[k].tobytes(),max_abs_normalized=d)
  equal(coordinates,r['coordinate_identity'])
  for k in ('parent_index','token_index'):assert np.array_equal(n[k],a[k])
  for arm in q['arms']:
   v=arrays(newarc['predictions/'+arm+'_C__'+cid+'.npz'])
   for k in ('coarse','S','delta','parent_index','token_index'):assert v[k].tobytes()==n[k].tobytes()
   assert manifest[arm,cid]['FC_input_sha256']==manifest['N',cid]['FC_input_sha256']
  for got,old,added,key in ((r['historical_scores'],oldscores[cid],False,'historical_score_reproduction_errors'),(by['N',cid],r['historical_scores'],True,'current_N_vs_historical_errors')):
   errs=metric_errors(got,old,added);equal(errs,r[key])
   for k,v in errs.items():
    ispp='Cover' in k or k.endswith('/far20');assert v<=q['identity_tolerances']['coverage_far20_pp_abs_max' if ispp else 'distance_mm_abs_max']
    if ispp:error_max_pp=max(error_max_pp,v)
    else:error_max_mm=max(error_max_mm,v)
   assert got['severe_geometry']==old['severe_geometry']
  severe=r['historical_scores']['dense']['E_P95_mm']>20 or r['historical_scores']['dense']['J_Cover_at_2']==0
  assert r['historical_severe']==r['current_N_severe']==severe==by['N',cid]['severe_geometry']
 identity=load(OUT/'identity_summary.json');assert identity==dict(status='ALL105_HISTORICAL_N_AND_FIVE_ARM_COARSE_IDENTITY_PASS',cases=105,historical_replays=105,original_training_to_inference_same_GPU_criterion_met=False,cross_device_deviation_accepted=True,coordinate_tolerances=q['identity_tolerances'],all_severe_states_match=True,all_coarse_and_FC_input_byte_identity=True)
 last=inventory();assert first==last and controls_before=={p.name:rec(p) for p in controls}
 save(E/'independent_arithmetic_reconstruction_v1.json',rebuilt)
 receipt=dict(status='FORMAL_READONLY_SBC_SCORE525_POST_SCORING_FREEZE_AUDIT_PASS',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),request_sha256=H,counts=q['counts'],output_hashes=first,control_hashes=controls_before,stable_before_after=True,comparisons_recomputed=7,case_pair_deltas_recomputed=735,source_bootstrap_CI_and_leave_one_recomputed=True,defect_deltas_recomputed=True,severe_lists_recomputed=True,all_105_historical_replay_records_verified=True,historical_coordinate_max_abs_normalized=coord_max,historical_score_error_max_mm=error_max_mm,historical_score_error_max_pp=error_max_pp,five_arm_coarse_slots_and_actual_FC_input_bytes_verified=True,all_original_reference_point_files_rehashed=210,bootstrap_matrix_sha256=sha(indices.tobytes()),recorded_resource_samples=len(monitor),recorded_resources_pass=True,exit_code=0,scoring_worker_and_launcher_absent=True,cross_device_limitation_retained=True,original_training_to_inference_same_GPU_criterion_met=False,real_distance_scores_rerun=0,new_forward_calls=0,score_output_modified=False,formal_gate_executed=False,entrypoint=rec(Path(__file__)),scope='Independent arithmetic reconstruction and existing-array identity only; no original scorer/metric import or NN computation; no server operations')
 save(E/'formal_score_freeze_receipt_v1.json',receipt)
 save(E/'evidence_sha256_index_v1.json',{p.name:rec(p) for p in sorted(E.iterdir()) if p.is_file()})
 print(json.dumps({k:v for k,v in receipt.items() if k not in ('output_hashes','control_hashes')},ensure_ascii=True))
if __name__=='__main__':
 try:main()
 except BaseException:
  if E.is_dir() and not (E/'audit_failure_v1.json').exists():save(E/'audit_failure_v1.json',dict(status='READONLY_AUDIT_FAILED_STOP',traceback=traceback.format_exc(),score_output_modified=False,real_distance_scores_rerun=0))
  raise
