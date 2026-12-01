"""NCP five-arm Native inference only:525 full forwards,no replay/loss/update."""
import argparse,gc,hashlib,importlib.util,json,os,random,socket,sys,tarfile,threading,time,traceback
from contextlib import ExitStack
from pathlib import Path
ARMS=('N','R','S','K','T')
COUNTS=dict(forward=525,loss=0,backward=0,optimizer_steps=0,BNCal=0,warmup=0,TTA=0,scoring=0,extra_FC_replay=0)
def need(ok,why):
 if not ok:raise ValueError(why)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
_SOURCE_POLICY=None
def load(name,p):
 if _SOURCE_POLICY is not None:return _SOURCE_POLICY.load(name,p)
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;exec(compile(Path(p).read_bytes(),str(p),'exec'),m.__dict__);return m
def control(p,h):
 p=Path(p);need(p.resolve(strict=True)==p and p.stat().st_size<=2097152 and sha(p)==h,'exact control');return json.loads(p.read_bytes())
def authorize(q,h,a,ah,r):
 need(q['schema']=='bcsp-ncp-C-native525-v1' and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized'] and q['counts']==COUNTS and q['arms']==list(ARMS),'new Native525 request')
 need(a==dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=a.get('user_authorization_text')) and isinstance(a['user_authorization_text'],str) and h in a['user_authorization_text'],'exact single authorization')
 need(r==dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah),'exact runtime')
def validate_scope(scope,fold,manifest):
 d=fold['folds']['C'];ids=d['dev_case_ids'];indexed={r['case_id']:r for r in manifest}
 need(scope['arms']==list(ARMS) and scope['counts']==COUNTS and scope['fold']=='C' and scope['case_ids']==ids and len(ids)==len(set(ids))==105,'105 fixed development cases')
 need(len(d['dev_sources'])==21 and not set(ids)&set(d['train_case_ids']) and not set(d['dev_sources'])&set(d['train_sources']),'source separated C split')
 need(len(scope['inputs'])==105 and len(indexed)==len(manifest)==420,'exact population')
 for row in scope['inputs']:
  old=indexed[row['case_id']];need(row['source_id']==old['source_id'] in d['dev_sources'] and row['input']['sha256']==old['sha256'] and row['normalization']==old['normalization'] and old['normalization_source']=='defective_bbox','frozen C-only input frame')
 need(scope['schedule']==[dict(index=i*105+j+1,arm=a,case_id=c) for i,a in enumerate(ARMS) for j,c in enumerate(ids)],'exact prediction schedule')
 need([r['case_id'] for r in scope['inputs']]==ids and set(scope['checkpoints'])==set(ARMS),'ordered five-arm inputs/checkpoints')
 need(scope['donor_seed']==2026112101 and scope['head_seed']==2026112402 and scope['refinement_seed']==2026112807,'frozen seeds')
def validate_checkpoint(ck,arm,scope):
 need(arm in ARMS and isinstance(ck,dict) and isinstance(ck.get('base_model'),dict),'Native state dictionary')
 if arm!='N':
  need(ck.get('fold')=='C' and ck.get('arm')==arm and ck.get('step')==780 and ck.get('epoch')==19 and ck.get('request_sha256')==scope['training_request_sha256'][arm] and ck.get('counts')==scope['training_counts'][arm] and ck.get('reference_index_sha256')==scope['reference_index_sha256'],'exact780 FC checkpoint identity')
 if arm=='N':
  need(ck.get('scq_prime_run_identity')==dict(variant='A',fold='C',seed=2026112101) and ck.get('epoch')==99 and ck.get('updates')==3900,'exact native C donor identity')
 # N identity is its independently audited whole-file SHA256 and full tensor map,
 # not a fabricated SBC run tag added to the original OASG checkpoint.
 return ck['base_model']
def validate_matrix(scope,matrix):
 need(matrix['status']=='NCP_FOLD_C_RS_KT_TRAINING_FREEZE_PASS' and set(matrix['arms'])=={'R','S','K','T'} and matrix['counts']['optimizer_step']==3120,'complete frozen training matrix')
 for arm in ARMS[1:]:
  row=matrix['arms'][arm];need(row['checkpoint']==scope['checkpoints'][arm] and row['request_sha256']==scope['training_request_sha256'][arm] and row['final_state_map_sha256']==scope['full_state_map_sha256'][arm] and row['counts']==scope['training_counts'][arm] and row['counts']['optimizer_step']==780,'paired matrix checkpoint '+arm)
 need(matrix['lambda_band']==0.00398726344172444 and matrix['lambda_NCP']==0.09999999403953552 and not matrix['prediction_authorized'],'unchanged frozen matrix/coefficient')
def construct_load(torch,helper,constructor,support,parent,scope,arm,fc):
 need(arm in ARMS,'known arm')
 model,_=constructor.build_model(parent,support,torch,helper,scope['donor_seed'],scope['head_seed'])
 donor=torch.load(support.exact(scope['checkpoints']['N']),map_location='cpu',weights_only=True);state=validate_checkpoint(donor,'N',scope)
 if arm!='N':
  ck=torch.load(support.exact(scope['checkpoints'][arm]),map_location='cpu',weights_only=True);trained=validate_checkpoint(ck,arm,scope)
  state=fc.merge_fc_state(state,trained)
  del ck,trained
 model.load_state_dict(state,strict=True);del donor,state
 model.eval().requires_grad_(False)
 need(sum(p.numel() for p in model.parameters())==39907012,'same complete model')
 fp=fc.fingerprint(model);digest=hashlib.sha256(json.dumps(fp['state'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
 need(digest==scope['full_state_map_sha256'][arm],'independent audited full tensor map')
 return model
def load_partial(np,support,row):
 with np.load(support.exact(row['input']),allow_pickle=False) as z:x=z['partial'].copy()
 need(x.shape==(8192,3) and x.dtype==np.float32 and np.isfinite(x).all() and hashlib.sha256(x.tobytes()).hexdigest()==row['partial_array_sha256'],'partial-only rows')
 return x
class ForwardBudget:
 def __init__(self,ids):
  need(len(ids)==len(set(ids))==105,'105 cases');self.schedule=[(a,c) for a in ARMS for c in ids];self.calls=0
 def claim(self,arm,cid):
  need(self.calls<525 and self.schedule[self.calls]==(arm,cid),'ordered525 budget');self.calls+=1;return self.calls
 def finish(self,saved):need(saved==self.calls==525,'complete525 predictions')
def observe(torch,np,native,model,x):
 cache={};calls=[0];attention=[0]
 mixers=[b.attn.mixer for b in model.base_model.encoder.blocks.blocks]
 mixers.extend(m for b in model.base_model.decoder.blocks for m in (b.self_ssm,b.cond_ssm))
 need(len({id(m) for m in mixers})==22 and all(not m.training for m in model.modules()),'Native22 eval mixers')
 def count(*unused):calls[0]+=1
 def attn(*unused):attention[0]+=1
 def reduced(m,args,out):cache['object']=out;cache['hash']=hashlib.sha256(out.detach().cpu().contiguous().numpy().tobytes()).hexdigest();cache['shape']=list(out.shape)
 def consumed(m,args):
  need(len(args)==1 and args[0] is cache.get('object') and cache['shape']==[1,256,384] and args[0].dtype==torch.float32,'actual FC input identity')
  need(hashlib.sha256(args[0].detach().cpu().contiguous().numpy().tobytes()).hexdigest()==cache['hash'],'FC input bytes');cache['consumed']=True
 with ExitStack() as stack:
  stack.callback(model.reduce_map.register_forward_hook(reduced).remove);stack.callback(model.decode_head.register_forward_pre_hook(consumed).remove)
  for m in mixers:stack.callback(m.register_forward_hook(count).remove)
  for m in model.modules():
   if isinstance(m,torch.nn.MultiheadAttention):stack.callback(m.register_forward_hook(attn).remove)
  result=native.observe_once(torch,np,model,x,'A')
 need(calls[0]==36 and attention[0]==0 and cache.get('consumed'),'one complete Native forward/no active MHA')
 need(set(result)=={'coarse','prediction','S','delta','parent_index','token_index'},'Native diagnostic keys')
 for k,shape in [('coarse',(256,3)),('prediction',(8192,3)),('S',(256,3)),('delta',(256,3))]:need(result[k].shape==shape and result[k].dtype==np.float32 and np.isfinite(result[k]).all(),'Native output '+k)
 need(np.array_equal(result['S']+result['delta'],result['coarse']) and np.array_equal(result['parent_index'],np.arange(256).repeat(32)) and np.array_equal(result['token_index'],np.arange(256)),'coarse consumer/parent-major slots')
 return result,dict(FC_input_sha256=cache['hash'],FC_input_shape=cache['shape'],FC_calls=1,SSM_calls=calls[0],MultiheadAttention_calls=attention[0])
def data_boundary(scope,out):
 read={Path(r['input']['path']) for r in scope['inputs']}|{Path(r['path']) for r in scope['checkpoints'].values()}
 owned={out/'predictions'/f'{a}_C__{c}.npz' for a in ARMS for c in scope['case_ids']}
 def audit(event,args):
  if event!='open' or isinstance(args[0],int):return
  p=Path(os.fsdecode(args[0])).absolute();write=bool(args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_APPEND|os.O_TRUNC))
  if write:need(out in p.resolve().parents,'write outside prediction output')
  if p.suffix.lower() in ('.npz','.npy','.pth','.pt','.ckpt','.nrrd','.nii','.stl','.ply') or p.name.endswith('.nii.gz'):
   need(not any(x.is_symlink() for x in (p,*p.parents)) and (p in owned or not write and p in read),'GT/label/cache/out-of-scope tensor access')
 return audit
def run(q,scope,support,out,emit,sample):
 sys.addaudithook(data_boundary(scope,out));native=load('sbc525_native',support.exact(q['bindings']['native']));constructor=load('sbc525_constructor',support.exact(q['bindings']['constructor']))
 parent=q['parent'];need(parent['identity']==q['identity'],'parent identity');torch,np,helper,_=native.prepare_models(parent,support);helper._MONITOR=None
 fc=load('sbc525_fc_boundary',support.exact(q['bindings']['capture']));partials={r['case_id']:load_partial(np,support,r) for r in scope['inputs']};budget=ForwardBudget(scope['case_ids']);saved=[];states=[]
 for arm in ARMS:
  model=construct_load(torch,helper,constructor,support,parent,scope,arm,fc).to('cuda:0');torch.cuda.reset_peak_memory_stats(0);before=fc.fingerprint(model)
  for row in scope['inputs']:
   helper.assert_numeric(torch);index=budget.claim(arm,row['case_id']);emit(dict(event='forward_claim',index=index,arm=arm,case_id=row['case_id'],counts=dict(forward=index)))
   x=torch.from_numpy(partials[row['case_id']]).unsqueeze(0).to('cuda:0');payload,diagnostic=observe(torch,np,native,model,x)
   p=out/'predictions'/f"{arm}_C__{row['case_id']}.npz"
   with p.open('xb') as f:np.savez_compressed(f,**payload)
   record=dict(index=index,arm=arm,fold='C',donor_seed=scope['donor_seed'],refinement_seed=None if arm=='N' else scope['refinement_seed'],case_id=row['case_id'],source_id=row['source_id'],normalization=row['normalization'],input_sha256=row['input']['sha256'],partial_array_sha256=row['partial_array_sha256'],checkpoint_sha256=scope['checkpoints'][arm]['sha256'],member=p.relative_to(out).as_posix(),bytes=p.stat().st_size,sha256=sha(p),**diagnostic)
   with (out/'manifest.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record)+'\n')
   saved.append(p);sample(torch.cuda.max_memory_allocated(0));del x,payload
  after=fc.fingerprint(model);need(before==after,'Native model/buffers/modes/RNG changed');states.append(dict(arm=arm,forwards=105,before=before,after=after));del model;gc.collect();torch.cuda.empty_cache()
 budget.finish(len(saved));return dict(status='NCP_NATIVE525_COMPLETE',counts=COUNTS,states=states,paired_cases=105),saved
def pack(out,saved):
 members=saved+[out/n for n in ('started.json','events.jsonl','manifest.jsonl','inference_complete.json','resources.jsonl')];need(len(members)==len(set(members))==530,'525predictions+5evidence members')
 rows=[dict(name=p.relative_to(out).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in members];archive=out/'NCP_NRSKT_C_native525.tar.gz'
 with archive.open('xb') as f,tarfile.open(fileobj=f,mode='w:gz') as t:
  for p in members:t.add(p,arcname=p.relative_to(out).as_posix(),recursive=False)
 for p,content in [(Path(str(archive)+'.sha256'),sha(archive)+'  '+archive.name+'\n')]:
  with p.open('x',encoding='ascii') as f:f.write(content)
 listing=out/'archive_members.json'
 with listing.open('x',encoding='utf-8') as f:json.dump(rows,f,indent=2)
 with Path(str(listing)+'.sha256').open('x',encoding='ascii') as f:f.write(sha(listing)+'  '+listing.name+'\n')
 return dict(name=archive.name,bytes=archive.stat().st_size,sha256=sha(archive),members=530,member_listing=listing.name,member_listing_sha256=sha(listing))
def main():
 global _SOURCE_POLICY
 p=argparse.ArgumentParser()
 for k in ('request','request-sha256','authorization','authorization-sha256','runtime','runtime-sha256'):p.add_argument('--'+k,required=True)
 a=p.parse_args();q=control(a.request,a.request_sha256);authorize(q,a.request_sha256,control(a.authorization,a.authorization_sha256),a.authorization_sha256,control(a.runtime,a.runtime_sha256))
 need([a.request,a.authorization,a.runtime]==q['control_paths'],'exact controls');i=q['identity']
 need((socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),os.environ.get('CUDA_VISIBLE_DEVICES'))==(i['hostname'],i['uid'],i['python_realpath'],i['gpu_uuid']),'bound runtime')
 need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated Python');support=load('sbc525_support',control_source(q['parent']['p2_support']))
 for r in list(q['bindings'].values())+q['reused_assets']:support.exact(r)
 need(Path(__file__).resolve()==Path(q['bindings']['worker']['path']),'exact worker');scope=json.loads(support.exact(q['bindings']['scope']).read_bytes())
 validate_scope(scope,json.loads(support.exact(q['parent']['fold']).read_bytes()),[json.loads(l) for l in support.exact(q['parent']['point_manifest']).read_text().splitlines()])
 validate_matrix(scope,json.loads(support.exact(q['bindings']['matrix']).read_bytes()))
 out=support.clean(q['output']);need(out.parent.is_dir() and not os.path.lexists(out),'fresh output');res=dict(identity=i,resources=q['resources']);support.resources(res,out,initial=True)
 from datetime import datetime
 group=json.loads(support.exact(q['bindings']['group_budget']).read_bytes())
 need(group['user_GPU_reservation_confirmed'] and group['GPU_reserved_seconds']>=21600 and group['GPU_UUID']==i['gpu_uuid'],'same GPU reservation')
 need(group['total_remaining_seconds']==72000 and time.time()+72000<=datetime.fromisoformat(group['deadline_UTC']).timestamp(),'whole-matrix deadline')
 need(os.statvfs(out.parent).f_bavail*os.statvfs(out.parent).f_frsize>=group['required_group_free_bytes']==20132659200,'whole-matrix storage')
 out.mkdir();(out/'predictions').mkdir()
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):(out/k).mkdir();os.environ[k]=str(out/k)
 for n in ('events.jsonl','resources.jsonl','manifest.jsonl'):(out/n).open('x').close()
 begun=time.monotonic();lock=threading.Lock();stop=threading.Event()
 def emit(r):
  with lock:
   with (out/'events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(r,allow_nan=False)+'\n')
 def sample(peak=None):
  need(time.monotonic()-begun<=q['resources']['wall_seconds'],'wall cap')
  if peak is not None:need(peak<=q['resources']['torch_peak_bytes'],'torch peak')
  record=dict(seconds=time.monotonic()-begun,torch_peak_allocated_bytes=peak,**support.resources(res,out))
  with lock:
   with (out/'resources.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record)+'\n')
 def monitor():
  while not stop.wait(2):
   try:sample()
   except BaseException:
    with (out/'failure.json').open('x',encoding='utf-8') as f:json.dump(dict(status='RESOURCE_FAILED_STOP',traceback=traceback.format_exc()),f)
    os._exit(29)
 thread=threading.Thread(target=monitor,daemon=True)
 try:
  with (out/'started.json').open('x',encoding='utf-8') as f:json.dump(dict(request_sha256=a.request_sha256,counts=COUNTS),f)
  thread.start()
  sys.path.insert(0,q['parent']['site_packages'])
  loader=load('ncp_native_source_policy',support.exact(q['bindings']['source_loader']))
  _SOURCE_POLICY=loader.install(q)
  try:
   result,saved=run(q,scope,support,out,emit,sample)
  finally:
   _SOURCE_POLICY.close();_SOURCE_POLICY=None
  stop.set();thread.join(20);need(not thread.is_alive(),'resource writer stopped before archive')
  with (out/'inference_complete.json').open('x',encoding='utf-8') as f:json.dump(dict(result,request_sha256=a.request_sha256),f,indent=2)
  archive=pack(out,saved);need(time.monotonic()-begun<=q['resources']['wall_seconds'],'archive wall cap');support.resources(res,out)
  with (out/'completion.json').open('x',encoding='utf-8') as f:json.dump(dict(status='PREDICTIONS_ARCHIVED_AWAITING_FREEZE_AUDIT',request_sha256=a.request_sha256,counts=COUNTS,archive=archive,seconds=time.monotonic()-begun),f,indent=2)
  return 0
 except BaseException:
  stop.set()
  if thread.is_alive():thread.join(20)
  with (out/'failure.json').open('x',encoding='utf-8') as f:json.dump(dict(status='FAILED_STOP_NO_RETRY',traceback=traceback.format_exc()),f)
  return 1
def control_source(r):
 p=Path(r['path']);need(p.resolve(strict=True)==p and p.stat().st_size==r['bytes'] and sha(p)==r['sha256'],'exact support source');return p
if __name__=='__main__':raise SystemExit(main())
