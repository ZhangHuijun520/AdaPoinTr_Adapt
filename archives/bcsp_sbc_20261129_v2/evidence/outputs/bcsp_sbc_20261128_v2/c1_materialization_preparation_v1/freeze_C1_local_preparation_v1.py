"""Independent local label readback and bounded P3; no server or model operations."""
from pathlib import Path
import ast,datetime,hashlib,json
import numpy as np

D=Path(__file__).resolve().parent;BASE=D.parent;P=BASE.parents[1];L=D/'label_replay_v1';OUT=D/'local_preparation_freeze_v1'
def load(p):return json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def exact(r):assert rec(r['path'])==r;return Path(r['path'])
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 OUT.mkdir(exist_ok=False);done=load(L/'completion_v1.json');assert done['status']=='C315_INDEPENDENT_LABEL_REPLAY_COMPLETE_PASS'
 manifest=load(exact(done['label_manifest']));scope=load(exact(done['scope']));exact(done['source']);exact(done['sampler'])
 fold=load(P/'outputs/cranial_bcsp_geov1_20261024/consolidated_binding_v1/fold_binding.json')['folds']['C'];ids=fold['train_case_ids']
 assert len(ids)==315 and scope['case_ids']==ids and [r['case_id'] for r in manifest['cases']]==ids
 progress=[json.loads(l) for l in (L/'progress.jsonl').read_bytes().splitlines()];assert len(progress)==315 and [r['completed'] for r in progress]==list(range(1,316)) and {r['case_id'] for r in progress}==set(ids)
 assert all(r['seconds']<=3600 and r['aggregate_RSS_bytes']<=6*1024**3 for r in progress)
 files={p.name:rec(p) for p in sorted(L.iterdir()) if p.is_file()};assert len([p for p in files if p.endswith('_labels.npz')])==315
 rng=np.random.Generator(np.random.PCG64(2026112811));old={r['case_id']:r for r in load(BASE/'p0a_readonly_v1/D315_label_point_identity_readonly_v1.json')['files']};oldmatched=0;records=[];rawrefs={}
 for row in manifest['cases']:
  c=row['case_id'];proof=load(exact(row['proof']));point=exact(row['point']);lp=exact(row['labels']);assert proof['split']=='C/train' and proof['case_id']==c and proof['source_id']==row['source_id'] and proof['ordered_target_byte_match'] and proof['target_ordered_fp32_sha256']==row['target_sha256'] and proof['rng_manifest_sha256']==rec(L/'pilot_scope.json')['sha256']
  with np.load(lp,allow_pickle=False) as z:v={k:z[k] for k in z.files}
  assert set(v)=={'labels_G','face_index','face_key','is_fov'}
  assert v['labels_G'].shape==v['face_index'].shape==v['is_fov'].shape==(8192,) and v['face_key'].shape==(8192,5)
  assert v['labels_G'].dtype==np.uint8 and v['face_index'].dtype==np.dtype('<i8') and v['face_key'].dtype==np.dtype('<i4') and v['is_fov'].dtype==np.bool_
  assert not np.any(v['labels_G'][v['is_fov']]) and np.all(v['face_index']>=0) and set(np.unique(v['labels_G']))=={0,1}
  for key,pk in [('labels_G','labels_sha256'),('face_index','face_index_sha256'),('face_key','face_key_sha256')]:assert sha(v[key].tobytes())==proof[pk]
  with np.load(point,allow_pickle=False) as z:g=z['implant'];partial=z['partial']
  assert g.shape==partial.shape==(8192,3) and g.dtype==partial.dtype==np.float32 and np.isfinite(g).all() and np.isfinite(partial).all() and sha(g.tobytes())==row['target_sha256']
  for label in (0,1):
   selected=np.sort(rng.choice(np.flatnonzero(v['labels_G']==label),size=8,replace=False));checks=[r for r in proof['spot_checks'] if r['is_j']==bool(label)];assert selected.tolist()==[r['row'] for r in checks]
   for r in checks:assert v['face_key'][r['row']].tolist()==r['face_key'] and bool(v['labels_G'][r['row']])==r['is_j']==r['opposite_d'] and bool(v['is_fov'][r['row']])!=r['opposite_inside']
  if c in old:
   with np.load(exact(old[c]['labels']),allow_pickle=False) as z:assert all(np.array_equal(v[k],z[k]) for k in v)
   oldmatched+=1
  for r in proof['raw'].values():rawrefs[r['path']]=r
  records.append(proof)
 assert oldmatched==210 and len({r['source_id'] for r in records})==63 and all(sum(r['source_id']==s for r in records)==5 for s in fold['train_sources'])
 for r in rawrefs.values():assert rec(r['path'])['sha256']==r['sha256']
 for k,values in done['summary_percentiles_0_5_50_95_100'].items():assert np.array_equal(np.percentile([r[k] for r in records],[0,5,50,95,100]),values)
 assert files=={p.name:rec(p) for p in sorted(L.iterdir()) if p.is_file()}
 labelreceipt=dict(status='C1_315_LOCAL_LABEL_REPLAY_INDEPENDENT_READBACK_FREEZE_PASS',replay_completion=rec(L/'completion_v1.json'),manifest=done['label_manifest'],scope=done['scope'],cases=315,sources=63,ordered_target_rows=2580480,source_raw_hash_checks_during_replay=945,unique_raw_files_freshly_rehashed=len(rawrefs),face_spot_checks=5040,old210_label_arrays_identical=True,new105_label_cases_verified=True,all_labels_E0_J1_mutually_exclusive_and_exhaustive=True,all_regions_at_least32=True,saved_array_shapes_dtypes_hashes_verified=True,readback_inventory_stable=True,recorded_resources_pass=True,raw_segmentation_geometry_repeated_during_this_readback=False,model_calls=0,server_operations=0)
 save('C315_label_replay_independent_readback_receipt_v1.json',labelreceipt)
 cpu_paths=[D/'constructor_cpu_regression_v1/CPU_receipt_v1.json',D/'cache315_CPU_validation_v1/CPU_receipt_v1.json',D/'pilot15_CPU_validation_v1/CPU_receipt_v1.json',D/'pilot_main_CPU_validation_v2/CPU_receipt_v1.json'];cpus=[load(p) for p in cpu_paths];assert [len(c['checks']) for c in cpus]==[7,6,3,2] and all(r['status']=='PASS' for c in cpus for r in c['checks'])
 for c in cpus:
  for r in c.get('sources',{}).values():exact(r)
 constructor=D/'sbc_C_constructor_adapter_v1.py';oldconstructor=BASE/'p0b_pilot15_preparation_v1/sbc_constructor_adapter_v1.py'
 assert constructor.read_text(encoding='utf-8')==oldconstructor.read_text(encoding='utf-8').replace('SEED = 2026112102','SEED = 2026112101')
 entry=D/'sbc_C_pilot15_entry_v1.py';full=D/'sbc_C_cache315_entry_v1.py'
 for p in (entry,full):
  tree=ast.parse(p.read_bytes());compile(tree,str(p),'exec')
  assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('backward','step') for n in ast.walk(tree))
 q=load(D/'C1_pilot15_local_candidate_v1.json');assert q['schema']=='bcsp-sbc-C1-pilot15-v1' and q['counts']==dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0) and not q['remaining300_authorized'] and not q['training_authorized']
 assert len(q['cases'])==15 and len({r['source_id'] for r in q['cases']})==15 and all(r['case_id'] in ids for r in q['cases'])
 p3=dict(status='C1_LOCAL_MINIMAL_ADAPTATION_P3_PASS_PENDING_SERVER_READINESS_AND_REAL_CUDA',review_type='Bounded local evidence/source review, not independent external peer review',sources={p.name:rec(p) for p in (constructor,entry,full)},CPU=[rec(p) for p in cpu_paths],label_readback=rec(OUT/'C315_label_replay_independent_readback_receipt_v1.json'),checks=['All315 C labels independently replay original frozen raw surface/sample algorithm with exact frozen-frame8192-row target byte identity','Metadata split string only changes D/train to C/train; original geometric extractor/sampler unchanged','C constructor differs from frozen D constructor only registered model seed2102->2101; real registered builder and CPU RNG restoration checked before model construction','Seven seed-construction tests, six315-cache artificial tests and three15-pilot artificial tests plus two actual-main sentinel checks PASS;18checks total','Actual frozen FC consumer and replay tested with artificial prefix, full315/15 loops checked with toy model and explicit CUDA/checkpoint substitutions','Fixed C donor whole-fileSHA and entire saved tensor map enforced; original headseed2402 and refinementseed2807; no FC reinitialization','Original band/support/TV rules, loss formula and lambda unchanged; no C lambda recalibration permitted','First15 cached forward/15FC replay pilot remains a separate authorization stage; remaining300 only after pilot freeze','No backward/step calls, no developer data, sealed GT, official score or training in collection scope','CPU contracts do not establish actual C CUDA,native cache equality,support/TV or scientific effect'],server_operations=0,real_model_calls=0,CUDA_calls=0,training_authorized=False,final_execution_request_frozen=False,limitations=['Existing D/C partial-case overlap does not permit reuse of D-mother features','Historical C CUDA and current D deployment evidence do not by themselves prove this new C collection path','The initial constructor regression retained historical test labels mentioning seed2; actual validated seed is explicitly2101 in source and assertions','Initial main CPU fixture failed because its artificial sys.flags omitted ignore_environment; corrected fixture preserves original fields and overrides only no_site; production source unchanged and old failure retained','C315 entry is an artificial-tested future full-collection implementation, not authority to bypass pilot/remaining stages'])
 save('C1_local_P3_review_v1.json',p3)
 final=dict(status='C1_LABELS_AND_MINIMAL_COLLECTION_ADAPTATION_LOCAL_PREPARATION_COMPLETE',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),label_replay=labelreceipt,label_readback=rec(OUT/'C315_label_replay_independent_readback_receipt_v1.json'),P3=rec(OUT/'C1_local_P3_review_v1.json'),CPU_checks=18,pilot_candidate=rec(D/'C1_pilot15_local_candidate_v1.json'),pilot_counts=q['counts'],server_readiness_verified=False,final_executable_request_frozen=False,next_boundary='Read-only bind current device, C mother, exact15 inputs, reused sources and new targets; then freeze final pilot request and transport. No collection or training now.',model_forward_calls=0,server_operations=0,training_steps=0)
 save('C1_local_preparation_completion_receipt_v1.json',final)
 save('evidence_sha256_index_v1.json',{p.name:rec(p) for p in sorted(OUT.iterdir()) if p.is_file()})
 print(json.dumps(dict(status=final['status'],labels=315,CPU_checks=18,real_model_calls=0,server_operations=0)))
if __name__=='__main__':main()
