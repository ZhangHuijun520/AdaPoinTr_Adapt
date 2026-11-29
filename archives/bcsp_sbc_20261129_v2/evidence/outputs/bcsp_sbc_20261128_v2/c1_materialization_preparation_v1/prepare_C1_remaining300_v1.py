"""Prepare isolated C remainder entry and immutable draft; no remote operations."""
from pathlib import Path,PurePosixPath
import ast,copy,hashlib,json
D=Path(__file__).resolve().parent;B=D.parent;O=D/'remaining300_preparation_v1';P=D/'cache_readback_request_v2';A=P/'post_collection_freeze_audit_v2'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def put(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 receipt=load(A/'formal_post_collection_freeze_receipt_v2.json');assert receipt['status']=='FORMAL_READONLY_POST_COLLECTION_FREEZE_AUDIT_PASS' and receipt['support_pass_cases']==15
 for r in load(A/'evidence_sha256_index_v2.json')['files']:assert rec(Path(r['path']))==r
 pq=P/'SBC_C1_pilot15_execution_request_vtsubp_v2.json';pilotq=load(pq);assert rec(pq)['sha256']==receipt['request_sha256']
 c=load(A/'downloaded/completion.json');assert c['state_before']==c['state_after'] and c['request_sha256']==receipt['request_sha256']
 O.mkdir(exist_ok=False)
 old=B/'p0c_remaining300_preparation_v1/sbc_remaining300_entry_v1.py';s=old.read_text(encoding='utf-8')
 s=s.replace('bcsp-sbc-p0c-remaining300-v1','bcsp-sbc-C1-remaining300-v1').replace('2026112102,2026112402','2026112101,2026112402')
 extra="""    need(q['fold']=='C' and q['mother_seed']==2026112101 and q['head_seed']==2026112402 and q['refinement_seed']==2026112807,'C seeds')
    need(q['checkpoint']['sha256']=='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022','C mother hash')
"""
 s=s.replace("    pilot=q['pilot']['case_ids'];new=",extra+"    pilot=q['pilot']['case_ids'];new=",1)
 cp=(D/'sbc_C_cache315_entry_v1.py').read_text(encoding='utf-8');tree=ast.parse(cp)
 functions={n.name:ast.get_source_segment(cp,n) for n in tree.body if isinstance(n,ast.FunctionDef)}
 guard=(D/'sbc_C_pilot15_entry_v2.py').read_text(encoding='utf-8');g=next(n for n in ast.parse(guard).body if isinstance(n,ast.FunctionDef) and n.name=='data_boundary');guard=ast.get_source_segment(guard,g)
 guard=guard.replace("    def guard(event,args):","    read|={Path(r['path']) for r in q['pilot']['caches']}\n    def guard(event,args):")
 insert=functions['validate_C_partition']+'\n\n'+guard+'\n\n'
 s=s.replace('def joint_decision(records):',insert+'def joint_decision(records):',1)
 s=s.replace("    validate_schedule(q);pilot=verify_pilot(q,support)","    validate_schedule(q);validate_C_partition(q,support);pilot=verify_pilot(q,support)\n    sys.addaudithook(data_boundary(q,out))")
 s=s.replace("    model.load_state_dict(ck['base_model'],strict=True);del ck", "    need(ck.get('scq_prime_run_identity')==dict(variant='A',fold='C',seed=2026112101) and ck.get('epoch')==99 and ck.get('updates')==3900,'C mother checkpoint identity')\n    model.load_state_dict(ck['base_model'],strict=True);del ck")
 s=s.replace("    need(before==pilot['state_before'],'same donor state/RNG as verified pilot')", "    need(before==pilot['state_before'],'same donor state/RNG as verified pilot')\n    need(hashlib.sha256(json.dumps(before['state'],sort_keys=True,separators=(',',':')).encode()).hexdigest()==q['mother_full_state_map_sha256'],'C mother tensor map')")
 s=s.replace("    support.exact(q['checkpoint']);verify_pilot(q,support)","    support.exact(q['checkpoint']);validate_C_partition(q,support);verify_pilot(q,support)\n    for r in q['reused_assets']:support.exact(r)")
 s=s.replace("        with (out/'completion.json').open('x',encoding='utf-8')", "        stop.set();thread.join(20);need(not thread.is_alive(),'monitor ended before completion')\n        with (out/'completion.json').open('x',encoding='utf-8')")
 ast.parse(s);worker=O/'sbc_C_remaining300_entry_v1.py';worker.write_text(s,encoding='utf-8')
 # C canonical order is taken from the original fold, never from predictive performance.
 foldpath=B.parent/'cranial_bcsp_geov1_20261024/consolidated_binding_v1/fold_binding.json';fold=load(foldpath)['folds']['C'];ids=fold['train_case_ids']
 manifestpath=D/'label_replay_v1/C315_label_manifest_v1.json';manifest=load(manifestpath);byid={r['case_id']:r for r in manifest['cases']};assert len(byid)==315 and set(byid)==set(ids)
 pilotids=[r['case_id'] for r in c['cases']];newids=[x for x in ids if x not in set(pilotids)];assert len(newids)==300 and len(set(pilotids))==15
 root='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_remaining300_20261129_v1';out='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_remaining300_vtsubp_v1'
 pointroot=str(PurePosixPath(pilotq['cases'][0]['point']['path']).parent)
 q=copy.deepcopy(pilotq);q.update(schema='bcsp-sbc-C1-remaining300-v1',install_root=root,output=out,counts=dict(full_forward=300,native_FC_calls=300,cache_FC_replay=0,loss=0,backward=0,optimizer_step=0),canonical_case_ids_315=ids)
 q.pop('retry_provenance',None);q['remaining300_authorized']=False
 q['control_paths']=[root+'/SBC_C1_remaining300_execution_request_vtsubp_v1.json',root+'/C1_remaining300_authorization_v1.json',root+'/C1_remaining300_runtime_v1.json']
 q['bindings']={k:copy.deepcopy(pilotq['bindings'][v]) for k,v in [('constructor','prefix'),('capture','fc'),('native','native'),('stats','stats'),('launcher','launcher')]};q['bindings']['worker']=dict(path=root+'/'+worker.name,bytes=rec(worker)['bytes'],sha256=rec(worker)['sha256'])
 q['cases']=[];local=[]
 for cid in newids:
  r=byid[cid];point=Path(r['point']['path']);label=Path(r['labels']['path']);assert rec(point)==r['point'] and rec(label)==r['labels']
  row=dict(case_id=cid,source_id=r['source_id'],point=dict(r['point'],path=pointroot+'/'+point.name),labels=dict(r['labels'],path=root+'/labels/'+label.name),target_sha256=r['target_sha256'],labels_array_sha256=r['labels_array_sha256'])
  # Reuse independently frozen normalization and original input bytes.
  import zipfile
  with zipfile.ZipFile(point) as z:
   assert 'partial.npy' in z.namelist()
  proof=load(Path(r['proof']['path']))
  # The original C pilot candidate and inventory carry every input hash; read the .npy payload without NumPy.
  with zipfile.ZipFile(point) as z:
   raw=z.read('partial.npy');v=raw[6];n=int.from_bytes(raw[8:10] if v==1 else raw[8:12],'little');offset=(10 if v==1 else 12)+n
   row['partial_sha256']=sha(raw[offset:])
  row.update(center=r['normalization']['center'],scale=r['normalization']['scale']);q['cases'].append(row);local.append(r)
 q['support_gate']=load(B/'p0c_remaining300_preparation_v1/SBC_P0c_remaining300_execution_request_mt93wz_v1.json')['support_gate']
 caches=[]
 for r in c['cases']:
  p=A/'downloaded'/r['cache_file'];rr=rec(p);assert rr['sha256']==r['cache_sha256'];caches.append(dict(path=pilotq['output']+'/'+r['cache_file'],bytes=rr['bytes'],sha256=rr['sha256'],case_id=r['case_id']))
 pc=rec(A/'downloaded/completion.json')
 q['pilot']=dict(case_ids=pilotids,request_sha256=rec(pq)['sha256'],completion=dict(pc,path=pilotq['output']+'/completion.json'),caches=caches,formal_audit=rec(A/'formal_post_collection_freeze_receipt_v2.json'))
 for k,v in q['parent']['environment'].items():
  if isinstance(v,str):q['parent']['environment'][k]=v.replace(pilotq['output'],out)
 refs={r['path']:r for r in pilotq['reused_assets']}
 for r in [r['point'] for r in q['cases']]+[q['pilot']['completion']]+[{k:r[k] for k in ('path','bytes','sha256')} for r in caches]+[dict(path=pilotq['control_paths'][0],bytes=rec(pq)['bytes'],sha256=rec(pq)['sha256'])]:
  if r['path'] in refs:assert refs[r['path']]==r
  refs[r['path']]=r
 q['reused_assets']=list(refs.values());assert len(refs)==409
 q['evidence'].update(C315_manifest=rec(manifestpath),C_fold=rec(foldpath),pilot_formal_collection_audit=rec(A/'formal_post_collection_freeze_receipt_v2.json'))
 q['total_with_verified_pilot']=dict(full_forward=315,native_FC_calls=315,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0)
 q['lifecycle_note']='Successful pilot15 plus newly proposed300 equals315 admitted cases; failed v1 dispatched1+1 remains separately disclosed, never reused or counted as admitted.'
 q['qualification']='Local preparation pending CPU verification and P3; fresh server revalidation and all installation/execution authorizations remain required.'
 q['execution_policy']='Separate full-SHA256 authorization; one300-new-forward attempt,zero extraFC replay,zero updates;exact reuse15 only. Fresh controls/output,fail-stop,no automatic retry/resume. No training,evaluation orBNCal.'
 put(O/'local_request_draft_v1.json',q);put(O/'new300_local_source_manifest_v1.json',dict(cases=local,canonical_case_ids_315=ids,pilot_case_ids=pilotids))
 put(O/'local_preparation_inputs_v1.json',dict(old_remaining_entry=rec(old),new_entry=rec(worker),pilot_request=rec(pq),pilot_audit=rec(A/'formal_post_collection_freeze_receipt_v2.json'),C_fold=rec(foldpath),C_label_manifest=rec(manifestpath),new_cases=300,reused_caches=15,reused_assets=409,server_writes=0,forward_calls=0))
 print('C1_REMAINING300_DRAFT_AND_ISOLATED_ENTRY_READY',len(q['cases']))
if __name__=='__main__':main()
