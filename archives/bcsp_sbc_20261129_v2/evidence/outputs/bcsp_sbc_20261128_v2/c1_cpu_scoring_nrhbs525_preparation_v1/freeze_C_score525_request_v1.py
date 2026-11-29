"""Bounded local P3 review and final request freeze. Never scores real predictions."""
from pathlib import Path
import ast,hashlib,importlib.util,json,sys

D=Path(__file__).resolve().parent
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def put(p,v):
 with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
q=json.loads((D/'SBC_CPU_scoring_request_fixture_v1.json').read_bytes());entry=D/'sbc_C_score525_v1.py';test=D/'verify_C_score525_CPU_v1.py';cpu=D/'cpu_validation_v1/CPU_validation_receipt_v1.json';c=json.loads(cpu.read_bytes())
assert c['status']=='SBC_SCORE525_TARGETED_CPU_VALIDATION_PASS' and c['passed']==27 and all(r['status']=='PASS' for r in c['checks'])
assert c['entry']==rec(entry) and c['test']==rec(test) and c['real_prediction_distance_scores']==c['real_historical_distance_scores']==0 and not c['torch_imported']
assert q['scorer']['sha256']=='c174aeac1ac58558b2cb00395e96a9d2b36d19d417a2dff5d40a7b18ff9625c6'
assert q['metrics']['sha256']=='af938519125b25b6d22d862dd4967dabef3be6d97d38e60eb9995ee7e9ce9766'
for k in ('scorer','metrics','interpreter'):assert rec(q[k]['path'])==q[k]
assert str(Path(sys.executable).resolve())==q['interpreter']['path']
tree=ast.parse(entry.read_bytes());compile(entry.read_bytes(),str(entry),'exec');compile(test.read_bytes(),str(test),'exec')
imports=[n for n in ast.walk(tree) if isinstance(n,(ast.Import,ast.ImportFrom))]
assert not any('torch' in ast.unparse(n) or 'subprocess' in ast.unparse(n) for n in imports)
attrs=[n.func.attr for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)]
assert not set(attrs)&{'forward','backward','step','train','extractall','extract'}
functions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
assert 'core.score_prediction' in ast.unparse(functions['score_one']) and 'core.summarize' in ast.unparse(functions['comparison'])
assert 'metric.nearest' in ast.unparse(functions['score_one']) and 'captured' in ast.unparse(functions['score_one'])
assert '630' in ast.unparse(functions['score']) and 'metric_identity' in ast.unparse(functions['score'])
assert not Path(q['output']).exists()
review=dict(status='SBC_SCORE525_LIMITED_P3_REVIEW_PASS',review_type='Bounded local source/contract review; not external peer review',entry=rec(entry),test=rec(test),CPU=rec(cpu),original_scorer=q['scorer'],original_metrics=q['metrics'],protocol=q['protocol'],
 checks=['27 targeted artificial CPU contracts passed; no real-case geometry scores or historical coordinate comparisons','Original score_prediction and summarize bodies and NN/weighted surface metrics reused by frozen hashes; only wrapper endpoints appended','Five true arm IDs, 105 same cases, 21 sources, seven fixed left-minus-right comparisons','One PCG64 seed2026112811 matrix, 2000 source replicates, strict-improvement counts, percentile CI, source LOO; no patient-level independence claim','Exact 525 formal model rows /1050 model stage values plus105 historical-N identity rows;630 score_prediction calls explicitly budgeted','Historical A checkpoint/inputs/references and audited archive/score bindings; normalized coordinates, same-kernel scores and severe state checked before any final summaries','Five-arm coarse/S/delta/indices and FC input bytes fixed; source input frame and all payload hashes enforced','E/J Cover@0.5/1/3 reuse original A1 distances; original E/J Cover@2, P95, reverse_A2, far20, CD and severe outputs unchanged','Historical/current numeric gates frozen at1e-6 normalized,1e-4mm,1e-4pp; no tolerance selection from outcomes','No model/checkpoint loading, GPU/network execution, extraction, point filtering, registration or gate decision','Actual main exact authorization, fresh output, no overwrite, resource stop and failure evidence exercised artificially','C-specific fold,seed2101,manifest names and historical C request/audit are bound; unchanged scoring kernels and all27 targeted contracts passed; the historical D implementation remains unchanged'],
 counts=q['counts'],bootstrap=q['bootstrap'],limits=q['limits'],cross_device_limitation_retained=True,original_training_to_inference_same_GPU_criterion_met=False,new_device_preflight_claimed=False,
 limitations=c['limitations']+['Historical replay identity and five-arm scientific outcomes remain untested until the separately authorized real CPU run','P3 does not execute G0-G8; potential historical-vs-current identity effects on later gates must be assessed during formal decision, without changing thresholds','Total 105 historical identity rows are additional CPU verification work, not formal candidate rows or new independent cases'])
p3=D/'SBC_CPU_scoring_P3_review_v1.json';put(p3,review)
q.update(CPU_validation=rec(cpu),P3_review=rec(p3),asset_preparation=rec(D/'scoring_asset_preparation_receipt_v1.json'))
q['execution_policy']='Separately authorize this final full SHA256. Recheck exact interpreter, source/dependency/archive/audit/reference/point/historical bytes and fresh outputs. Run once on local CPU, fail closed, no automatic retry. No model forwards, scoring selection, gate decision or follow-on experiment.'
final=D/'SBC_NRHBS_C_CPU_scoring_execution_request_v1.json';put(final,q);r=rec(final)
s=importlib.util.spec_from_file_location('sbc_score_final',entry);w=importlib.util.module_from_spec(s);s.loader.exec_module(w)
auth=dict(schema='bcsp-development-authorization-v1',request_sha256=r['sha256'],explicit_user_authorization=True,user_authorization_text='Artificial serialized final-request validation only '+r['sha256'])
w.authorize(json.loads(final.read_bytes()),r['sha256'],auth)
with Path(str(final)+'.sha256').open('x',encoding='ascii') as f:f.write(r['sha256']+'  '+final.name+'\n')
receipt=dict(status='SBC_CPU_SCORING_FINAL_PENDING_REQUEST_FROZEN',request=r,P3=rec(p3),CPU=rec(cpu),counts=q['counts'],bootstrap=q['bootstrap'],comparisons=q['comparisons'],limits=q['limits'],serialized_final_authorize_CPU_pass=True,execution_authorized=False,live_authorization_materialized=False,real_prediction_distance_scores=0,real_historical_distance_scores=0,new_forward_calls=0,server_operations=0)
put(D/'final_request_freeze_receipt_v1.json',receipt)
put(D/'final_preparation_evidence_sha256_index_v1.json',{p.name:rec(p) for p in sorted(D.iterdir()) if p.is_file()})
print(json.dumps(receipt,ensure_ascii=True))
