"""Five-arm offline scoring; original geometry scorer unchanged; explicit authorization required."""
import argparse,hashlib,importlib.util,io,json,os,sys,tarfile,time
from pathlib import Path,PurePosixPath
from types import FunctionType
os.environ.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2')
import numpy as np

ARMS=('N','R','H','B','S')
PAIRS=(('S','N'),('S','R'),('S','H'),('S','B'),('R','N'),('H','R'),('B','R'))
COUNTS=dict(model_rows=525,stage_values=1050,historical_identity_replay_rows=105,total_score_prediction_calls=630,case_pairs=105,sources=21,comparisons=7,bootstrap_replicates=2000)
BOOTSTRAP_SEED=2026112811
TOL=dict(normalized_coordinate_max_abs=1e-6,distance_mm_abs_max=1e-4,coverage_far20_pp_abs_max=1e-4)

def need(ok,why):
 if not ok:raise ValueError(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def exact(rec):
 p=Path(rec['path']);a=p.stat()
 need(p.is_absolute() and p.resolve()==p and not p.is_symlink() and p.is_file() and a.st_size==rec['bytes'],'frozen path/size')
 b=p.read_bytes();z=p.stat();need((a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns) and digest(b)==rec['sha256'],'frozen bytes');return b
def module(rec):
 exact(rec);s=importlib.util.spec_from_file_location(Path(rec['path']).stem,rec['path']);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def save(path,value):
 with path.open('x',encoding='utf-8',newline='\n') as f:json.dump(value,f,allow_nan=False);f.write('\n')
def authorize(q,h,a):
 need(q['schema']=='bcsp-sbc-C-nrhbs-cpu-score-v1' and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized'] and q['counts']==COUNTS and q['arms']==list(ARMS),'exact five-arm scope')
 need(q['comparisons']==[a+'_minus_'+b for a,b in PAIRS] and q['bootstrap']==dict(generator='PCG64',seed=BOOTSTRAP_SEED,replicates=2000,source_count=21) and q['identity_tolerances']==TOL,'frozen statistics/tolerances')
 need(q['single_attempt'] and not q['automatic_retry'] and not q['formal_gate_executed_here'],'single score only')
 need(set(a)=={'schema','request_sha256','explicit_user_authorization','user_authorization_text'} and a['schema']=='bcsp-development-authorization-v1' and a['request_sha256']==h and a['explicit_user_authorization'] is True and h in a['user_authorization_text'],'separate exact-hash authorization')
def tar_read(raw,maximum):
 out={};observed=[]
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
  for a in t:
   p=PurePosixPath(a.name);need(a.isfile() and not p.is_absolute() and '..' not in p.parts and a.name not in out and len(out)<maximum and 0<a.size<=2097152,'safe archive')
   b=t.extractfile(a).read();need(len(b)==a.size,'member size');out[a.name]=b;observed.append(dict(name=a.name,bytes=len(b),sha256=digest(b)))
 need(len(out)==maximum,'complete archive');return out,observed
def archive_members(q):
 audit=json.loads(exact(q['prediction_freeze']));local=json.loads(exact(q['local_download_verification']))
 need(audit['status']=='FORMAL_READONLY_SBC_NATIVE525_POST_PREDICTION_FREEZE_AUDIT_PASS' and audit['request_sha256']==q['prediction_request_sha256'] and audit['predictions']==525 and audit['archive_members']==530 and audit['all_state_buffers_modes_requires_grad_and_combined_RNG_unchanged'] and audit['common_five_arm_coarse_and_FC_input_byte_identity'],'prediction freeze')
 need(local['status']=='SBC_NATIVE525_LOCAL_DOWNLOAD_AND_ALL_MEMBERS_VERIFIED' and local['formal_remote_audit_sha256']==q['prediction_freeze']['sha256'] and local['request_sha256']==q['prediction_request_sha256'] and local['all_local_member_hashes_match'],'local freeze')
 raw=exact(q['archive']);listing=json.loads(exact(q['member_listing']))
 need(digest(raw)==audit['archive']['sha256'] and len(raw)==audit['archive']['bytes'] and q['member_listing']['sha256']==audit['listing_sha256'],'archive binding')
 for key,r in [('archive_checksum',q['archive']),('listing_checksum',q['member_listing'])]:need(exact(q[key]).decode().split()==[r['sha256'],Path(r['path']).name],'sidecar')
 arc,rows=tar_read(raw,530);need(rows==listing,'every archive member hash');return arc
def index_cases(q,s,index,manifest):
 cases=index['cases'];need(len(cases)==len({c['case_id'] for c in cases})==105 and [c['case_id'] for c in cases]==q['case_ids']==s['case_ids'],'105 fixed ordered cases')
 need(sorted({c['source_id'] for c in cases})==q['source_ids'] and len(q['source_ids'])==21 and all(sum(c['source_id']==a for c in cases)==5 for a in q['source_ids']),'21 sources x5')
 need(len(manifest)==len(s['schedule'])==525,'525 manifest schedule');lookup={}
 for j,(arm,c) in enumerate(((a,c) for a in ARMS for c in cases),1):
  r=manifest[j-1];src=s['inputs'][(j-1)%105];cid=c['case_id']
  need(s['schedule'][j-1]==dict(index=j,arm=arm,case_id=cid),'scope schedule')
  need((r['index'],r['arm'],r['fold'],r['case_id'],r['source_id'],r['donor_seed'],r['refinement_seed'])==(j,arm,'C',cid,c['source_id'],2026112101,None if arm=='N' else 2026112807),'arm/case/seeds')
  need(r['normalization']==c['normalization']==src['normalization'] and c['normalization_source']=='defective_bbox' and r['input_sha256']==c['point_file']['sha256']==src['input']['sha256'] and r['partial_array_sha256']==src['partial_array_sha256'] and r['checkpoint_sha256']==q['checkpoint_hashes'][arm],'frame/input/checkpoint')
  need(r['FC_calls']==1 and r['SSM_calls']==36 and r['MultiheadAttention_calls']==0 and r['FC_input_shape']==[1,256,384] and len(r['FC_input_sha256'])==64 and r['member']==f'predictions/{arm}_C__{cid}.npz','native diagnostics')
  lookup[arm,cid]=r
 for c in cases:need(len({lookup[a,c['case_id']]['FC_input_sha256'] for a in ARMS})==1,'common frozen FC input')
 return cases,lookup
def verify_payload(raw):
 keys={'coarse','prediction','S','delta','parent_index','token_index'}
 with np.load(io.BytesIO(raw),allow_pickle=False) as z:need(len(z.files)==6 and set(z.files)==keys,'exact prediction fields');v={k:z[k] for k in keys}
 for k in keys-{'parent_index','token_index'}:need(v[k].shape==((8192 if k=='prediction' else 256),3) and v[k].dtype==np.float32 and np.isfinite(v[k]).all(),'finite FP32 '+k)
 ids=np.arange(256,dtype=np.int64)
 need(v['parent_index'].dtype==v['token_index'].dtype==np.int64 and np.array_equal(v['parent_index'],np.repeat(ids,32)) and np.array_equal(v['token_index'],ids) and np.array_equal(v['S']+v['delta'],v['coarse']),'coarse/parent slot identity');return v
def historical(q,cases):
 audit=json.loads(exact(q['historical_prediction_audit']));freeze=json.loads(exact(q['historical_score_audit']))
 need(audit['status']=='FORMAL_READ_ONLY_POST_PREDICTION_FREEZE_PASS' and freeze['status']=='FORMAL_READ_ONLY_POST_SCORE_FREEZE_PASS','historical formal audits')
 need(any(Path(r['path']).name==Path(q['historical_archive']['path']).name and r['bytes']==q['historical_archive']['bytes'] and r['sha256']==q['historical_archive']['sha256'] for r in audit['artifacts']) and q['historical_scores'] in freeze['files'] and freeze['request_sha256']==q['historical_scoring_request']['sha256'],'historical audited file bytes and local scoring assets')
 oldq=json.loads(exact(q['historical_scoring_request']));need(oldq['case_index']==q['case_index'] and oldq['archive']==q['historical_archive'],'historical reference identity')
 arc,_=tar_read(exact(q['historical_archive']),214)
 manifest=[json.loads(l) for l in arc['inference_manifest.jsonl'].splitlines()];need(len(manifest)==210,'historical210 manifest')
 selected={};ids={c['case_id'] for c in cases}
 for r in manifest:
  if r['variant']!='A':continue
  cid=r['case_id'];need(cid in ids and cid not in selected and r['fold']=='C' and r['checkpoint_sha256']==q['checkpoint_hashes']['N'],'historical A weight/case')
  c=next(c for c in cases if c['case_id']==cid);need(r['normalization']==c['normalization'] and r['input_sha256']==c['point_file']['sha256'],'historical input frame')
  n=r['prediction']['name'];b=arc[n];need(len(b)==r['prediction']['bytes'] and digest(b)==r['prediction']['sha256'],'historical member bytes');selected[cid]=b
 rows=[json.loads(l) for l in exact(q['historical_scores']).splitlines()];old={r['case_id']:r for r in rows if r['arm']=='A'}
 need(len(rows)==210 and set(selected)==set(old)==ids,'105 historical A identities');return selected,old
def coordinate_identity(now,old):
 out={}
 for k in ('coarse','prediction','S','delta'):
  a,b=now[k],old[k];d=float(np.abs(a.astype(np.float64)-b.astype(np.float64)).max());out[k]=dict(byte_equal=a.tobytes()==b.tobytes(),max_abs_normalized=d)
  need(d<=TOL['normalized_coordinate_max_abs'],'historical normalized coordinate identity '+k)
 for k in ('parent_index','token_index'):need(np.array_equal(now[k],old[k]),'historical row/parent identity')
 return out
def bootstrap():return np.random.Generator(np.random.PCG64(BOOTSTRAP_SEED)).integers(0,21,size=(2000,21),dtype=np.int64)
def comparison(core,rows,sources,indices,first,second):
 alias={first:'A',second:'B'};selected=[dict(r,arm=alias[r['arm']]) for r in rows if r['arm'] in alias]
 fn=core.summarize;fn=FunctionType(fn.__code__,dict(fn.__globals__,ARMS=('B','A')),fn.__name__)
 pairs,summary=fn(selected,sources,indices);summary.update(comparison=first+'_minus_'+second,arm_aliases={'A':first,'B':second});return dict(pairs=pairs,summary=summary)
def score_one(core,metric,arr,ref,a2,gt,norm):
 captured={}
 class Observe:
  def __getattr__(self,k):return getattr(metric,k)
  def nearest(self,query,points):
   v=metric.nearest(query,points)
   if query is ref['a_centers'] and len(points) in (256,8192):captured['coarse' if len(points)==256 else 'dense']=v
   return v
 out=core.score_prediction(Observe(),arr,ref,a2,gt,norm);need(set(captured)=={'coarse','dense'},'both original forward distances captured')
 for stage,v in captured.items():
  j=ref['a_is_j'].astype(bool)
  for label,mask in (('E',~j),('J',j)):
   w=ref['a_weights'][mask];d=v[mask];need(len(w)>0 and np.all(w>0) and np.isfinite(d).all(),'nonempty finite area support')
   for t in (.5,1,3):out[stage][label+'_Cover_at_'+str(t)]=float(np.average(d<=t,weights=w))
   st=out['geometry'][stage]['forward_A1'][label];st['coverage']['3.0']=out[stage][label+'_Cover_at_3']
 return out
def metric_identity(now,old,include_added):
 errors={}
 for stage in ('coarse','dense'):
  for k,v in old[stage].items():
   if not include_added and ('Cover_at_3' in k or 'Cover_at_1' in k or 'Cover_at_0.5' in k):continue
   if k=='radius_gyration_ratio':continue
   factor=100 if 'Cover' in k or k=='far20' else 1
   error=abs(now[stage][k]-v)*factor;limit=TOL['coverage_far20_pp_abs_max'] if factor==100 else TOL['distance_mm_abs_max']
   need(error<=limit,'historical/fixed-coarse score identity '+stage+'/'+k);errors[stage+'/'+k]=error
 need(now['severe_geometry']==old['severe_geometry'],'historical severe state identity');return errors
def resource_check(start,limits,proc,out):
 need(time.monotonic()-start<=limits['wall_seconds'] and proc.memory_info().rss<=limits['RSS_bytes'] and sum(p.stat().st_size for p in out.iterdir() if p.is_file())<=limits['output_bytes'],'CPU score resource budget')
def score(q,result):
 import psutil,scipy
 from threadpoolctl import threadpool_limits
 need([np.__version__,scipy.__version__]==q['numeric_versions'],'CPU numeric versions')
 start=time.monotonic();proc=psutil.Process();arc=archive_members(q);scope=json.loads(exact(q['prediction_scope']));index=json.loads(exact(q['case_index']))
 cases,lookup=index_cases(q,scope,index,[json.loads(l) for l in arc['manifest.jsonl'].splitlines()]);history,old_scores=historical(q,cases)
 core=module(q['scorer']);metric=module(q['metrics']);indices=bootstrap();scores=[];replays=[];calls=0
 with threadpool_limits(limits=1),(result/'model_scores.jsonl').open('x',encoding='utf-8',newline='\n') as log,(result/'historical_identity_replay.jsonl').open('x',encoding='utf-8',newline='\n') as histlog:
  for c in cases:
   resource_check(start,q['limits'],proc,result)
   with np.load(io.BytesIO(exact(c['reference'])),allow_pickle=False) as z:ref={k:z[k] for k in z.files}
   with np.load(io.BytesIO(exact(c['point_file'])),allow_pickle=False) as z:y=z['implant']
   need(y.shape==(8192,3) and y.dtype==np.float32 and np.isfinite(y).all() and digest(y.tobytes())==c['target_array_sha256'],'fixed GT')
   gt=metric.world_points(y,c['normalization']);a2,_,_=metric.a2_reference(ref);cid=c['case_id'];payload={}
   for arm in ARMS:
    r=lookup[arm,cid];raw=arc.pop(r['member']);need(len(raw)==r['bytes'] and digest(raw)==r['sha256'],'manifest payload bytes');payload[arm]=verify_payload(raw)
   for arm in ARMS[1:]:
    for k in ('coarse','S','delta','parent_index','token_index'):need(payload[arm][k].tobytes()==payload['N'][k].tobytes(),'five-arm fixed coarse bytes')
   old=verify_payload(history.pop(cid));coord=coordinate_identity(payload['N'],old)
   hscore=score_one(core,metric,old,ref,a2,gt,c['normalization']);calls+=1
   olderr=metric_identity(hscore,old_scores[cid],False)
   nscore=score_one(core,metric,payload['N'],ref,a2,gt,c['normalization']);calls+=1
   replayerr=metric_identity(nscore,hscore,True)
   replay=dict(case_id=cid,source_id=c['source_id'],coordinate_identity=coord,historical_score_reproduction_errors=olderr,current_N_vs_historical_errors=replayerr,historical_scores=hscore,current_N_severe=nscore['severe_geometry'],historical_severe=hscore['severe_geometry'],status='IDENTITY_PASS')
   replays.append(replay);histlog.write(json.dumps(replay,allow_nan=False)+'\n');histlog.flush()
   for arm in ARMS:
    resource_check(start,q['limits'],proc,result)
    value=nscore if arm=='N' else score_one(core,metric,payload[arm],ref,a2,gt,c['normalization'])
    if arm!='N':calls+=1
    need(value['coarse']==nscore['coarse'],'five-arm coarse scores identical')
    row=dict(arm=arm,fold='C',case_id=cid,source_id=c['source_id'],**value);scores.append(row);log.write(json.dumps(row,allow_nan=False)+'\n');log.flush()
 need(len(scores)==525 and len(replays)==105 and calls==630 and len(arc)==5 and not history,'exact model/replay call budget')
 save(result/'paired_summary.json',{a+'_minus_'+b:comparison(core,scores,q['source_ids'],indices,a,b) for a,b in PAIRS})
 save(result/'identity_summary.json',dict(status='ALL105_HISTORICAL_N_AND_FIVE_ARM_COARSE_IDENTITY_PASS',cases=105,historical_replays=105,original_training_to_inference_same_GPU_criterion_met=False,cross_device_deviation_accepted=True,coordinate_tolerances=TOL,all_severe_states_match=True,all_coarse_and_FC_input_byte_identity=True))
 with (result/'source_bootstrap_indices.npy').open('xb') as f:np.save(f,indices,allow_pickle=False)
 resource_check(start,q['limits'],proc,result)
 save(result/'completion.json',dict(status='SCORED_AWAITING_READ_ONLY_FREEZE',counts=COUNTS,request_sha256=q['_request_sha256'],seconds=time.monotonic()-start,formal_gate_executed=False,original_training_to_inference_same_GPU_criterion_met=False))
def main():
 p=argparse.ArgumentParser()
 for k in ('request','request-sha256','authorization','authorization-sha256'):p.add_argument('--'+k,required=True)
 a=p.parse_args();q=json.loads(exact(dict(path=a.request,bytes=Path(a.request).stat().st_size,sha256=a.request_sha256)));auth=json.loads(exact(dict(path=a.authorization,bytes=Path(a.authorization).stat().st_size,sha256=a.authorization_sha256)))
 authorize(q,a.request_sha256,auth)
 need(Path(__file__).resolve()==Path(q['entry']['path']) and Path(sys.executable).resolve()==Path(q['interpreter']['path']) and sys.flags.isolated and sys.dont_write_bytecode,'isolated bound CPU runtime')
 exact(q['entry']);exact(q['interpreter']);out=Path(q['output']);need(out.is_absolute() and out.resolve()==out and out.parent.is_dir() and not os.path.lexists(out),'fresh output');out.mkdir();q['_request_sha256']=a.request_sha256
 try:score(q,out)
 except BaseException as error:save(out/'failure.json',dict(status='FAILED_STOP_NO_RETRY',error=repr(error)));raise
if __name__=='__main__':main()
