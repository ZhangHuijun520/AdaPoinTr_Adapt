"""Targeted CPU contracts: real asset decoding; distances on artificial geometry only."""
from pathlib import Path
import copy,hashlib,importlib.util,io,json,sys,time
from types import SimpleNamespace
import numpy as np

D=Path(__file__).resolve().parent;OUT=D/('cpu_validation_'+sys.argv[1] if len(sys.argv)>1 else 'cpu_validation_v1');OUT.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def put(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
 return rec(p)
s=importlib.util.spec_from_file_location('sbc_score',D/'ncp_D_score525_v1.py');w=importlib.util.module_from_spec(s);s.loader.exec_module(w)
q=json.loads((D/'NCP_D_CPU_scoring_validation_fixture_v1.json').read_bytes());rid=sha((D/'NCP_D_CPU_scoring_validation_fixture_v1.json').read_bytes())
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
check('C04_wrong_bootstrap_hash_rejected',lambda:change('bootstrap_indices',dict(q['bootstrap_indices'],sha256='0'*64)))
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
 for c in index['cases']:
  cid=c['case_id'];native=w.verify_payload(arc['predictions/N_D__'+cid+'.npz'])
  assert all(r['byte_equal'] for r in w.coordinate_identity(native,w.verify_payload(a[cid])).values())
  for arm in w.ARMS[1:]:
   current=w.verify_payload(arc['predictions/'+arm+'_D__'+cid+'.npz'])
   assert all(current[k].tobytes()==native[k].tobytes() for k in ('coarse','S','delta','parent_index','token_index'))
 return dict(real_historical_payloads_decoded=105,real_distance_scores=0,coordinate_comparisons=105)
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
 a=w.bootstrap(q);want=np.random.Generator(np.random.PCG64(2026112811)).integers(0,21,size=(2000,21),dtype=np.int64)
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
  r=w.comparison(core,synthetic,q['source_ids'],w.bootstrap(q),a,b);n=delta[a]-delta[b]
  stats=r['summary']['metrics']['dense'];assert len(r['pairs'])==105 and stats['CD_L1_mm']['delta_A_minus_B']==n
  assert abs(stats['J_Cover_at_2']['delta_A_minus_B']+n)<1e-12 and stats['CD_L1_mm']['leave_one_source_range']==[n,n]
  assert stats['CD_L1_mm']['improved_sources']==0
 return 'Seven left-minus-right comparisons, pp, CIs, source LOO and strict improvement signs'
check('C22_all_seven_comparison_signs_pp_CI_and_LOO',signs_and_loo)

diagnostic=w.module(q['diagnostic_core'])
def checked_transitions():
 calls=[]
 class Metric:
  def __init__(self,vector):self.vector=vector
  def __getattr__(self,k):return getattr(metric,k)
  def nearest(self,query,points):
   calls.append((query is ref['a_centers'],len(points)))
   if query is ref['a_centers']:return self.vector
   return metric.nearest(query,points)
 n,dn=w.score_one(core,Metric(np.array([2.,2.01,3.,3.01])),art,ref,a2,gt,norm,keep_dense=True)
 t,dt=w.score_one(core,Metric(np.array([2.01,2.,3.01,3.])),art,ref,a2,gt,norm,keep_dense=True)
 before=len(calls)
 r=w.coverage_transitions(diagnostic,ref,dn,dt,n,t)
 assert len(calls)==before==12 and sum(is_forward for is_forward,_ in calls)==4
 for region,threshold,loss,gain in [('E','2.0',100/3,200/3),('J','3.0',300/7,400/7)]:
  row=r[region][threshold]
  for key,value in dict(Loss=loss,Gain=gain,Retained=0,Net=gain-loss).items():assert abs(row[key]-value)<1e-10
 identical=w.coverage_transitions(diagnostic,ref,dn,dn,n,n)
 assert all(x['Gain']==x['Loss']==x['Net']==0 for thresholds in identical.values() for x in thresholds.values())
 return dict(nearest_calls_per_score=6,extra_nearest_calls_for_transitions=0,verified_weighted_regions=['E','J'])
check('C23_threshold_transfer_conservation_and_distance_reuse',checked_transitions)

def grouped_transitions():
 for row in synthetic:
  level=w.ARMS.index(row['arm'])
  source=q['source_ids'].index(row['source_id'])
  delta=level*(source+1)/10
  row['native_coverage_transitions_pp']={r:{str(t):dict(Gain=2*delta,Loss=delta,Retained=60-delta,Net=delta) for t in w.TAUS} for r in ('E','J')}
 indices=w.bootstrap(q)
 s=w.summarize_transitions(diagnostic,synthetic,q['source_ids'],indices)
 assert len(s['arm_statistics'])==5 and len(s['paired_statistics'])==7
 levels=(np.arange(21)+1)/10
 for a,b in w.PAIRS:
  multiplier=w.ARMS.index(a)-w.ARMS.index(b);want=levels*multiplier
  z=s['paired_statistics'][a+'_minus_'+b]['J']['3.0']['Loss']
  assert np.allclose(z['source_values'],want)
  assert np.allclose(z['CI95'],np.percentile(want[indices].mean(axis=1),[2.5,97.5]))
  assert np.allclose([z['LOO_min'],z['LOO_max']],[(want.sum()-want.max())/20,(want.sum()-want.min())/20])
 return dict(bootstrap_draws=len(indices),paired_contrasts=7,sources=21)
check('C24_source_bootstrap_and_LOO_for_transitions',grouped_transitions)

def only_read_assets():
 w.check_runtime(q)
 for r in q.values():
  if isinstance(r,dict) and set(r)=={'path','bytes','sha256'}:w.exact(r)
 for c in index['cases']:
  for k in ('reference','point_file'):w.exact(c[k])
 assert not Path(q['output']).exists() and not Path(q['control']).exists()
 return dict(frozen_case_geometry_files=210,real_score_calls=0)
check('C25_all_frozen_inputs_and_fresh_targets',only_read_assets)

def launcher_auth_failure():
 import subprocess
 # Deliberately invalid request hash. Neither execution path may be created.
 p=subprocess.run([sys.executable,'-I','-B',q['launcher']['path'],
     '--request',str(D/'NCP_D_CPU_scoring_validation_fixture_v1.json'),'--request-sha256','0'*64,
     '--authorization',str(OUT/'absent.json'),'--authorization-sha256','0'*64],capture_output=True,timeout=15)
 assert p.returncode!=0 and b'Request SHA256 mismatch' in p.stderr
 assert not Path(q['output']).exists() and not Path(q['control']).exists()
 return dict(real_worker_started=False)
check('C26_launcher_rejects_bad_hash_before_writing',launcher_auth_failure)
check('C27_wrong_fold_rejected_by_authorization_and_manifest',
      lambda:(change('fold','C'),bad_manifest('fold','C')))
put(OUT/'passed_checks.json',dict(status='PASS_NCP_D_FIVE_ARM_CPU_CONTRACT',checks=checks,real_score_calls=0,real_forward_calls=0,training_calls=0))
