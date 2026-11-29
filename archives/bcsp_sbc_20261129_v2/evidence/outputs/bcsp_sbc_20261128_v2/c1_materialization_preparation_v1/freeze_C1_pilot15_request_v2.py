"""Freeze bounded P3 revision and a fresh pending request. Local-only, no execution."""
from pathlib import Path,PurePosixPath
import ast,copy,datetime,difflib,hashlib,json
D=Path(__file__).resolve().parent;O=D/'cache_readback_request_v2'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def exact(r):assert rec(Path(r['path']))==r
def put(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 oldq=D/'SBC_C1_pilot15_execution_request_vtsubp_v1.json';assert rec(oldq)['sha256']=='08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375'
 q=load(oldq);original=copy.deepcopy(q)
 old=D/'sbc_C_pilot15_entry_v1.py';new=D/'sbc_C_pilot15_entry_v2.py'
 src=old.read_text(encoding='utf-8');fixed=new.read_text(encoding='utf-8');added="    read|={out/(row['case_id']+'.npz') for row in q['cases']}\n"
 assert fixed.replace(added,'')==src and fixed.count(added)==1
 ast.parse(fixed)
 cpu_path=D/'cache_readback_CPU_validation_v2/CPU_receipt_v2.json';cpu=load(cpu_path)
 assert cpu['status']=='EXACT_CACHE_READBACK_CPU_REGRESSION_PASS' and cpu['new_entry']==rec(new) and cpu['old_entry']==rec(old)
 for k in ('test','child','new_entry','old_entry'):exact(cpu[k])
 assert len(cpu['checks'])==2 and all(r['status']=='PASS' for r in cpu['checks'])
 failed_path=D/'failed_pilot_freeze_audit_v1/failed_pilot_freeze_receipt_v1.json';failed=load(failed_path)
 assert failed['status']=='FORMAL_READONLY_FAILED_PILOT_FREEZE_AUDIT_PASS' and failed['saved_cache_files']==1 and failed['completed_case_records']==0
 for folder in ('failed_pilot_freeze_audit_v1','post_installation_freeze_audit_v1'):
  for r in load(D/folder/'evidence_sha256_index_v1.json')['files']:exact(r)
 oldp3=D/'C1_pilot15_final_P3_review_v1.json';p3=load(oldp3)
 for k in ('local_P3','label_readback','current_readiness'):exact(p3[k])
 for r in p3['source_bindings'].values():exact(r)
 O.mkdir(exist_ok=False)
 (O/'worker_diff_v1_to_v2.patch').write_text(''.join(difflib.unified_diff(src.splitlines(True),fixed.splitlines(True),fromfile=old.name,tofile=new.name)),encoding='utf-8')
 review=dict(status='C1_PILOT15_CACHE_READBACK_REVISION_P3_PASS_PENDING_FRESH_READINESS_INSTALL_AND_EXECUTION',review_type='Bounded local source and evidence review; not independent external review',prior_P3=rec(oldp3),failed_freeze_audit=rec(failed_path),CPU_regression=rec(cpu_path),new_worker=rec(new),checks=[
  'Exactly one line added to payload read allowlist; only output/<fixed case_id>.npz reads added.',
  'Original non-symlink checks, frozen input allowlist and output-only write guard remain byte-identical.',
  'Real Python audit-hook subprocess reproduces old rejection and verifies new hash/archive readback plus denial of unlisted output, foreign data, traversal and outside writes.',
  'Model, native observer, constructor, checkpoint, 15 cases, ordered labels, seeds, loss-free 15/15 contract and support thresholds remain unchanged.',
  'Prior artificial run test disabled the data audit hook; prior main test replaced run with a sentinel. Those checks did not exercise this failed readback and are not represented as sufficient evidence.',
  'Failed v1 request/control/output/cache remain untouched; no cached case is reused or counted as an admitted result.',
  'New worker/request use a new installation root; unchanged constructor/scope/15 labels are exact hash-bound reuse assets.',
  'New request/control/output paths are distinct from the failed attempt; existence and resource checks remain required before installation and execution.'
 ],limitations=['CPU regression is artificial stdlib I/O, not a successful real Mamba/CUDA collection or E/J support gate.', 'Final state/RNG equality was not reached in v1; remains unknown.','No new remote readiness check performed for v2; device identity and target absence are pending revalidation.','Historical C mother GPU differs from current collection device; original same-device condition is not retroactively met.'],prior_attempt_recorded_dispatches=failed['logged_call_start_counts'],proposed_new_attempt_counts=q['counts'],lifecycle_planned_dispatch_total=dict(full_forward=16,cache_FC_replay=16,loss=0,backward=0,optimizer_step=0),remote_writes=0,model_calls=0,execution_authorized=False)
 review_path=O/'C1_pilot15_cache_readback_P3_review_v2.json';put(review_path,review)
 oldroot=q['install_root'];oldout=q['output']
 root=str(PurePosixPath(oldroot).with_name('bcsp_sbc_C1_pilot15_20261129_v2'));out=str(PurePosixPath(oldout).with_name('SBC_C1_pilot15_vtsubp_v2'))
 q['install_root']=root;q['output']=out
 qp=O/'SBC_C1_pilot15_execution_request_vtsubp_v2.json'
 q['control_paths']=[root+'/'+qp.name,root+'/C1_pilot15_authorization_v2.json',root+'/C1_pilot15_runtime_v2.json']
 q['bindings']['worker']=dict(path=root+'/'+new.name,bytes=rec(new)['bytes'],sha256=rec(new)['sha256'])
 for k,v in q['parent']['environment'].items():
  if isinstance(v,str):q['parent']['environment'][k]=v.replace(oldout,out)
 reused={r['path']:r for r in q['reused_assets']}
 for r in [q['bindings']['prefix'],q['bindings']['scope']]+[r['labels'] for r in q['cases']]:
  if r['path'] in reused:assert reused[r['path']]==r
  reused[r['path']]=r
 q['reused_assets']=list(reused.values());assert len(q['reused_assets'])==92
 q['evidence']['cache_readback_P3_v2']=rec(review_path);q['evidence']['cache_readback_CPU_v2']=rec(cpu_path);q['evidence']['prior_failed_freeze']=rec(failed_path)
 q['qualification']='Bounded exact-cache readback fix and real audit-hook CPU regression pass; real C collection, replay equality, support and final state/RNG equality remain unproven.'
 q['execution_policy']='Fresh full-SHA256 authorization required; revalidate device/assets/resources/targets, no-overwrite installation and formal installation audit. One new complete15+15 zero-update attempt; fail-stop, no automatic retry/resume. Failed v1 evidence is retained and not reused. No remainder300, training, score or BNCal.'
 q['retry_provenance']=dict(previous_request=rec(oldq),failed_freeze=rec(failed_path),previous_logged_dispatch_counts=failed['logged_call_start_counts'],failed_cache_reuse=False,new_independent_attempt=True,automatic_retry=False)
 assert q['counts']==original['counts'] and q['cases']==original['cases'] and q['checkpoint']==original['checkpoint']
 for k in ('identity','resources','support_gate','mother_full_state_map_sha256','deadline_UTC','mother_seed','head_seed','refinement_seed','boundary'):assert q[k]==original[k]
 for k in q['bindings']:
  if k!='worker':assert q['bindings'][k]==original['bindings'][k]
 assert root!=oldroot and out!=oldout and not set(q['control_paths'])&set(original['control_paths'])
 assert not q['execution_authorized'] and not q['training_authorized'] and not q['remaining300_authorized']
 put(qp,q);r=rec(qp)
 with Path(str(qp)+'.sha256').open('x',encoding='ascii') as f:f.write(r['sha256']+'  '+qp.name+'\n')
 put(O/'pending_installation_payload_sources_v2.json',dict(status='PLAN_ONLY_NOT_TRANSPORT_OR_INSTALLATION_MAPPING',new_files=[dict(local=rec(new),target=q['bindings']['worker']['path']),dict(local=r,target=q['control_paths'][0])],new_directories=[root],reused_assets=q['reused_assets'],fresh_server_readiness_required=True,installation_authorized=False,execution_authorized=False))
 receipt=dict(status='C1_PILOT15_V2_PENDING_REQUEST_FROZEN',request=r,P3=rec(review_path),new_files=2,new_directories=1,reused_assets=92,counts=q['counts'],output=out,control_paths=q['control_paths'],prior_failure_preserved=True,readiness='Pending fresh server identity/assets/resources/target-absence check',transport_created=False,installation_authorized=False,execution_authorized=False,server_writes=0,model_calls=0)
 put(O/'request_freeze_receipt_v2.json',receipt)
 put(O/'evidence_sha256_index_v2.json',dict(files=[rec(p) for p in sorted(O.iterdir()) if p.is_file()],self_included=False))
 for r in load(O/'evidence_sha256_index_v2.json')['files']:exact(r)
 print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
