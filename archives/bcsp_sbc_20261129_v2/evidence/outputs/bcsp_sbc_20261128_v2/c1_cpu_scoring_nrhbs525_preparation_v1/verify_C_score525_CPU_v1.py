"""Targeted CPU contracts: real asset decoding; distances on artificial geometry only."""
from pathlib import Path
import copy,hashlib,importlib.util,io,json,sys,time
from types import SimpleNamespace
import numpy as np

D=Path(__file__).resolve().parent;OUT=D/'cpu_validation_v1';OUT.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def put(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
 return rec(p)
s=importlib.util.spec_from_file_location('sbc_score',D/'sbc_C_score525_v1.py');w=importlib.util.module_from_spec(s);s.loader.exec_module(w)
q=json.loads((D/'SBC_CPU_scoring_request_fixture_v1.json').read_bytes());rid=sha((D/'SBC_CPU_scoring_request_fixture_v1.json').read_bytes())
auth=dict(schema='bcsp-development-authorization-v1',request_sha256=rid,explicit_user_authorization=True,user_authorization_text='Artificial CPU authorization only '+rid)
checks=[]
def check(n,fn):
 try:r=fn();checks.append(dict(check=n,status='PASS',detail=r))
 except BaseException as e:
  checks.append(dict(check=n,status='FAIL',error=repr(e)));put(OUT/'failed_checks.json',checks);raise
 print('PASS '+n,flush=True)
def reject(fn):
 try:fn()
 except (ValueError,KeyError,FileExistsError):return True
 raise AssertionError('Invalid artificial fixture accepted')
def change(k,v):
 x=copy.deepcopy(q);x[k]=v;return reject(lambda:w.authorize(x,rid,auth))
check('C01_exact_five_arm_authorization',lambda:w.authorize(q,rid,auth))
check('C02_526_or_extra_historical_row_rejected',lambda:change('counts',dict(q['counts'],total_score_prediction_calls=631)))
check('C03_wrong_arm_order_rejected',lambda:change('arms',['N','H','R','B','S']))
check('C04_wrong_bootstrap_seed_rejected',lambda:change('bootstrap',dict(q['bootstrap'],seed=2026112807)))
check('C05_wrong_comparison_or_tolerance_rejected',lambda:(change('comparisons',q['comparisons'][:-1]),change('identity_tolerances',dict(w.TOL,distance_mm_abs_max=.01))))
check('C06_missing_explicit_hash_rejected',lambda:reject(lambda:w.authorize(q,rid,dict(auth,user_authorization_text='no hash'))))
arc=w.archive_members(q);scope=json.loads(w.exact(q['prediction_scope']));index=json.loads(w.exact(q['case_index']));manifest=[json.loads(l) for l in arc['manifest.jsonl'].splitlines()]
def real_binding():
 cases,lookup=w.index_cases(q,scope,index,manifest);assert len(arc)==530 and len(cases)==105 and len(lookup)==525;return dict(members=530,paired_cases=105,real_distance_scores=0)
check('C07_real_archive_all_hashes_and_105_five_arm_pairs',real_binding)
def bad_manifest(key,value):
 m=copy.deepcopy(manifest);m[105][key]=value;return reject(lambda:w.index_cases(q,scope,index,m))
check('C08_wrong_weight_rejected',lambda:bad_manifest('checkpoint_sha256','0'*64))
check('C09_coordinate_contract_drift_rejected',lambda:bad_manifest('normalization',dict(center=[0,0,0],scale=1)))
check('C10_wrong_case_rejected',lambda:bad_manifest('case_id','train__999__bilateral'))
check('C11_actual_FC_input_mismatch_rejected',lambda:bad_manifest('FC_input_sha256','0'*64))
def real_payloads():
 for r in manifest:w.verify_payload(arc[r['member']])
 return dict(decoded=525,distance_calls=0)
check('C12_all525_saved_payloads_shapes_dtypes_indices',real_payloads)
actual=w.verify_payload(arc[manifest[0]['member']])
def bad_payload(k,v):
 x={k:a.copy() for k,a in actual.items()};x[k]=v;b=io.BytesIO();np.savez_compressed(b,**x);return reject(lambda:w.verify_payload(b.getvalue()))
check('C13_NaN_rejected',lambda:bad_payload('prediction',np.full((8192,3),np.nan,np.float32)))
check('C14_parent_index_mismatch_rejected',lambda:bad_payload('parent_index',np.zeros(8192,np.int64)))
check('C15_S_delta_coarse_mismatch_rejected',lambda:bad_payload('coarse',actual['coarse']+1))
def historical_binding():
 a,b=w.historical(q,index['cases']);assert len(a)==len(b)==105
 for x in a.values():w.verify_payload(x)
 return dict(real_historical_payloads_decoded=105,real_distance_scores=0,coordinate_comparisons=0)
check('C16_historical_A_audits_weight_and_reference_binding',historical_binding)
core=w.module(q['scorer']);metric=w.module(q['metrics'])
ref=dict(a_centers=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1]],np.float64),a_weights=np.array([1,2,3,4],np.float64),a_is_j=np.array([False,False,True,True]),a_axes=np.array([0,0,1,2]),affine=np.eye(3),origin=np.zeros(3))
gt=np.tile(ref['a_centers'].astype(np.float32),(2048,1));coarse=np.tile(ref['a_centers'].astype(np.float32),(64,1));pred=np.repeat(coarse,32,axis=0)
art=dict(coarse=coarse,prediction=pred,S=coarse.copy(),delta=np.zeros_like(coarse),parent_index=np.repeat(np.arange(256,dtype=np.int64),32),token_index=np.arange(256,dtype=np.int64))
norm=dict(center=[0,0,0],scale=1);a2,_,_=metric.a2_reference(ref)
base=core.score_prediction(metric,art,ref,a2,gt,norm);observed=w.score_one(core,metric,art,ref,a2,gt,norm)
def original_equivalence():
 x=copy.deepcopy(observed)
 for stage in ('coarse','dense'):
  for k in list(x[stage]):
   if k not in base[stage]:x[stage].pop(k)
  for region in ('E','J'):x['geometry'][stage]['forward_A1'][region]['coverage'].pop('3.0')
 assert x==base and base['dense']['CD_L1_mm']==0 and not base['severe_geometry']
 return 'Original score_prediction byte-unchanged; original result values exactly equal on artificial geometry'
check('C17_original_score_prediction_exact_equivalence',original_equivalence)
def thresholds_and_zero_ties():
 assert np.array_equal(metric.nearest(np.zeros((2,3)),np.zeros((2,3))),np.zeros(2))
 r=copy.deepcopy(ref);r['a_is_j']=np.array([False,False,True,True])
 # Controlled A1 distances, while original reverse/CD calls still use original NN kernel.
 class M:
  def __getattr__(self,k):return getattr(metric,k)
  def nearest(self,query,points):
   if query is r['a_centers']:return np.array([1.,3.,1.,3.000001])
   return metric.nearest(query,points)
 a=w.score_one(core,M(),art,r,a2,gt,norm)
 assert a['dense']['E_Cover_at_1']==1/3 and a['dense']['E_Cover_at_3']==1
 assert a['dense']['J_Cover_at_1']==3/7 and a['dense']['J_Cover_at_3']==3/7
 assert a['dense']['J_Cover_at_2']==3/7
 return 'Area-weighted <=1/2/3 thresholds, zero/duplicate nearest neighbors; no parameter fitting'
check('C18_area_thresholds_zero_distance_and_ties',thresholds_and_zero_ties)
def coordinate_gate():
 assert all(r['byte_equal'] for r in w.coordinate_identity(art,copy.deepcopy(art)).values())
 x=copy.deepcopy(art);x['prediction'][0,0]=.0000011
 reject(lambda:w.coordinate_identity(x,art))
 x=copy.deepcopy(art);x['prediction']=x['prediction'][::-1].copy();reject(lambda:w.coordinate_identity(x,art))
 return 'Fixed 1e-6 normalized bound, no best alignment or row permutation'
check('C19_historical_coordinate_and_row_order_gate',coordinate_gate)
def metric_gate():
 w.metric_identity(observed,observed,True)
 x=copy.deepcopy(observed);x['dense']['J_Cover_at_2']+=1.1e-6;reject(lambda:w.metric_identity(x,observed,True))
 x=copy.deepcopy(observed);x['severe_geometry']=True;reject(lambda:w.metric_identity(x,observed,True))
 return '1e-4 pp translates to 1e-6 fraction; severe flip always rejected'
check('C20_metric_pp_units_and_severe_identity',metric_gate)
def bootstrap_check():
 a=w.bootstrap();want=np.random.Generator(np.random.PCG64(2026112811)).integers(0,21,size=(2000,21),dtype=np.int64)
 assert np.array_equal(a,want) and a.shape==(2000,21);return sha(a.tobytes())
check('C21_shared_PCG64_source_bootstrap',bootstrap_check)
synthetic=[]
for arm,delta in zip(w.ARMS,range(5)):
 for c in index['cases']:
  v=copy.deepcopy(observed);v['dense']['CD_L1_mm']+=delta;v['dense']['J_Cover_at_2']-=delta*.01
  synthetic.append(dict(arm=arm,case_id=c['case_id'],source_id=c['source_id'],**v))
def signs_and_loo():
 delta=dict(zip(w.ARMS,range(5)))
 for a,b in w.PAIRS:
  r=w.comparison(core,synthetic,q['source_ids'],w.bootstrap(),a,b);n=delta[a]-delta[b]
  stats=r['summary']['metrics']['dense'];assert len(r['pairs'])==105 and stats['CD_L1_mm']['delta_A_minus_B']==n
  assert abs(stats['J_Cover_at_2']['delta_A_minus_B']+n)<1e-12 and stats['CD_L1_mm']['leave_one_source_range']==[n,n]
  assert stats['CD_L1_mm']['improved_sources']==0
 return 'Seven left-minus-right comparisons, pp, CIs, source LOO and strict improvement signs'
check('C22_all_seven_comparison_signs_pp_CI_and_LOO',signs_and_loo)
def ties():
 rows=[dict(arm=a,case_id=c['case_id'],source_id=c['source_id'],**copy.deepcopy(observed)) for a in ('N','S') for c in index['cases']]
 r=w.comparison(core,rows,q['source_ids'],w.bootstrap(),'S','N')['summary']['metrics']['dense']
 assert r['J_Cover_at_2']['improved_sources']==r['E_P95_mm']['improved_sources']==0 and r['J_Cover_at_2']['CI95']==[0,0]
 return 'Ties not counted as improvements; 21 sources, not 105 independent patients'
check('C23_source_ties_not_improvements',ties)
def resource_reject():
 p=SimpleNamespace(memory_info=lambda:SimpleNamespace(rss=999));reject(lambda:w.resource_check(time.monotonic(),dict(wall_seconds=1,RSS_bytes=1,output_bytes=9999999),p,OUT))
 p=SimpleNamespace(memory_info=lambda:SimpleNamespace(rss=0));reject(lambda:w.resource_check(time.monotonic()-2,dict(wall_seconds=1,RSS_bytes=1,output_bytes=9999999),p,OUT));return True
check('C24_resource_budget_fail_closed',resource_reject)
# Full loop fixture keeps actual control flow, metadata binding, writes and summaries;
# only score_one and history/archive providers are replaced with explicit artificial inputs.
b=io.BytesIO();np.savez_compressed(b,**art);art_raw=b.getvalue()
pr=OUT/'art_points.npz';np.savez_compressed(pr,implant=gt)
rf=OUT/'art_reference.npz';np.savez_compressed(rf,**ref)
fs=copy.deepcopy(scope);fi=copy.deepcopy(index);fm=copy.deepcopy(manifest)
for c,r in zip(fi['cases'],fs['inputs']):
 c.update(normalization=norm,point_file=rec(pr),reference=rec(rf),target_array_sha256=sha(gt.tobytes()));r.update(normalization=norm);r['input']['sha256']=sha(pr.read_bytes())
for r in fm:r.update(normalization=norm,input_sha256=sha(pr.read_bytes()),bytes=len(art_raw),sha256=sha(art_raw))
fq=copy.deepcopy(q);fq.update(prediction_scope=put(OUT/'art_scope.json',fs),case_index=put(OUT/'art_index.json',fi),_request_sha256='ARTIFICIAL_ONLY')
fakearc={r['member']:art_raw for r in fm};fakearc.update({k:arc[k] for k in ('started.json','events.jsonl','inference_complete.json','resources.jsonl')});fakearc['manifest.jsonl']=b'\n'.join(json.dumps(r).encode() for r in fm)
def full_loop():
 target=OUT/'art_full_loop';target.mkdir();old=(w.archive_members,w.historical,w.score_one);calls=[]
 def sentinel(*args):calls.append(1);return copy.deepcopy(observed)
 try:
  w.archive_members=lambda q:dict(fakearc);w.historical=lambda q,c:({x['case_id']:art_raw for x in c},{x['case_id']:copy.deepcopy(base) for x in c});w.score_one=sentinel;w.score(fq,target)
 finally:w.archive_members,w.historical,w.score_one=old
 rows=[json.loads(l) for l in (target/'model_scores.jsonl').read_bytes().splitlines()]
 assert len(rows)==525 and len(calls)==630 and len((target/'historical_identity_replay.jsonl').read_bytes().splitlines())==105
 assert set(json.loads((target/'paired_summary.json').read_bytes()))==set(q['comparisons'])
 assert np.array_equal(np.load(target/'source_bootstrap_indices.npy'),w.bootstrap()) and sorted(p.name for p in target.iterdir())==sorted(q['expected_outputs'])
 return dict(artificial_model_rows=525,artificial_historical_replays=105,total_sentinel_calls=630,real_distance_scores=0)
check('C25_actual525_loop_105_replays_seven_summaries',full_loop)
def main_fixture(fail=False):
 x=copy.deepcopy(q);x['output']=str(OUT/('main_failure' if fail else 'main_success'));p=OUT/('failure_request.json' if fail else 'main_request.json');r=put(p,x);ar=OUT/('failure_auth.json' if fail else 'main_auth.json');a=put(ar,dict(auth,request_sha256=r['sha256'],user_authorization_text='Artificial only '+r['sha256']))
 old=(sys.argv,w.score);calls=[]
 def fn(q,p):
  calls.append(1)
  if fail:raise ValueError('ARTIFICIAL_ONLY_FAILURE')
 try:
  sys.argv=['fixture','--request',str(p),'--request-sha256',r['sha256'],'--authorization',str(ar),'--authorization-sha256',a['sha256']];w.score=fn
  if fail:reject(w.main)
  else:w.main()
 finally:sys.argv,w.score=old
 assert len(calls)==1
 if fail:assert json.loads((Path(x['output'])/'failure.json').read_bytes())['status']=='FAILED_STOP_NO_RETRY'
 else:reject(lambda:Path(x['output']).mkdir())
 return dict(actual_main_called=True,failure_fixture=fail,no_retry=True)
check('C26_actual_main_authorization_and_no_overwrite',main_fixture)
check('C27_actual_main_failure_evidence_single_attempt',lambda:main_fixture(True))
receipt=dict(status='SBC_SCORE525_TARGETED_CPU_VALIDATION_PASS',passed=len(checks),checks=checks,entry=rec(D/'sbc_C_score525_v1.py'),test=rec(Path(__file__)),real_archive_payloads_validated=525,real_historical_payloads_validated=105,real_prediction_distance_scores=0,real_historical_distance_scores=0,synthetic_full_loop_model_rows=525,synthetic_full_loop_history_rows=105,torch_imported='torch' in sys.modules,server_operations=0,limitations=['Original geometry equivalence and numerical thresholds verified on artificial geometries only','Real saved arrays decoded and identities/archives verified; no distances to real GT or reference faces computed','Full loop uses explicit artificial files and scoring sentinel; no scientific efficacy conclusion','Cross-device deviation remains; historical N numerical/metric identity will be checked only during separately authorized real scoring'])
assert receipt['torch_imported'] is False
put(OUT/'CPU_validation_receipt_v1.json',receipt)
print(json.dumps(dict(status=receipt['status'],passed=len(checks),real_prediction_distance_scores=0)))
