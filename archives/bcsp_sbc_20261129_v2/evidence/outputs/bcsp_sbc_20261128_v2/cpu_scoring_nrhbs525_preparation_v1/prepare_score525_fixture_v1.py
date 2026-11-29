"""Freeze pending local CPU fixture, no scoring."""
from pathlib import Path
import hashlib,json,sys
import numpy,scipy
D=Path(__file__).resolve().parent;P=D.parents[2]
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
c=json.loads((D/'SBC_NRHBS_D_CPU_scoring_scope_preparation_v1.json').read_bytes())
h=c['historical_N'];scope=json.loads(Path(c['prediction_scope']['path']).read_bytes())
q=dict(schema='bcsp-sbc-nrhbs-cpu-score-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,device='CPU',
 arms=c['arms'],counts=dict(model_rows=525,stage_values=1050,historical_identity_replay_rows=105,total_score_prediction_calls=630,case_pairs=105,sources=21,comparisons=7,bootstrap_replicates=2000),
 comparisons=c['primary_comparisons']+c['descriptive_comparisons'],bootstrap={k:c['bootstrap'][k] for k in ('generator','seed','replicates','source_count')},
 identity_tolerances=dict(normalized_coordinate_max_abs=1e-6,distance_mm_abs_max=1e-4,coverage_far20_pp_abs_max=1e-4),
 entry=rec(D/'sbc_score525_v1.py'),interpreter=rec(sys.executable),numeric_versions=[numpy.__version__,scipy.__version__],runtime_versions=[sys.version.split()[0],numpy.__version__,scipy.__version__],
 checkpoint_hashes={a:r['sha256'] for a,r in scope['checkpoints'].items()},historical_prediction_audit=h['prediction_audit'],historical_archive=h['archive'],historical_scoring_request=h['scoring_request'],
 historical_scores=next(r for r in h['scored_evidence'] if Path(r['path']).name=='model_scores.jsonl'),historical_score_audit=rec(P/'outputs/bcsp_oasg_20261124_v1/seed2_cpu_scoring_v1/seed2_BA_D_formal_post_score_freeze_receipt_v1.json'),
 limits=c['proposed_limits'],output=str((D/'cpu_scored_once_v1').resolve()),single_attempt=True,automatic_retry=False,formal_gate_executed_here=False,
 endpoint_policy=c['score_contract'],primary_comparisons=c['primary_comparisons'],descriptive_comparisons=c['descriptive_comparisons'],
 cross_device_limitation_retained=True,original_training_to_inference_same_GPU_criterion_met=False,
 resource_budget_disclosure='630 calls to original score_prediction: 525 formal model rows (1050 model stage values) plus 105 historical-N replay rows for identity only. No GPU/model/checkpoint calls; no gate decision.',
 expected_outputs=['model_scores.jsonl','historical_identity_replay.jsonl','paired_summary.json','identity_summary.json','source_bootstrap_indices.npy','completion.json'])
for k in ('prediction_request_sha256','prediction_scope','prediction_freeze','local_download_verification','archive','member_listing','archive_checksum','listing_checksum','case_ids','source_ids','protocol','case_index','scorer','metrics'):q[k]=c[k]
assert q['numeric_versions']==['1.26.4','1.13.1']
for r in q.values():
 if isinstance(r,dict) and {'path','bytes','sha256'}<=r.keys():assert rec(r['path'])==r
assert not Path(q['output']).exists()
with (D/'SBC_CPU_scoring_request_fixture_v1.json').open('x',encoding='utf-8') as f:json.dump(q,f,ensure_ascii=False,indent=2)
print('PENDING_FIXTURE_FROZEN_NO_SCORING')
