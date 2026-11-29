"""SBC N/S deployment only.128 real full forwards, zero losses/backward/updates."""
import argparse,gc,hashlib,importlib.util,json,os,socket,sys,threading,time,traceback
from pathlib import Path

def need(ok,why):
 if not ok:raise ValueError(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def exact(r):
 p=Path(r['path']);need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_size==r['bytes'] and digest(p.read_bytes())==r['sha256'],'exact source '+str(p));return p
def load(name,rec):
 p=exact(rec);s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def control(p,h):
 p=Path(p);need(p.resolve(strict=True)==p and p.stat().st_size<=2097152 and digest(p.read_bytes())==h,'exact control');return json.loads(p.read_bytes())
def authorize(q,h,a,ah,r):
 need(q['schema']=='bcsp-sbc-deployment128-v1' and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized'] and q['arms']==['N','S'] and q['counts']==dict(forward=128,warmup_forward=8,measured_forward=120,loss=0,backward=0,optimizer_step=0,extra_FC_replay=0),'exact128 contract')
 need(a==dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=a.get('user_authorization_text')) and isinstance(a['user_authorization_text'],str) and h in a['user_authorization_text'],'single exact authorization')
 need(r==dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah),'one-way runtime')
def run(q,scope,support,out,emit,sample):
 nw=load('sbc_timing_native525',q['bindings']['native525']);sys.addaudithook(nw.data_boundary(scope,out))
 native=load('sbc_timing_native',q['bindings']['native']);constructor=load('sbc_timing_constructor',q['bindings']['constructor'])
 core=load('sbc_timing_core',q['bindings']['core']);parent=q['parent'];parent['identity'].update(q['identity'])
 torch,np,helper,_=native.prepare_models(parent,support);helper._MONITOR=None;torch.cuda.init()
 fc=load('sbc_timing_fc',q['bindings']['capture']);models={};before={};setup={}
 for arm in ('N','S'):
  start=time.perf_counter();models[arm]=nw.construct_load(torch,helper,constructor,support,parent,scope,arm,fc);setup[arm]=dict(CPU_construct_load_seconds=time.perf_counter()-start,parameters=sum(p.numel() for p in models[arm].parameters()))
 before={a:fc.fingerprint(m) for a,m in models.items()}
 need(set(before['N']['state'])==set(before['S']['state']),'same tensor structure')
 inputs={r['case_id']:torch.from_numpy(nw.load_partial(np,support,r)).unsqueeze(0) for r in scope['inputs']}
 rows=core.schedule(scope['case_ids']);need(rows==scope['schedule'],'frozen full schedule');budget=core.Budget(rows);saved=[];baseline={};active=None;block=None;residency=[];begin=time.monotonic()
 try:
  for row in rows:
   if row['block']!=block:
    if active is not None:models[active].to('cpu');gc.collect();torch.cuda.empty_cache()
    need(all(p.device.type=='cpu' for m in models.values() for p in list(m.parameters())+list(m.buffers())),'one GPU resident model only')
    t=time.perf_counter();active=row['arm'];block=row['block'];models[active].to('cuda:0');torch.cuda.synchronize(0);residency.append(dict(block=block,arm=active,path=row['path'],excluded_GPU_model_transfer_seconds=time.perf_counter()-t))
   model=models[active];need(all(not m.training for m in model.modules()) and all(not p.requires_grad for p in model.parameters()),'frozen eval graph');helper.assert_numeric(torch)
   budget.claim(row);emit(dict(event='forward_claim',**row))
   result,measured=core.measure(torch,model,inputs[row['case_id']],row['path'])
   need(isinstance(result,(tuple,list)) and len(result)==2,'native two-output graph')
   output={}
   for k,v,shape in zip(('coarse','prediction'),result,((1,256,3),(1,8192,3))):
    need(tuple(v.shape)==shape and v.dtype==torch.float32,'native output shape/dtype');a=v.detach().cpu().contiguous().numpy().copy();need(np.isfinite(a).all(),'finite native output');output[k]=a
   key=(active,row['case_id']);first=baseline.setdefault(key,output)
   numerical={k:float(np.abs(output[k].astype(np.float64)-first[k].astype(np.float64)).max()) for k in output};need(max(numerical.values())<=1e-6,'fixed repeated-native numerical bound')
   peer=baseline.get(('S' if active=='N' else 'N',row['case_id']))
   if peer is not None:need(float(np.abs(output['coarse'].astype(np.float64)-peer['coarse'].astype(np.float64)).max())<=1e-6,'fixed N/S coarse identity')
   record=dict(row,**measured,output_sha256={k:digest(v.tobytes()) for k,v in output.items()},repeat_max_abs_normalized=numerical,post_forward_resources=sample(measured['peak_allocated_bytes']))
   with (out/'measurements.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record,allow_nan=False)+'\n')
   saved.append(record);emit(dict(event='forward_complete',index=row['index']));del result,output
  budget.finish()
 finally:
  if active is not None:models[active].to('cpu');gc.collect();torch.cuda.empty_cache()
 after={a:fc.fingerprint(m) for a,m in models.items()};need(before==after,'model/buffers/modes/flags/RNG unchanged')
 with (out/'model_state_fingerprints.json').open('x',encoding='utf-8') as f:json.dump(dict(before=before,after=after,setup=setup,residency= residency,actual_forwards=budget.used,seconds=time.monotonic()-begin),f)
 return core.summarize(np,saved)
def check_deadline(q,now=None):
 from datetime import datetime
 deadline=datetime.fromisoformat(q['hard_deadline_UTC']).timestamp()
 need((time.time() if now is None else now)+q['resources']['wall_seconds']<=deadline,'original matrix deadline with full timing budget')
def main():
 p=argparse.ArgumentParser()
 for k in ('request','request-sha256','authorization','authorization-sha256','runtime','runtime-sha256'):p.add_argument('--'+k,required=True)
 a=p.parse_args();q=control(a.request,a.request_sha256);authorize(q,a.request_sha256,control(a.authorization,a.authorization_sha256),a.authorization_sha256,control(a.runtime,a.runtime_sha256))
 i=q['identity'];need((socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),os.environ.get('CUDA_VISIBLE_DEVICES'))==(i['hostname'],i['uid'],i['python_realpath'],i['gpu_uuid']),'exact runtime identity');need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated runtime')
 support=load('sbc_timing_support',q['parent']['p2_support'])
 for r in list(q['bindings'].values())+q['reused_assets']:support.exact(r)
 check_deadline(q)
 scope=json.loads(support.exact(q['bindings']['scope']).read_bytes());core=load('sbc_timing_scope_core',q['bindings']['core'])
 need(scope['schedule']==core.schedule(scope['case_ids']) and scope['counts']==q['counts']==core.COUNTS,'frozen schedule')
 fold=json.loads(support.exact(q['parent']['fold']).read_bytes())['folds']['D'];need(set(scope['case_ids'])<=set(fold['train_case_ids']) and not set(scope['case_ids'])&set(fold['dev_case_ids']),'training cases only')
 out=support.clean(q['output']);need(out.parent.is_dir() and not os.path.lexists(out),'fresh output');res=dict(identity=i,resources=q['resources']);support.resources(res,out,initial=True)
 out.mkdir()
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):(out/k).mkdir();os.environ[k]=str(out/k)
 for n in ('events.jsonl','resources.jsonl','measurements.jsonl'):(out/n).open('x').close()
 start=time.monotonic();lock=threading.Lock();stop=threading.Event()
 def emit(row):
  with lock:
   with (out/'events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(row)+'\n')
 def sample(peak=None):
  need(time.monotonic()-start<=q['resources']['wall_seconds'],'wall budget')
  if peak is not None:need(peak<=q['resources']['torch_peak_bytes'],'torch peak budget')
  r=dict(seconds=time.monotonic()-start,**support.resources(res,out),torch_peak_allocated_bytes=peak)
  with lock:
   with (out/'resources.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(r)+'\n')
  return r
 def monitor():
  while not stop.wait(2):
   try:sample()
   except BaseException:
    with (out/'failure.json').open('x',encoding='utf-8') as f:json.dump(dict(status='RESOURCE_FAILED_STOP',traceback=traceback.format_exc()),f)
    os._exit(29)
 thread=threading.Thread(target=monitor,daemon=True)
 try:
  with (out/'started.json').open('x',encoding='utf-8') as f:json.dump(dict(request_sha256=a.request_sha256,counts=q['counts'],identity=i),f)
  thread.start();sys.path.insert(0,q['parent']['site_packages']);summary=run(q,scope,support,out,emit,sample);stop.set();thread.join(20);need(not thread.is_alive(),'resource writer ended')
  with (out/'timing_summary.json').open('x',encoding='utf-8') as f:json.dump(summary,f,allow_nan=False,indent=2)
  with (out/'completion.json').open('x',encoding='utf-8') as f:json.dump(dict(status='DEPLOYMENT128_COMPLETE_AWAITING_FORMAL_FREEZE',request_sha256=a.request_sha256,counts=q['counts'],seconds=time.monotonic()-start,original_training_to_inference_same_GPU_criterion_met=False),f)
  return 0
 except BaseException:
  stop.set()
  if thread.is_alive():thread.join(20)
  with (out/'failure.json').open('x',encoding='utf-8') as f:json.dump(dict(status='FAILED_STOP_NO_RETRY',traceback=traceback.format_exc()),f)
  return 1
if __name__=='__main__':raise SystemExit(main())
