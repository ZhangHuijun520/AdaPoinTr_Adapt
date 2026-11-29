"""Dedicated cache-only amended P1 entry. Requires a future separately authorized request."""
import argparse,hashlib,importlib.util,json,os,random,socket,sys,threading,time,traceback
from pathlib import Path
COUNTS=dict(full_forward=0,native_FC_calls=0,extra_FC_forward=28,autograd_grad=13,backward=28,optimizer_step=0)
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
 need(q['schema']=='bcsp-sbc-p1-pcap-continuation-v1' and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized'] and not q['training_authorized'],'new pending amended request')
 need(a==dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=a.get('user_authorization_text')) and isinstance(a['user_authorization_text'],str) and h in a['user_authorization_text'],'separate full hash authorization')
 need(r==dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah),'one-way runtime')
def validate(q,budget,cal):
 need(q['counts']==COUNTS and budget['new_call_limits']==COUNTS,'new exact zero-full budget')
 need(budget['consumed']==dict(full_forward=335,native_FC_calls=335,extra_FC_forward=22,autograd_grad=23,backward=0,optimizer_step=0),'do not reset consumed budget')
 need(budget['new_cumulative_limits']==dict(full_forward=335,native_FC_calls=335,extra_FC_forward=50,autograd_grad=36,backward=28,optimizer_step=0),'explicit cumulative ceilings')
 expected=[dict(call=a*7+i+1,arm=arm,repeat=i,phase='warmup' if i<2 else 'measurement',full_forward=0,extra_FC_forward=1,autograd_grad=(4 if arm=='R' else 3) if i==0 else 0,backward=1,optimizer_step=0) for a,arm in enumerate(('R','H','B','S')) for i in range(7)]
 need(budget['schedule']==expected,'exact arm/repeat schedule')
 need(q['timing_batch']==budget['first_batch_fixed']==cal['records'][0]['batch'] and len(q['timing_batch'])==len(set(q['timing_batch']))==8,'frozen first mixed B8')
 need([r['case_id'] for r in q['cases']]==q['timing_batch'] and len(cal['records'])==5,'eight read inputs, old five scalar batches')
 need(q['model_seed']==2026112102 and q['head_seed']==2026112402,'same mother construction seeds')
 need(q['parent']['environment']['CUDA_VISIBLE_DEVICES']==q['identity']['gpu_uuid'],'same current GPU selector')
 need(q['resources']['wall_seconds']==1800 and q['resources']['torch_peak_bytes']==20*1024**3,'unchanged resource limits')
 need(q['old_request_sha256']=='84a5e35eeb6a2b9f6bd747b224a5c714306650c0ee3e781ce36e7bef63d3707c','old failed request provenance')
def run(q,support,out,emit,sample):
 budget=json.loads(support.exact(q['bindings']['budget']).read_bytes());cal=json.loads(support.exact(q['bindings']['calibration']).read_bytes());validate(q,budget,cal)
 native=load('sbc_amended_native',support.exact(q['bindings']['native']));constructor=load('sbc_amended_constructor',support.exact(q['bindings']['constructor']))
 parent=q['parent'];parent['identity'].update(q['identity']);torch,np,helper,_=native.prepare_models(parent,support);helper._MONITOR=None
 fc=load('sbc_amended_fc',support.exact(q['bindings']['capture']));loss=load('sbc_amended_loss',support.exact(q['bindings']['loss']));core=load('sbc_amended_core',support.exact(q['bindings']['core']))
 random.seed(2026112807);np.random.seed(2026112807);torch.manual_seed(2026112807)
 emit(dict(event='construction_begin',full_forward=0,model_seed=q['model_seed'],head_seed=q['head_seed']))
 model,_=constructor.build_model(parent,support,torch,helper,q['model_seed'],q['head_seed'])
 state=torch.load(support.exact(q['checkpoint']),map_location='cpu',weights_only=True);model.load_state_dict(state['base_model'],strict=True);del state
 model.eval().to('cuda:0')
 for p in model.parameters():p.requires_grad_(False)
 ch=sys.modules.get('extensions.chamfer_dist');need(ch is not None and str(Path(ch.__file__).resolve())==q['chamfer']['path'],'actual Chamfer import');support.exact(q['chamfer'])
 bridge=loss.FrozenChamferBridge(ch);arrays={};records={r['case_id']:r for r in q['cases']};peak=[0]
 for cid,r in records.items():
  with np.load(support.exact(r['cache']),allow_pickle=False) as z:row={k:z[k].copy() for k in ('H','Q','P0')}
  with np.load(support.exact(r['point']),allow_pickle=False) as z:row['G']=z['implant'].copy()
  with np.load(support.exact(r['labels']),allow_pickle=False) as z:row['labels']=z['labels_G'].copy()
  need(row['H'].shape==(256,384) and row['Q'].shape==(256,3) and row['P0'].shape==row['G'].shape==(8192,3),'frozen cached FC layout')
  need(all(row[k].dtype==np.float32 for k in ('H','Q','P0','G')) and row['labels'].dtype==np.uint8 and all(np.isfinite(v).all() for v in row.values()),'finite typed cache')
  need(hashlib.sha256(row['G'].tobytes()).hexdigest()==r['target_sha256'] and hashlib.sha256(row['labels'].tobytes()).hexdigest()==r['labels_array_sha256'],'ordered GT/region identity');arrays[cid]=row
 class Ops:
  def batch(self,ids):
   need(ids==q['timing_batch'],'only fixed B8 batch')
   b={k:torch.from_numpy(np.stack([arrays[c][k] for c in ids])).cuda() for k in ('H','Q','P0','G','labels')}
   b['scale']=torch.tensor([records[c]['scale'] for c in ids],device='cuda',dtype=torch.float32)
   b['region_records']=[dict(case_id=c,target_sha256=records[c]['target_sha256'],labels_sha256=records[c]['labels_array_sha256']) for c in ids];return b
  def synchronize(self):torch.cuda.synchronize(0)
  def time(self):return time.perf_counter()
  def reset_peak(self):peak[0]=max(peak[0],torch.cuda.max_memory_allocated(0));torch.cuda.reset_peak_memory_stats(0)
  def peak(self):return torch.cuda.max_memory_allocated(0)
  def free_bytes(self):return torch.cuda.mem_get_info(0)[0]
 def checked_sample():
  peak[0]=max(peak[0],torch.cuda.max_memory_allocated(0));need(peak[0]<=q['resources']['torch_peak_bytes'],'global actual peak');sample(peak[0])
 def original(c,p,g):
  a,b=model.get_loss((c,c[:,:0],p[:,:0],p),g,0);return a+b
 result=core.run(torch,np,model,fc,loss,bridge,cal['records'],q['timing_batch'],Ops(),original,emit,checked_sample)
 result['torch_peak_allocated_bytes_all_phases']=peak[0];return result
def main():
 p=argparse.ArgumentParser()
 for k in ('request','request-sha256','authorization','authorization-sha256','runtime','runtime-sha256'):p.add_argument('--'+k,required=True)
 a=p.parse_args();q=control(a.request,a.request_sha256);authorize(q,a.request_sha256,control(a.authorization,a.authorization_sha256),a.authorization_sha256,control(a.runtime,a.runtime_sha256))
 need([a.request,a.authorization,a.runtime]==q['control_paths'],'fresh exact controls')
 i=q['identity'];need((socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),os.environ.get('CUDA_VISIBLE_DEVICES'))==(i['hostname'],i['uid'],i['python_realpath'],i['gpu_uuid']),'runtime identity')
 need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated Python')
 s=q['parent']['p2_support'];need(sha(s['path'])==s['sha256'],'frozen resource helper');support=load('sbc_amended_support',s['path'])
 for b in list(q['bindings'].values())+q['reused_assets']:support.exact(b)
 need(Path(__file__).resolve()==Path(q['bindings']['worker']['path']),'entry source identity')
 validate(q,json.loads(support.exact(q['bindings']['budget']).read_bytes()),json.loads(support.exact(q['bindings']['calibration']).read_bytes()))
 out=support.clean(q['output']);need(out.parent.is_dir() and not os.path.lexists(out),'fresh output')
 res=dict(identity=i,resources=q['resources'],output=str(out));support.resources(res,out,initial=True)
 for k,v in q['parent']['environment'].items():os.environ[k]=str(v)
 need(os.environ['CUDA_VISIBLE_DEVICES']==i['gpu_uuid'],'GPU environment not overwritten');out.mkdir()
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):
  f=out/k;f.mkdir();os.environ[k]=str(f)
 lock=threading.Lock();stop=threading.Event();begun=time.monotonic();latest=dict(counts={k:0 for k in COUNTS},phase='authorized_preconstruction',terminal=None)
 def emit(r):
  with lock:
   if 'counts' in r:latest['counts']=dict(r['counts'])
   if 'phase' in r:latest['phase']=r['phase']
   if r['event'] in ('terminal_state','terminal_state_capture_failed'):latest['terminal']=r
   with (out/'events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(r,allow_nan=False)+'\n')
 def failure_file(status,tb):
  record=dict(status=status,request_sha256=a.request_sha256,traceback=tb,seconds=time.monotonic()-begun,counts=latest['counts'],phase=latest['phase'],terminal_state=latest['terminal'])
  try:
   with (out/'failure.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2,allow_nan=False)
  except FileExistsError:pass
  return record
 def sample(peak=None):
  need(time.monotonic()-begun<=q['resources']['wall_seconds'],'wall budget');emit(dict(event='resource',torch_peak_allocated_bytes=peak,**support.resources(res,out)))
 def monitor():
  while not stop.wait(2):
   try:sample()
   except Exception:
    tb=traceback.format_exc();failure_file('RESOURCE_FAILED_STOP_NO_RETRY',tb);emit(dict(event='resource_failure',traceback=tb));os._exit(29)
 thread=threading.Thread(target=monitor,daemon=True);thread.start();code=1
 try:
  sys.path.insert(0,q['parent']['site_packages']);result=run(q,support,out,emit,sample);result.update(request_sha256=a.request_sha256,seconds=time.monotonic()-begun)
  with (out/'completion.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
  code=0
 except BaseException:
  tb=traceback.format_exc();emit(dict(event='failure',**failure_file('FAILED_STOP_NO_RETRY',tb)))
 finally:stop.set();thread.join(20)
 return code
if __name__=='__main__':raise SystemExit(main())
