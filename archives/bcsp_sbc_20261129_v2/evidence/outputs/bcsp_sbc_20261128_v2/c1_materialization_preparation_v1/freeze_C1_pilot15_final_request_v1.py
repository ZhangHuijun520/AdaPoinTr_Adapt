"""Final C pilot request freeze after localCPU/P3 and current readonly readiness. No execution."""
from pathlib import Path
import ast,datetime,hashlib,importlib.util,json

D=Path(__file__).resolve().parent;BASE=D.parent
def load(p):return json.loads(Path(p).read_bytes())
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (D/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
q=load(D/'C1_pilot15_local_candidate_v1.json');readypath=D/'server_readiness_v1/readiness_receipt_v1.json';ready=load(readypath)
assert ready['status']=='C1_PILOT15_CURRENT_SERVER_READONLY_READINESS_PASS' and ready['identity']==q['identity'] and ready['frozen_assets_hashed']==75 and ready['C_training_inputs_hashed']==15 and ready['checkpoint_sha256']==q['checkpoint']['sha256']
assert ready['all_new_targets_absent'] and ready['server_writes']==ready['model_forward_calls']==0
observed=load(D/'server_readiness_v1/verified75_asset_manifest_v1.json');assert observed==[dict(r,verified=True) for r in q['reused_assets']]
lp=D/'local_preparation_freeze_v1';done=load(lp/'C1_local_preparation_completion_receipt_v1.json');assert done['status']=='C1_LABELS_AND_MINIMAL_COLLECTION_ADAPTATION_LOCAL_PREPARATION_COMPLETE' and done['CPU_checks']==18
for r in load(lp/'evidence_sha256_index_v1.json').values():assert rec(r['path'])==r
sources=load(D/'C1_pilot15_payload_sources_v1.json')
for r in list(sources['sources'].values())+sources['labels']:assert rec(r['path'])==r
assert len(sources['labels'])==15 and sources['new_files_with_request']==19 and sources['new_directories']==2
scope=load(D/'C1_pilot15_scope_v1.json');assert q['cases']==scope['cases'] and q['counts']==scope['call_budget'] and q['checkpoint']['sha256']==scope['mother']['sha256']
assert q['counts']==dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0)
cpu=load(D/'pilot15_CPU_validation_v1/CPU_receipt_v1.json');maincpu=load(D/'pilot_main_CPU_validation_v2/CPU_receipt_v1.json')
assert cpu['sources']['sbc_C_pilot15_entry_v1.py']==rec(D/'sbc_C_pilot15_entry_v1.py') and maincpu['entry']==rec(D/'sbc_C_pilot15_entry_v1.py')
tree=ast.parse((D/'sbc_C_pilot15_entry_v1.py').read_bytes());compile(tree,'Cpilot','exec')
assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('backward','step') for n in ast.walk(tree))
lambdas=BASE/'d1_training_preparation_v1/D1_shared_lambda_freeze_v1.json';assert rec(lambdas)['sha256']=='671a4a2248bf8460895b82ad4ea25089f2e7745d9406962570b7d3fee2221a97'
p3=dict(status='C1_PILOT15_FINAL_P3_PASS_PENDING_SEPARATE_INSTALL_AND_EXECUTION',review_type='Limited local source/CPU/evidence/readiness review; not external peer review',local_P3=rec(lp/'C1_local_P3_review_v1.json'),label_readback=rec(lp/'C315_label_replay_independent_readback_receipt_v1.json'),current_readiness=rec(readypath),CPU_checks=18,source_bindings=sources['sources'],labels=15,reused_assets=75,counts=q['counts'],checks=['Current vtsubp hostname/GPU UUID/driver match frozen candidate;75 exact source/provider/checkpoint/input files freshly hashed','Exact C donor A/FoldC/seed2101/hash and complete tensor-map bound;registered headseed2402,collection RNG2807 unchanged','All315 C labels independently raw-replayed and independently read back;15 pilot labels exact bound','Fixed15 source-distinct training cases only;no development input/score read','Actual native FC observer uses H/Q/P0 consumer with15 additionalFC replay calls;not training','Original E/J support thresholds and12/15 pilot gate unchanged;TV joint gate reserved for full315 later','Two new directories(root andlabels),19 proposed files; allnew targets absent; no installation here','18 CPU checks include real seeded-builder guard path to deliberate pre-model stop, artificial full loops and actual main sentinel success/failure','Original lambda/loss/statistical gates inherited unchanged; no recalibration,optimizer,loss,backward orstep','No repeated GPU preflight; actual C path/cache equality/support remain untested until authorized pilot'],limitations=['Current device binding is a snapshot;must revalidate before installation and single execution','Existing CUDA evidence does not establish successful execution of this new C cache path','C mother was trained on a different historical GPU;this is warm-start inference/cache collection on current device;device provenance remains explicit','No C-specific initial/RNG evidence for training frozen yet;must use actual admitted C construction/cache evidence,not D initialfingerprint'],server_writes=0,real_model_calls=0,training_authorized=False)
reviewpath=D/'C1_pilot15_final_P3_review_v1.json';save(reviewpath.name,p3)
q.update(status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False)
q['evidence'].update(current_readiness=rec(readypath),local_completion=rec(lp/'C1_local_preparation_completion_receipt_v1.json'),label_readback=rec(lp/'C315_label_replay_independent_readback_receipt_v1.json'),P3=rec(reviewpath),actual_main_CPU=rec(D/'pilot_main_CPU_validation_v2/CPU_receipt_v1.json'),unchanged_lambda_freeze=rec(lambdas))
q['execution_policy']='Separate full-SHA256 authorization after upload verification, no-overwrite installation and formal post-installation audit. Revalidate allbound assets/identity/resources/fresh controls/output;one15full+15FC zero-update pilot,failstop,noautomaticretry/resume. No remainder300,loss,backward,training,official score orBNCal.'
q['historical_parent_metadata_note']='parent is an unchanged dependency/native-loader carrier inherited from the D execution family;its legacy schema/run/order fields are not a C training request and are not used by this collection entry. Actual C donor/seed/fold/cases are independently bound at top level and rechecked in run().'
final=D/'SBC_C1_pilot15_execution_request_vtsubp_v1.json';save(final.name,q);r=rec(final)
spec=importlib.util.spec_from_file_location('Cpilot_final_control_cpu',D/'sbc_C_pilot15_entry_v1.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
w.authorize(load(final),r['sha256'],dict(schema='bcsp-development-authorization-v1',request_sha256=r['sha256'],explicit_user_authorization=True,user_authorization_text='Artificial serialized final request check only '+r['sha256']),'a'*64,dict(schema='bcsp-development-runtime-v1',request_sha256=r['sha256'],authorization_sha256='a'*64))
with Path(str(final)+'.sha256').open('x',encoding='ascii') as f:f.write(r['sha256']+'  '+final.name+'\n')
receipt=dict(status='C1_PILOT15_FINAL_PENDING_EXECUTION_REQUEST_FROZEN',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),request=r,P3=rec(reviewpath),readiness=rec(readypath),counts=q['counts'],mother=q['checkpoint'],identity=q['identity'],reused_assets=75,C_training_inputs=15,new_files_with_request=19,new_directories=2,serialized_final_authorize_CPU_check_pass=True,transport_frozen=False,server_writes=0,installation_authorized=False,collection_authorized=False,training_authorized=False,remaining300_authorized=False,real_model_calls=0)
save('C1_pilot15_final_request_freeze_receipt_v1.json',receipt)
save('C1_pilot15_final_request_evidence_sha256_index_v1.json',{p.name:rec(p) for p in (final,Path(str(final)+'.sha256'),reviewpath,D/'C1_pilot15_final_request_freeze_receipt_v1.json',Path(__file__))})
print(json.dumps(dict(status=receipt['status'],request=r,counts=q['counts'],reused_assets=75,new_files=19,new_directories=2,server_writes=0,real_model_calls=0)))
