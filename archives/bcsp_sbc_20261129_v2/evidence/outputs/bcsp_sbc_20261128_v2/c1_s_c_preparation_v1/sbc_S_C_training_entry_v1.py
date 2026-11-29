"""SBC S_C only: fixed cached FC780 warm-start, no full forward or evaluation."""
import argparse,hashlib,importlib.util,json,os,random,socket,sys,threading,time,traceback
from pathlib import Path
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def control(p,h):
 p=Path(p);need(p.resolve(strict=True)==p and p.stat().st_size<=2097152 and sha(p)==h,'exact control');return json.loads(p.read_bytes())
def authorize(q,h,a,ah,r):
 need(q['schema']=='bcsp-sbc-S-C-FC780-training-v1' and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized'],'new pending S training request')
 need(a==dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=a.get('user_authorization_text')) and isinstance(a['user_authorization_text'],str) and h in a['user_authorization_text'],'separate exact hash authorization')
 need(r==dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah),'runtime binding')
def group_feasible(group,free_bytes,now):
 from datetime import datetime
 deadline=datetime.fromisoformat(group['time_budget']['hard_deadline_UTC']).timestamp()
 need(now+group['time_budget']['total_remaining_phase_seconds']<=deadline,'whole matrix deadline feasibility')
 need(free_bytes>=group['resource_budget']['conservative_total_remaining_storage_bytes'],'whole matrix storage feasibility')
def validate(q,contract,order,assets):
 need(q['fold']==contract['fold']==order['fold']==assets['fold']=='C' and q['mother_seed']==contract['mother_seed']==2026112101,'C fold/seed binding')
 need(q['checkpoint']['sha256']=='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022','C mother binding')
 refs={r['case_id']:r for r in assets['cases']};keys=[]
 for row in order['steps']:
  values=[dict(case_id=cid,source_id=refs[cid]['source_id'],cache=refs[cid]['cache']['sha256'],H=refs[cid]['array_hashes']['H'],Q=refs[cid]['array_hashes']['Q'],G=refs[cid]['target_sha256'],labels=refs[cid]['labels_array_sha256']) for cid in row['case_ids']]
  keys.append(hashlib.sha256(json.dumps(values,sort_keys=True,separators=(',',':')).encode()).hexdigest())
 need(len(keys)==780 and keys==order['batch_content_sha256_by_step'],'C per-batch frozen content keys')
 need(q['arm']=='S' and q['counts']==dict(full_forward=0,FC_forward=780,loss=780,backward=780,optimizer_step=780,autograd_grad=10,exposures=6240,dropped_positions=60),'S only780 contract')
 need(contract['updates_each']==780 and contract['batch']==8 and contract['epochs']==20 and contract['trainable_parameters']==442976,'unchanged shared matrix')
 need(contract['optimizer']==dict(name='AdamW',lr=3e-5,betas=[.9,.999],eps=1e-8,weight_decay=.01,clip_max_norm=10.,groups=1,parameter_tensors=4,lr_schedule='constant'),'optimizer exact')
 need([r['case_id'] for r in assets['cases']]==order['canonical_case_ids'] and len(assets['cases'])==315,'training-only315')
 need(q['parent']['environment']['CUDA_VISIBLE_DEVICES']==q['identity']['gpu_uuid'],'GPU environment')
 need(q['resources']['wall_seconds']==1800 and q['resources']['torch_peak_bytes']==20*1024**3,'resource limits')
def validate_pair(q,credentials,initial):
 need(set(credentials)=={'R','H','B'},'all R/H/B frozen credentials')
 for arm,credential in credentials.items():
  need(credential['status']==arm+'_C_FROZEN_CREDENTIAL_FOR_NEXT_PAIRED_ARM_PREPARATION','frozen '+arm+' pairing credential')
  need(q['checkpoint']==credential['mother'] and q['checkpoint']!=credential['final_checkpoint'],'restart common mother, not trained '+arm)
  for k in ('initial','order','lambdas'):need(q['bindings'][k]==credential[k],'same paired '+k)
  need(q['paired_'+arm+'_request_sha256']==credential['request_sha256'] and q['paired_'+arm+'_checkpoint']==credential['final_checkpoint'],'exact frozen '+arm+' evidence')
 need(credentials['R']['next_arm']=='H' and credentials['H']['next_arm']=='B' and credentials['B']['next_arm']=='S','unchanged matrix order')
 need(initial['starting_RNG_sha256']==q['common_start']['initial']['starting_RNG_sha256'],'paired starting RNG')
 need(q['common_start']['active_coefficient']==0.00398726344172444,'fixed band coefficient')

def load_training_rows(cases,support,np):
 arrays={}
 for r in cases:
  need(r['case_id'] not in arrays,'unique training cases')
  with np.load(support.exact(r['cache']),allow_pickle=False) as z:row={k:z[k].copy() for k in ('H','Q')}
  with np.load(support.exact(r['point']),allow_pickle=False) as z:row['G']=z['implant'].copy()
  with np.load(support.exact(r['labels']),allow_pickle=False) as z:row['labels']=z['labels_G'].copy()
  need(row['H'].shape==(256,384) and row['Q'].shape==(256,3) and row['G'].shape==(8192,3),'cached shape')
  need(all(row[k].dtype==np.float32 and np.isfinite(row[k]).all() for k in ('H','Q','G')),'finite FP32 cached training data')
  for k in ('H','Q'):need(hashlib.sha256(row[k].tobytes()).hexdigest()==r['array_hashes'][k],'actual cached input rows')
  need(hashlib.sha256(row['G'].tobytes()).hexdigest()==r['target_sha256'],'ordered training GT')
  need(row['labels'].dtype==np.uint8 and row['labels'].shape==(8192,) and set(np.unique(row['labels']))=={0,1},'uint8 E0/J1 labels')
  need(hashlib.sha256(row['labels'].tobytes()).hexdigest()==r['labels_array_sha256'],'ordered region labels')
  need(isinstance(r['scale'],(float,int)) and np.isfinite(r['scale']) and r['scale']>0,'frozen C-only positive scale')
  row['scale']=np.asarray(r['scale'],dtype=np.float32)
  need(row['scale'].shape==() and np.isfinite(row['scale']) and row['scale']>0,'finite FP32 physical scale')
  arrays[r['case_id']]=row
 return arrays

def batch_from_rows(torch,np,arrays,records,ids,device):
 need(len(ids)==len(set(ids))==8 and all(c in arrays and c in records for c in ids),'exact batch8 identities')
 for c in ids:need(arrays[c]['scale'].tobytes()==np.asarray(records[c]['scale'],dtype=np.float32).tobytes(),'frozen case scale binding')
 b={k:torch.from_numpy(np.stack([arrays[c][k] for c in ids])).to(device) for k in ('H','Q','G','scale','labels')}
 need(b['scale'].shape==(8,) and not b['scale'].requires_grad and bool(torch.isfinite(b['scale']).all()) and bool((b['scale']>0).all()),'batch scale positive finite')
 b['region_records']=[dict(case_id=c,target_sha256=records[c]['target_sha256'],labels_sha256=records[c]['labels_array_sha256']) for c in ids]
 return b

def run(q,support,out,emit,sample):
 contract=json.loads(support.exact(q['bindings']['contract']).read_bytes());order=json.loads(support.exact(q['bindings']['order']).read_bytes());assets=json.loads(support.exact(q['bindings']['assets']).read_bytes())
 initial=json.loads(support.exact(q['bindings']['initial']).read_bytes());lambdas=json.loads(support.exact(q['bindings']['lambdas']).read_bytes());validate(q,contract,order,assets)
 credentials={a:json.loads(support.exact(q['bindings'][a+'_credential']).read_bytes()) for a in ('R','H','B')};validate_pair(q,credentials,initial)
 native=load('sbc_SD_native',support.exact(q['bindings']['native']));constructor=load('sbc_SD_constructor',support.exact(q['bindings']['constructor']));parent=q['parent'];parent['identity'].update(q['identity'])
 torch,np,helper,_=native.prepare_models(parent,support);helper._MONITOR=None
 fc=load('sbc_SD_fc',support.exact(q['bindings']['capture']));loss=load('sbc_SD_loss',support.exact(q['bindings']['loss']));adapter=load('sbc_SD_adapter',support.exact(q['bindings']['adapter']));core=load('sbc_SD_core',support.exact(q['bindings']['core']))
 random.seed(2026112807);np.random.seed(2026112807);torch.manual_seed(2026112807)
 model,_=constructor.build_model(parent,support,torch,helper,2026112101,2026112402)
 ck=torch.load(support.exact(q['checkpoint']),map_location='cpu',weights_only=True)
 need(ck.get('scq_prime_run_identity')==dict(variant='A',fold='C',seed=2026112101) and ck.get('epoch')==99 and ck.get('updates')==3900,'C mother checkpoint metadata')
 model.load_state_dict(ck['base_model'],strict=True);del ck
 model.eval().to('cuda:0')
 for p in model.parameters():p.requires_grad_(False)
 ch=sys.modules.get('extensions.chamfer_dist');need(ch is not None and str(Path(ch.__file__).resolve())==q['chamfer']['path'],'actual frozen Chamfer');support.exact(q['chamfer']);bridge=loss.FrozenChamferBridge(ch)
 arrays=load_training_rows(assets['cases'],support,np);records={r['case_id']:r for r in assets['cases']}
 class Ops:
  def batch(self,ids):return batch_from_rows(torch,np,arrays,records,ids,'cuda:0')
 def checked_sample():
  peak=torch.cuda.max_memory_allocated(0);need(peak<=q['resources']['torch_peak_bytes'],'torch peak');sample(peak)
 def checkpoint(name,payload):
  path=out/name
  with path.open('xb') as f:torch.save(payload,f);f.flush();os.fsync(f.fileno())
  return dict(file=name,bytes=path.stat().st_size,sha256=sha(path))
 def save_initial(m,opt,before):
  record=checkpoint('initial-FC-state.pth',dict(FC={n:t.detach().cpu().clone() for n,t in m.state_dict().items() if n in fc.FC_SHAPES},optimizer=opt.state_dict(),
    torch_CPU_RNG=torch.get_rng_state(),torch_CUDA_RNG=[s.cpu() for s in torch.cuda.get_rng_state_all()],python_RNG=random.getstate(),
    numpy_RNG=dict(algorithm=np.random.get_state()[0],keys=np.random.get_state()[1].tolist(),position=np.random.get_state()[2],has_gauss=np.random.get_state()[3],cached_gaussian=np.random.get_state()[4]),
    mother=q['checkpoint'],fingerprint=before,request_sha256=q['request_sha256_runtime']))
  emit(dict(event='initial_checkpoint',record=record))
 def save_final(m,opt,counts,after):
  return checkpoint('ckpt-last.pth',dict(base_model={n:t.detach().cpu().clone() for n,t in m.state_dict().items()},optimizer=opt.state_dict(),
   step=780,epoch=19,arm='S',fold='C',counts=counts,request_sha256=q['request_sha256_runtime'],fingerprint=after))
 return core.run(torch,model,fc,loss,bridge,adapter.FCOnlyAdapter,'S',order,initial,lambdas,Ops(),emit,checked_sample,save_initial,save_final)
def main():
 p=argparse.ArgumentParser()
 for k in ('request','request-sha256','authorization','authorization-sha256','runtime','runtime-sha256'):p.add_argument('--'+k,required=True)
 a=p.parse_args();q=control(a.request,a.request_sha256);authorize(q,a.request_sha256,control(a.authorization,a.authorization_sha256),a.authorization_sha256,control(a.runtime,a.runtime_sha256))
 need([a.request,a.authorization,a.runtime]==q['control_paths'],'exact controls')
 i=q['identity'];need((socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),os.environ.get('CUDA_VISIBLE_DEVICES'))==(i['hostname'],i['uid'],i['python_realpath'],i['gpu_uuid']),'runtime identity')
 need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated Python')
 s=q['parent']['p2_support'];need(sha(s['path'])==s['sha256'],'resource helper');support=load('sbc_SD_support',s['path'])
 for r in list(q['bindings'].values())+q['reused_assets']:support.exact(r)
 need(Path(__file__).resolve()==Path(q['bindings']['worker']['path']),'worker bytes')
 contract=json.loads(support.exact(q['bindings']['contract']).read_bytes());order=json.loads(support.exact(q['bindings']['order']).read_bytes());assets=json.loads(support.exact(q['bindings']['assets']).read_bytes());validate(q,contract,order,assets)
 out=support.clean(q['output']);need(out.parent.is_dir() and not os.path.lexists(out),'fresh output')
 res=dict(identity=i,resources=q['resources'],output=str(out));support.resources(res,out,initial=True)
 # Whole remaining matrix must still fit the frozen deadline, retaining audit reserve.
 group=json.loads(support.exact(q['bindings']['group_budget']).read_bytes());disk=os.statvfs(out.parent)
 group_feasible(group,disk.f_bavail*disk.f_frsize,time.time())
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
  sys.path.insert(0,q['parent']['site_packages']);result=run(q,support,out,emit,sample);result.update(request_sha256=a.request_sha256,seconds=time.monotonic()-begun)
  stop.set();thread.join(20);need(not thread.is_alive(),'monitor ended before completion')
  with (out/'completion.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
  code=0
 except BaseException:emit(dict(event='failure',**failure(traceback.format_exc())))
 finally:stop.set();thread.join(20)
 return code
if __name__=='__main__':raise SystemExit(main())
