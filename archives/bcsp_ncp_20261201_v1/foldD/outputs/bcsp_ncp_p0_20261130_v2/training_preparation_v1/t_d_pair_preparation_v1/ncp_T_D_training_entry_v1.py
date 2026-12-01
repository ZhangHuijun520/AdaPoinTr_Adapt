"""NCP T_D only. Audited630 references, authoritative saved initial RNG; no evaluation."""
import argparse,hashlib,importlib.util,json,os,random,socket,sys,threading,time,traceback
from pathlib import Path
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
_SOURCE_ONLY_POLICY=None

def load(n,p,binding=None):
 if _SOURCE_ONLY_POLICY is not None:return _SOURCE_ONLY_POLICY.load(n,p)
 need(binding is not None and str(p)==binding['path'],'exact bootstrap source binding')
 p=Path(p);need(p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),'bootstrap source path')
 raw=p.read_bytes();need(len(raw)==binding['bytes'] and hashlib.sha256(raw).hexdigest()==binding['sha256'],'bootstrap source bytes')
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m
 exec(compile(raw,str(p),'exec',dont_inherit=True),m.__dict__);return m
def control(p,h):
 p=Path(p);need(p.resolve(strict=True)==p and p.stat().st_size<=2097152 and sha(p)==h,'exact control');return json.loads(p.read_bytes())
def authorize(q,h,a,ah,r):
 need(q['schema']=='bcsp-ncp-T-D-FC780-training-v1' and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized'],'new pending T training request')
 need(a==dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=a.get('user_authorization_text')) and isinstance(a['user_authorization_text'],str) and h in a['user_authorization_text'],'separate exact hash authorization')
 need(r==dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah),'runtime binding')
def group_feasible(group,free_bytes,now):
 from datetime import datetime
 need(group['GPU_reserved_seconds']>=21600 and group['user_GPU_reservation_confirmed'],'same GPU six-hour group reservation')
 need(group['total_remaining_seconds']==72000 and now+72000<=datetime.fromisoformat(group['deadline_UTC']).timestamp(),'whole matrix deadline feasibility')
 need(free_bytes>=group['required_group_free_bytes']==20132659200,'staged whole matrix storage feasibility')
 need(group['foldD_requires_C_archive_hash_verification_and_authorized_cleanup_receipt'],'mandatory C-to-D archive/release gate')

def validate_handoff(q,cleanup):
 need(q['bindings']['C_cleanup_receipt']['sha256']=='98c1cd22ec27bfcd6731bc30169a81c6fe46fddd1135fd868ffdbf99e1f4b18d' and cleanup['status']=='VERIFIED_EXACT_551_C_FILE_CLEANUP' and cleanup['removed_files']==551 and cleanup['removed_directories']==0 and cleanup['free_space_gate_pass'] and cleanup['hostname']==q['identity']['hostname'],'C archive-and-cleanup handoff')

def validate(q,contract,order,manifest,index,group,initial,gate,now,free,cleanup):
 need(q['fold']=='D' and q['arm']=='T' and q['mother_seed']==2026112102,'T_D request only')
 gate.validate(q,contract,order,index,group,now,free)
 validate_handoff(q,cleanup)
 need(contract['fold']=='D' and contract['arms']==['R','S','K','T'] and order['source_order_sha256']==q['D_source_order_sha256'] and len(order['batch_content_sha256_by_step'])==780,'exact D matrix and inherited batch order')
 need(manifest['folds']['D']['mother_sha256']==q['checkpoint']['sha256']==initial['mother']['sha256']=='90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048','frozen D donor')
 need(index['status']=='FORMALLY_AUDITED_LOCAL_DERIVED_BINDINGS_SERVER_RAW_UNCHANGED','formal630 reference index only')
 need(q['parent']['environment']['CUDA_VISIBLE_DEVICES']==q['identity']['gpu_uuid'],'GPU environment')
 need(q['resources']['wall_seconds']==1800 and q['resources']['torch_peak_bytes']==20*1024**3 and q['resources']['output_bytes']==2*1024**3,'unchanged per-arm limits')
 group_feasible(group,free,now)

def project_file_guard(q,out):
 # Finite project reads. Standard environment libraries remain read-only.
 reads=set(q['control_paths']);writes={str(out/n) for n in ('initial-FC-state.pth','ckpt-last.pth','events.jsonl','completion.json','failure.json')}
 checkpoint_reads=[str(out/name) for name in ('initial-FC-state.pth','ckpt-last.pth')]
 need(q['checkpoint_readback_paths']==checkpoint_reads,'exact checkpoint readback paths')
 reads.update(checkpoint_reads)
 def walk(x):
  if isinstance(x,dict):
   if all(k in x for k in ('path','bytes','sha256')):reads.add(x['path'])
   else:
    for v in x.values():walk(v)
  elif isinstance(x,list):
   for v in x:walk(v)
 walk(q);root=Path(q['parent']['project'])
 def audit(event,args):
  if event!='open' or isinstance(args[0],int):return
  p=str(Path(os.fsdecode(args[0])).absolute());mode,flags=args[1:3]
  writing=(isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
  if writing:need(p in writes,'unbound training write '+p)
  elif p==str(root) or str(root)+os.sep==p[:len(str(root))+1]:need(p in reads,'unbound project read '+p)
 return audit

def run(q,support,out,emit,sample):
 J=lambda k:json.loads(support.exact(q['bindings'][k]).read_bytes())
 contract,order,manifest,index,initial,group=[J(k) for k in ('contract','order','manifest','reference_index','initial','group_budget')]
 gate=load('ncp_train_gate',support.exact(q['bindings']['gate']));data=load('ncp_train_data',support.exact(q['bindings']['data']))
 disk=os.statvfs(out);validate(q,contract,order,manifest,index,group,initial,gate,time.time(),disk.f_bavail*disk.f_frsize,J('C_cleanup_receipt'))
 pair=J('R_D_freeze')
 rr=pair['results'];ledger=rr['order_and_counts'];state=rr['initial_and_rng']
 need(pair['status']=='PASS_FORMAL_NCP_R_D_POST_TRAINING_FREEZE' and pair['request_sha256']=='f1a35c12accf368d115eba685ca7866f389e6bf720ae76c07ed2728f5f62ffad','audited R_D pair')
 need(ledger['steps']==780 and state['starting_rng_sha256']==initial['starting_RNG_sha256'],'R_D starting RNG and 780 steps')
 keys=order['batch_content_sha256_by_step']
 need(ledger['batch_content_keys_sha256']==hashlib.sha256(json.dumps(keys,separators=(',',':')).encode()).hexdigest(),'R_D complete paired batch content')
 emit(dict(event='R_D_pair_binding',receipt_sha256=q['bindings']['R_D_freeze']['sha256'],R_D_request_sha256=pair['request_sha256'],starting_rng_sha256=state['starting_rng_sha256'],batch_content_keys_sha256=ledger['batch_content_keys_sha256']))
 sp=J('S_D_freeze')
 sr=sp['results'];sl=sr['order_and_counts'];si=sr['initial_and_rng']
 need(sp['status']=='PASS_FORMAL_NCP_S_D_POST_TRAINING_FREEZE' and sp['request_sha256']=='f316213d377f8ba3c12fe9fa0cade230d60ad89185a17a559787ef12d72804f5','audited S_D pair')
 need(sl['steps']==780 and si['starting_rng_sha256']==state['starting_rng_sha256'] and sl['batch_content_keys_sha256']==ledger['batch_content_keys_sha256'],'S_D paired RNG and complete batch content')
 need(sr['R_D_pair']['R_D_request_sha256']==pair['request_sha256'],'S_D baseline receipt linkage')
 emit(dict(event='S_D_pair_binding',receipt_sha256=q['bindings']['S_D_freeze']['sha256'],S_D_request_sha256=sp['request_sha256'],starting_rng_sha256=si['starting_rng_sha256'],batch_content_keys_sha256=sl['batch_content_keys_sha256']))
 kp=J('K_D_freeze')
 kr=kp['results'];kl=kr['order_and_counts'];ki=kr['initial_and_rng']
 need(kp['status']=='PASS_FORMAL_NCP_K_D_POST_TRAINING_FREEZE' and kp['request_sha256']=='3c86a048a111fb696f2a44a05451310de0edd4b21c5f8f5a2322407204258400','audited K_D pair')
 need(kl['steps']==780 and ki['starting_rng_sha256']==state['starting_rng_sha256'] and kl['batch_content_keys_sha256']==ledger['batch_content_keys_sha256'],'K_D paired RNG and complete batch content')
 need(kr['R_D_pair']['prior_request_sha256']==pair['request_sha256'] and kr['S_D_pair']['prior_request_sha256']==sp['request_sha256'],'K_D prior receipt linkage')
 emit(dict(event='K_D_pair_binding',receipt_sha256=q['bindings']['K_D_freeze']['sha256'],K_D_request_sha256=kp['request_sha256'],starting_rng_sha256=ki['starting_rng_sha256'],batch_content_keys_sha256=kl['batch_content_keys_sha256']))
 data.content_keys(manifest['folds']['D'],order,'D')
 native=load('ncp_native_bootstrap',support.exact(q['bindings']['native']));constructor=load('ncp_D_constructor',support.exact(q['bindings']['constructor']))
 parent=q['parent'];torch,np,helper,_=native.prepare_models(parent,support);helper._MONITOR=None
 fc=load('ncp_train_boundary',support.exact(q['bindings']['capture']));legacy=load('ncp_train_legacy',support.exact(q['bindings']['loss']));adapter=load('ncp_train_step',support.exact(q['bindings']['adapter']))
 binding=load('ncp_reference_binding_v1',support.exact(q['bindings']['reference_binding']));load('ncp_loss_v1',support.exact(q['bindings']['ncp_loss']))
 facade=load('ncp_train_loss_adapter',support.exact(q['bindings']['loss_adapter']));core=load('ncp_train_loop',support.exact(q['bindings']['core']))
 model,_=constructor.build_model(parent,support,torch,helper,q['mother_seed'],2026112402)
 ck=torch.load(support.exact(q['checkpoint']),map_location='cpu',weights_only=True)
 need(ck.get('scq_prime_run_identity')==dict(variant='A',fold='D',seed=2026112102) and ck.get('epoch')==99 and ck.get('updates')==3900,'D mother metadata')
 model.load_state_dict(ck['base_model'],strict=True);del ck;model.eval().to('cuda:0')
 for p in model.parameters():p.requires_grad_(False);p.grad=None
 frozen=torch.load(support.exact(q['bindings']['initial_rng']),map_location='cpu',weights_only=True)
 need(not frozen['optimizer']['state'] and frozen['mother']['sha256']==q['checkpoint']['sha256'] and frozen['fingerprint']==initial['model_fingerprint_before_FC_unfreeze'],'authoritative frozen initial checkpoint')
 state=model.state_dict()
 need(set(frozen['FC'])==set(fc.FC_SHAPES) and all(torch.equal(state[n].cpu(),frozen['FC'][n]) for n in fc.FC_SHAPES),'frozen FC bytes match donor')
 rows=data.preload(torch,np,support.exact,manifest,index,'D',order);ops=data.make_ops(torch,np,binding,rows,manifest,'D')
 ch=sys.modules.get('extensions.chamfer_dist');need(ch is not None and str(Path(ch.__file__).resolve())==q['chamfer']['path'],'actual frozen Chamfer');support.exact(q['chamfer']);bridge=legacy.FrozenChamferBridge(ch)
 loss=facade.BoundTrainingLoss(legacy,'D',order['canonical_case_ids'])
 data.restore_rng(torch,np,frozen)
 need(fc.fingerprint(model)==initial['model_fingerprint_before_FC_unfreeze'],'full donor state/modes/gradflags and authoritative starting RNG')
 emit(dict(event='formal630_binding',reference_index_sha256=q['bindings']['reference_index']['sha256'],materialization_audit_sha256=q['bindings']['reference_audit']['sha256'],raw_index_sha256=q['raw_reference_index']['sha256'],cases_each=315,training_cases=315,all780_content_keys_verified=True,initial_rng_sha256=q['bindings']['initial_rng']['sha256'],teacher_forward=0,teacher_distance=0))
 def checked_sample():
  peak=torch.cuda.max_memory_allocated(0);need(peak<=q['resources']['torch_peak_bytes'],'torch peak');sample(peak)
 def checkpoint(name,payload):
  path=out/name
  with path.open('xb') as f:torch.save(payload,f);f.flush();os.fsync(f.fileno())
  return dict(file=name,bytes=path.stat().st_size,sha256=sha(path))
 def save_initial(m,opt,before):
  n=np.random.get_state()
  record=checkpoint('initial-FC-state.pth',dict(FC={k:t.detach().cpu().clone() for k,t in m.state_dict().items() if k in fc.FC_SHAPES},optimizer=opt.state_dict(),torch_CPU_RNG=torch.get_rng_state(),torch_CUDA_RNG=[s.cpu() for s in torch.cuda.get_rng_state_all()],python_RNG=random.getstate(),numpy_RNG=dict(algorithm=n[0],keys=n[1].tolist(),position=n[2],has_gauss=n[3],cached_gaussian=n[4]),mother=q['checkpoint'],fingerprint=before,request_sha256=q['request_sha256_runtime']))
  emit(dict(event='initial_checkpoint',record=record))
 def save_final(m,opt,counts,after):
  return checkpoint('ckpt-last.pth',dict(base_model={n:t.detach().cpu().clone() for n,t in m.state_dict().items()},optimizer=opt.state_dict(),step=780,epoch=19,arm='T',fold='D',counts=counts,request_sha256=q['request_sha256_runtime'],fingerprint=after,reference_index_sha256=q['bindings']['reference_index']['sha256']))
 return core.run(torch,model,fc,loss,bridge,adapter.FCOnlyAdapter,'T',order,initial,dict(lambda_band=q['lambda_band'],lambda_NCP=q['lambda_NCP']),ops,emit,checked_sample,save_initial,save_final)

def main():
 global _SOURCE_ONLY_POLICY
 p=argparse.ArgumentParser()
 for k in ('request','request-sha256','authorization','authorization-sha256','runtime','runtime-sha256'):p.add_argument('--'+k,required=True)
 a=p.parse_args();q=control(a.request,a.request_sha256);authorize(q,a.request_sha256,control(a.authorization,a.authorization_sha256),a.authorization_sha256,control(a.runtime,a.runtime_sha256))
 need([a.request,a.authorization,a.runtime]==q['control_paths'],'exact controls')
 i=q['identity'];need((socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),os.environ.get('CUDA_VISIBLE_DEVICES'))==(i['hostname'],i['uid'],i['python_realpath'],i['gpu_uuid']),'runtime identity')
 need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated Python')
 s=q['parent']['p2_support'];need(sha(s['path'])==s['sha256'],'resource helper');support=load('ncp_RD_support',s['path'],s)
 for r in list(q['bindings'].values())+q['reused_assets']:support.exact(r)
 need(Path(__file__).resolve()==Path(q['bindings']['worker']['path']),'worker bytes')
 out=support.clean(q['output']);need(out.parent.is_dir() and not os.path.lexists(out),'fresh output')
 res=dict(identity=i,resources=q['resources'],output=str(out));support.resources(res,out,initial=True)
 # Whole remaining matrix must still fit the frozen deadline, retaining audit reserve.
 group=json.loads(support.exact(q['bindings']['group_budget']).read_bytes());disk=os.statvfs(out.parent)
 group_feasible(group,disk.f_bavail*disk.f_frsize,time.time())
 validate_handoff(q,json.loads(support.exact(q['bindings']['C_cleanup_receipt']).read_bytes()))
 sys.addaudithook(project_file_guard(q,out))
 q['request_sha256_runtime']=a.request_sha256
 for k,v in q['parent']['environment'].items():os.environ[k]=str(v)
 out.mkdir()
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):
  f=out/k;f.mkdir();os.environ[k]=str(f)
 lock=threading.Lock();stop=threading.Event();begun=time.monotonic();latest=dict(counts={},phase='setup')
 def emit(r):
  with lock:
   if 'counts' in r:latest['counts']=r['counts']
   if 'phase' in r:latest['phase']=r['phase']
   with (out/'events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(r,allow_nan=False)+'\n')
 def sample(peak=None):
  need(time.monotonic()-begun<=q['resources']['wall_seconds'],'wall cap');emit(dict(event='resource',torch_peak_allocated_bytes=peak,**support.resources(res,out)))
 def failure(tb,status='FAILED_STOP_NO_RETRY'):
  r=dict(status=status,request_sha256=a.request_sha256,traceback=tb,counts=latest['counts'],phase=latest['phase'],seconds=time.monotonic()-begun)
  try:
   with (out/'failure.json').open('x',encoding='utf-8') as f:json.dump(r,f,indent=2,allow_nan=False)
  except FileExistsError:pass
  return r
 def monitor():
  while not stop.wait(2):
   try:sample()
   except Exception:failure(traceback.format_exc(),'RESOURCE_FAILED_STOP');os._exit(29)
 thread=threading.Thread(target=monitor,daemon=True);thread.start();code=1
 try:
  sys.path.insert(0,q['parent']['site_packages'])
  imports=load('ncp_source_only_project_imports_v1',support.exact(q['bindings']['source_loader']),q['bindings']['source_loader'])
  _SOURCE_ONLY_POLICY=imports.install(q)
  emit(dict(event='source_only_import_policy_installed',**_SOURCE_ONLY_POLICY.summary()))
  result=run(q,support,out,emit,sample);result.update(request_sha256=a.request_sha256,seconds=time.monotonic()-begun)
  stop.set();thread.join(20);need(not thread.is_alive(),'monitor ended before completion')
  with (out/'completion.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
  code=0
 except BaseException:emit(dict(event='failure',**failure(traceback.format_exc())))
 finally:
  stop.set();thread.join(20)
  if _SOURCE_ONLY_POLICY is not None:
   emit(dict(event='source_only_import_summary',**_SOURCE_ONLY_POLICY.summary()))
   _SOURCE_ONLY_POLICY.close();_SOURCE_ONLY_POLICY=None
 return code
if __name__=='__main__':raise SystemExit(main())
