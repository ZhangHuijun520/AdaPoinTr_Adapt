"""Report QA only: rehash evidence and verify rendered table values, no scoring."""
from pathlib import Path
import hashlib,json,re
E=Path(__file__).resolve().parent;B=E.parent

def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(p):return json.loads(Path(p).read_bytes())
def main():
 index=load(E/'report_evidence_sha256_index_v1.json');R=Path(index['report']['path']);s=R.read_text(encoding='utf-8');assert rec(R)==index['report']
 for r in index['sources']+[index['full_precision_appendix']]:assert rec(r['path'])==r
 assert s.count('\n# ')==0 and s.startswith('# ') and s.count('```')%2==0 and chr(65533) not in s
 cites=set(re.findall(r'\[\^([^]]+)\]',s));defs=set(re.findall(r'^\[\^([^]]+)\]:',s,re.M));assert cites==defs
 for f,d in [('D','cpu_scoring_nrhbs525_preparation_v1'),('C','c1_cpu_scoring_nrhbs525_preparation_v1')]:
  summary=load(B/d/'cpu_scored_once_v1/paired_summary.json')
  for name,row in summary.items():
   for k in ['E_P95_mm','J_P95_mm','E_Cover_at_2','J_Cover_at_2','CD_L1_mm','reverse_A2_P95_mm','far20']:
    assert f"{row['summary']['metrics']['dense'][k]['delta_A_minus_B']:.6f}" in s,(f,name,k)
  for a in ['N','R','H','B','S']:
   m=summary['S_minus_'+('N' if a=='S' else a)]['summary']['metrics']['dense']
   for k in ['E_P95_mm','J_P95_mm','E_Cover_at_2','J_Cover_at_2','CD_L1_mm','reverse_A2_P95_mm','far20']:
    assert f"{m[k]['arm_mean']['A' if a=='S' else 'B']:.6f}" in s,(f,a,k)
 c=load(B/'c1_cpu_scoring_nrhbs525_preparation_v1/C1_preregistered_decision_v1/SBC_C1_preregistered_gate_decision_v1.json');assert c['status']=='C1_FAIL_STOP' and len(c['failed_geometric_criteria'])==5
 for r in c['failed_geometric_criteria']:assert f"{r['actual']:.9f}" in s
 for a in index['sources']:
  if Path(a['path']).name=='formal_post_training_freeze_receipt_v1.json':assert load(a['path'])['measured_final_checkpoint']['sha256'] in s
 assert len([a for a in index['sources'] if Path(a['path']).name=='formal_post_training_freeze_receipt_v1.json'])==8
 out=dict(status='SBC_FULL_REPORT_SOURCE_AND_NUMERICAL_QA_PASS',report=rec(R),source_files_rehashed=len(index['sources']),all_two_fold_seven_comparison_main_metric_table_values_verified=True,all_five_arm_absolute_metric_values_verified=True,eight_checkpoint_hashes_verified=True,five_failed_atomic_criteria_verified=True,all_footnotes_resolved=True,utf8_no_replacement=True,scientific_decision_unchanged=True,new_model_calls=0,new_training=0,new_distance_scores=0,qa_script=rec(Path(__file__)))
 with (E/'report_quality_review_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2,ensure_ascii=False)
 print(json.dumps(out,ensure_ascii=True))
if __name__=='__main__':main()
