"""Freeze final local pending request after targeted CPU contracts; no server calls."""
from pathlib import Path
import ast,hashlib,importlib.util,json,subprocess,sys
D=Path(__file__).resolve().parent;C=D.parent;P=C/'cache_readback_request_v2';A=P/'post_collection_freeze_audit_v2'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def put(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 cpu=load(D/'CPU_validation_v2/receipt_v1.json');assert len(cpu['checks'])==6 and all(r['status']=='PASS' for r in cpu['checks']) and not cpu['CUDA_initialized']
 worker=D/'sbc_C_remaining300_entry_v1.py';q=load(D/'local_request_draft_v1.json');assert (rec(worker)['bytes'],rec(worker)['sha256'])==(q['bindings']['worker']['bytes'],q['bindings']['worker']['sha256'])
 # Test the actual audit hook in a fresh stdlib subprocess, independently of the toy model test.
 testroot=D/'audit_hook_CPU_validation_v1';testroot.mkdir(exist_ok=False)
 child=(D/'real_C300_audit_hook_child_v1.py').read_text(encoding='utf-8')
 child=child.replace("guard=w.data_boundary(q,out);", "pilot=root/'pilot_frozen.npz';pilot.write_bytes(b'FROZEN_PILOT');q['pilot']['caches']=[dict(path=str(pilot))]\nguard=w.data_boundary(q,out);")
 child=child.replace(" checks.append('exact_cache_SHA256_readback')", " checks.append('exact_cache_SHA256_readback')")
 child=child.replace(" assert hashlib.sha256(cache.read_bytes()).hexdigest()==before;", " assert pilot.read_bytes()==b'FROZEN_PILOT'\n try:pilot.write_bytes(b'NO')\n except ValueError:pass\n else:raise AssertionError('Frozen pilot write permitted')\n checks.append('frozen_pilot_exact_read_allowed_write_rejected')\n assert hashlib.sha256(cache.read_bytes()).hexdigest()==before;")
 cp=testroot/'audit_hook_child_v1.py';cp.write_text(child,encoding='utf-8');compile(child,str(cp),'exec')
 proc=subprocess.run([sys.executable,'-I','-S','-B',str(cp),str(worker),str(testroot/'fixture'),'new'],capture_output=True,timeout=30)
 returned=dict(returncode=proc.returncode,stdout=proc.stdout.decode('utf-8','replace'),stderr=proc.stderr.decode('utf-8','replace'));put(testroot/'return_v1.json',returned);assert proc.returncode==0,returned
 audit=json.loads(proc.stdout);assert audit['status']=='PASS' and 'frozen_pilot_exact_read_allowed_write_rejected' in audit['checks'];put(testroot/'CPU_receipt_v1.json',audit)
 spec=importlib.util.spec_from_file_location('local_remaining_contract',worker);entry=importlib.util.module_from_spec(spec);spec.loader.exec_module(entry);entry.validate_schedule(q)
 fold=load(Path(q['evidence']['C_fold']['path']))['folds']['C'];assert q['canonical_case_ids_315']==fold['train_case_ids'] and not set(q['canonical_case_ids_315'])&set(fold['dev_case_ids'])
 local=load(D/'new300_local_source_manifest_v1.json')['cases'];assert [r['case_id'] for r in local]==[r['case_id'] for r in q['cases']]
 for r,row in zip(local,q['cases']):
  for key in ('point','labels'):
   assert rec(Path(r[key]['path']))==r[key] and (r[key]['bytes'],r[key]['sha256'])==(row[key]['bytes'],row[key]['sha256'])
 pc=load(A/'downloaded/completion.json');assert pc['state_before']==pc['state_after'] and pc['state_before']['state']
 assert sha(json.dumps(pc['state_before']['state'],sort_keys=True,separators=(',',':')).encode())==q['mother_full_state_map_sha256']
 for r in q['pilot']['caches']:
  p=A/'downloaded'/Path(r['path']).name;assert (rec(p)['bytes'],rec(p)['sha256'])==(r['bytes'],r['sha256'])
 tree=ast.parse(worker.read_bytes());assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('backward','step') for n in ast.walk(tree))
 review=dict(status='C1_REMAINING300_LOCAL_P3_PASS_PENDING_FRESH_SERVER_READINESS',review_type='Bounded local source/CPU/evidence review, not external independent review',entry=rec(worker),CPU=rec(D/'CPU_validation_v2/receipt_v1.json'),real_audit_hook_CPU=rec(testroot/'CPU_receipt_v1.json'),prior_pilot_audit=rec(A/'formal_post_collection_freeze_receipt_v2.json'),checks=[
  'Canonical C315 training IDs partition exactly into frozen pilot15 and ordered remaining300; development excluded.',
  '300 artificial dispatches; pilot15 never dispatched; verify_replay=False; native FC call identity checked on frozen FC class with artificial prefix.',
  'C mother seed2101, headseed2402,collection RNG2807; strict actual C checkpoint metadata and pilot tensor/state/RNG match bound.',
  '300 point and label local file hashes rechecked; E/J labels and physical normalization inherited from independent raw replay.',
  'Pilot completion and all15 exact cache hashes verified before and after new collection; no pilot cache copying or overwriting.',
  'Real audit-hook subprocess permits exact new cache readback and exact frozen pilot reads; foreign reads and frozen pilot/outside writes rejected.',
  'Original 1-3mm E/J support and same-case TV intersection gates preserved; joint>=252/315,>=50 sources with>=3/5,each type>=45/63.',
  'No loss/backward/step; numeric PyTorch peak recorded; monitor stopped and joined before completion write.',
 ],counts=q['counts'],reused_caches=15,total_with_verified_pilot=q['total_with_verified_pilot'],limitations=['Complete300 CPU dispatch uses toy model/checkpoint/CUDA replacements and disables process-wide data hook; separate real audit-hook subprocess covers read/write boundaries.', 'CPU verification is not successful CUDA execution, full315 support, calibration,training admission or accuracy evidence.','Test-v1 path-depth failure retained; only test ROOT/CPU-output paths changed for v2; production entry unchanged.','Fresh server device/assets/resources/target-absence checks are still required.','Historical donor GPU differs from collection GPU; original device continuity is not retroactively passed.'],remote_writes=0,new_model_forwards=0,execution_authorized=False)
 rp=D/'C1_remaining300_P3_review_v1.json';put(rp,review)
 q['evidence'].update(remaining300_P3=rec(rp),remaining300_CPU=rec(D/'CPU_validation_v2/receipt_v1.json'),remaining300_real_audit_hook_CPU=rec(testroot/'CPU_receipt_v1.json'))
 q['qualification']='Local CPU contracts and P3 pass; pending fresh server readiness, transport/upload/no-overwrite installation/formal installation audit and separate exact-hash execution authorization.'
 q['status']='AWAITING_EXPLICIT_USER_AUTHORIZATION';q['execution_authorized']=False
 qp=D/'SBC_C1_remaining300_execution_request_vtsubp_v1.json';put(qp,q);assert qp.stat().st_size<=2097152
 with Path(str(qp)+'.sha256').open('x',encoding='ascii') as f:f.write(rec(qp)['sha256']+'  '+qp.name+'\n')
 files=[dict(local=rec(worker),target=q['bindings']['worker']['path'])]+[dict(local=r['labels'],target=row['labels']['path']) for r,row in zip(local,q['cases'])]+[dict(local=rec(qp),target=q['control_paths'][0])]
 assert len(files)==len({r['target'] for r in files})==302
 put(D/'minimal_payload_sources_v1.json',dict(status='PLAN_ONLY_NOT_TRANSPORT_OR_INSTALLATION_MAPPING',files=files,new_directories=[q['install_root'],q['install_root']+'/labels'],reused_assets=q['reused_assets'],reused_asset_count=409,checkpoint_or_input_repackaging=False,pilot_cache_copying=False,server_writes=0))
 receipt=dict(status='C1_REMAINING300_PENDING_EXECUTION_REQUEST_FROZEN',request=rec(qp),P3=rec(rp),new_files=302,new_directories=2,reused_assets=409,reused_pilot_caches=15,new_counts=q['counts'],total_with_verified_pilot=q['total_with_verified_pilot'],server_readiness='Pending fresh revalidation',transport_created=False,installation_authorized=False,execution_authorized=False,model_calls=0,server_writes=0)
 put(D/'request_freeze_receipt_v1.json',receipt)
 put(D/'request_evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(D.rglob('*')) if p.is_file()],self_included=False))
 for r in load(D/'request_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
