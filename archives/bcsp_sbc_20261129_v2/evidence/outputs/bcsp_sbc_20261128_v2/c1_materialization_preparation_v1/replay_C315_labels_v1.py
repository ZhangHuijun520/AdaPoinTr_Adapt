"""C315 independent label replay using frozen EJTC geometry/replay code, metadata-only C tag."""
from concurrent.futures import ProcessPoolExecutor,FIRST_COMPLETED,wait
from pathlib import Path
import ast,datetime,hashlib,importlib.util,inspect,json,sys,time,traceback
import numpy as np
import psutil

D=Path(__file__).resolve().parent;BASE=D.parent;P=BASE.parents[1];OUT=D/'label_replay_v1'
OLD=P/'outputs/bcsp_ejtc_20261127_v2/replay_g_pilot15_v1.py'
FOLD=P/'outputs/cranial_bcsp_geov1_20261024/consolidated_binding_v1/fold_binding.json'
MANIFEST=P/'outputs/cranial_bcsp_geov1_20261024/real_data_qc_v1/manifest_8192.jsonl'
SAMPLER=P/'outputs/cranial_bcsp_geov1_20261024/real_data_qc_v1.py'
WORKERS=3
worker_pilot=None;worker_sampler=None
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def rec(p):return dict(path=str(Path(p).resolve()),bytes=Path(p).stat().st_size,sha256=sha(p))
def load(p):return json.loads(Path(p).read_bytes())
def save(p,v):
 with Path(p).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def bind():
 pilot=module('C1_frozen_label_algorithm',OLD)
 for p,h in pilot.EXPECTED.items():assert sha(p)==h
 pilot.OUT=OUT
 tree=ast.parse(inspect.getsource(pilot.replay));nodes=[n for n in ast.walk(tree) if isinstance(n,ast.Constant) and n.value=='D/train'];assert len(nodes)==1;nodes[0].value='C/train'
 # Exactly one provenance string changes; sampling/geometry/normalization code is identical.
 ast.fix_missing_locations(tree);exec(compile(tree,str(OLD),'exec'),pilot.__dict__)
 sampler=module('C1_frozen_surface_sampler',SAMPLER)
 return pilot,sampler
def initialize():
 global worker_pilot,worker_sampler
 worker_pilot,worker_sampler=bind()
def work(row,state):
 rng=np.random.Generator(np.random.PCG64());rng.bit_generator.state=state;worker_sampler.CASE_START=time.monotonic()
 record=worker_pilot.replay(worker_sampler,row,rng)
 assert record['split']=='C/train'
 return record,worker_sampler.PEAK_RSS
def main():
 assert sys.argv[1:]==['--run-once'];OUT.mkdir(exist_ok=False)
 f=load(FOLD)['folds']['C'];ids=f['train_case_ids'];assert len(ids)==len(set(ids))==315 and len(f['train_sources'])==63 and not set(ids)&set(f['dev_case_ids'])
 allrows={r['case_id']:r for r in map(json.loads,MANIFEST.read_bytes().splitlines())};rows={c:allrows[c] for c in ids}
 scope=dict(status='C315_RAW_REPLAY_SCOPE_FROZEN_BEFORE_EXECUTION',fold='C',split='train',case_ids=ids,source_ids=f['train_sources'],worker_limit=WORKERS,
   source=rec(OLD),sampler=rec(SAMPLER),manifest=rec(MANIFEST),fold_binding=rec(FOLD),entry=rec(Path(__file__)),
   protocol=rec(P/'outputs/BCSP-SBC_阶段隔离分区带域覆盖监督_正式实验计划_2026-11-28_v2.md'),
   metadata_only_adaptation="The only changed constant in frozen replay() is split D/train -> C/train; no geometry, sampling or validation change.",
   sampling=dict(seed=0,rng='numpy.default_rng/PCG64',rows=8192,frozen_center_scale_authoritative=True,ordered_FP32_target_byte_identity_required=True),
   spot_checks=dict(seed=2026112811,order='canonical C training IDs, E then J',samples_per_region=8),
   resources=dict(wall_seconds=3600,aggregate_RSS_bytes=6*1024**3,minimum_available_bytes=1024**3),CUDA_calls=0,model_forward_calls=0)
 save(OUT/'pilot_scope.json',scope)
 pilot,sampler=bind();toy=pilot.toys(sampler)
 rng=np.random.Generator(np.random.PCG64(2026112811));states={}
 for cid in ids:
  states[cid]=rng.bit_generator.state;hist=load(MANIFEST.parent/'cases'/f'{cid}.json')
  for key in ('G_native_sample_count','G_J_sample_count'):rng.choice(np.arange(hist[key]),size=8,replace=False)
 save(OUT/'frozen_spot_check_states_v1.json',states)
 save(OUT/'single_attempt_claim_v1.json',dict(scope_sha256=sha(OUT/'pilot_scope.json'),explicit_current_task_authorizes_local_label_replay=True,automatic_retry=False,new_GPU_calls=0))
 start=time.monotonic();completed={};pending=iter(ids);active={};last_print=0;peak=0;failure=None
 executor=ProcessPoolExecutor(max_workers=WORKERS,initializer=initialize)
 try:
  for _ in range(WORKERS):
   cid=next(pending);active[executor.submit(work,rows[cid],states[cid])]=cid
  while active:
   done,_=wait(active,timeout=5,return_when=FIRST_COMPLETED)
   process=psutil.Process();aggregate=process.memory_info().rss
   for child in process.children(recursive=True):
    try:aggregate+=child.memory_info().rss
    except psutil.NoSuchProcess:pass
   assert time.monotonic()-start<=scope['resources']['wall_seconds'] and aggregate<=scope['resources']['aggregate_RSS_bytes'] and psutil.virtual_memory().available>=scope['resources']['minimum_available_bytes'],'local label replay resource cap'
   for job in done:
    cid=active.pop(job);record,rss=job.result();completed[cid]=record;peak=max(peak,rss)
    with (OUT/'progress.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(dict(completed=len(completed),case_id=cid,seconds=time.monotonic()-start,aggregate_RSS_bytes=aggregate))+'\n')
   if len(completed)//15>last_print or (done and len(completed)==1):
    last_print=len(completed)//15;print(json.dumps(dict(status='C315_REPLAY_RUNNING',completed=len(completed),total=315,seconds=time.monotonic()-start,aggregate_RSS_bytes=aggregate)),flush=True)
   for _ in done:
    cid=next(pending,None)
    if cid is not None:active[executor.submit(work,rows[cid],states[cid])]=cid
  executor.shutdown(wait=True)
 except BaseException:
  failure=traceback.format_exc()
  for job in active:job.cancel()
  executor.shutdown(wait=True,cancel_futures=True)
  save(OUT/'failure_v1.json',dict(status='C315_LABEL_REPLAY_FAILED_STOP',completed=len(completed),completed_case_ids=sorted(completed),traceback=failure,automatic_retry=False,model_calls=0));raise
 assert set(completed)==set(ids)
 previous={r['case_id']:r for r in load(BASE/'p0a_readonly_v1/D315_label_point_identity_readonly_v1.json')['files']};entries=[];same_old=0;spot_rng=np.random.Generator(np.random.PCG64(2026112811));all_records=[]
 for cid in ids:
  row=rows[cid];r=load(OUT/(cid+'.json'));assert r==completed[cid] and r['split']=='C/train' and r['ordered_target_byte_match'] and r['source_point_sha256']==row['sha256'] and r['target_ordered_fp32_sha256']==row['target_array_sha256'] and r['raw']==row['raw'] and r['normalization']==row['normalization'] and r['rng_manifest_sha256']==sha(OUT/'pilot_scope.json')
  labelpath=OUT/(cid+'_labels.npz');assert r['sidecar_sha256']==sha(labelpath)
  with np.load(labelpath,allow_pickle=False) as z:arr={k:z[k] for k in z.files}
  assert set(arr)=={'labels_G','face_index','face_key','is_fov'} and arr['labels_G'].dtype==np.uint8 and arr['labels_G'].shape==arr['face_index'].shape==arr['is_fov'].shape==(8192,) and arr['face_key'].shape==(8192,5)
  assert int((arr['labels_G']==0).sum())==r['n_E']>=32 and int((arr['labels_G']==1).sum())==r['n_J']>=32 and not np.any(arr['labels_G'][arr['is_fov']])
  for k,n in [('labels_G','labels_sha256'),('face_index','face_index_sha256'),('face_key','face_key_sha256')]:assert hashlib.sha256(arr[k].tobytes()).hexdigest()==r[n]
  for label in (0,1):
   selected=np.sort(spot_rng.choice(np.flatnonzero(arr['labels_G']==label),size=8,replace=False));assert selected.tolist()==[c['row'] for c in r['spot_checks'] if c['is_j']==bool(label)]
  if cid in previous:
   with np.load(previous[cid]['labels']['path'],allow_pickle=False) as z:assert all(np.array_equal(arr[k],z[k]) for k in arr)
   same_old+=1
  entries.append(dict(case_id=cid,source_id=r['source_id'],point=rec(MANIFEST.parent/row['point_path']),labels=rec(labelpath),proof=rec(OUT/(cid+'.json')),target_sha256=row['target_array_sha256'],partial_sha256=None,labels_array_sha256=r['labels_sha256'],normalization=r['normalization'],n_E=r['n_E'],n_J=r['n_J']))
  all_records.append(r)
 assert same_old==210
 save(OUT/'C315_label_manifest_v1.json',dict(status='C315_INDEPENDENT_RAW_GEOMETRY_AND_ORDERED_LABEL_REPLAY_PASS',cases=entries,scope=rec(OUT/'pilot_scope.json'),source=rec(OLD),sampler=rec(SAMPLER),independent_replay_cases=315,verified_sources=63,ordered_target_rows=2580480,old210_label_arrays_identical=True))
 fields=['n_E','n_J','E_area_mm2','J_area_mm2','J_area_fraction','FOV_sample_count','world_roundtrip_max_mm','recomputed_frame_mismatched_rows']
 result=dict(status='C315_INDEPENDENT_LABEL_REPLAY_COMPLETE_PASS',cases=315,sources=63,target_rows=2580480,raw_hash_checks=945,spot_checks=5040,old_label_arrays_identical_cases=210,newly_verified_label_cases=105,counts_by_defect={defect:sum(cid.endswith('__'+defect) for cid in ids) for defect in pilot.CLASSES},summary_percentiles_0_5_50_95_100={k:np.percentile([r[k] for r in all_records],[0,5,50,95,100]).tolist() for k in fields},label_manifest=rec(OUT/'C315_label_manifest_v1.json'),seconds=time.monotonic()-start,max_observed_single_worker_RSS_bytes=peak,source=rec(OLD),sampler=rec(SAMPLER),scope=rec(OUT/'pilot_scope.json'),new_label_sidecars=315,CUDA_calls=0,model_forward_calls=0,training_steps=0)
 save(OUT/'completion_v1.json',result)
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
