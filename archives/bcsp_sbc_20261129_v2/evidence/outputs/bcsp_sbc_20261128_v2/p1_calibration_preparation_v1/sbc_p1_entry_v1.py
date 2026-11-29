"""SBC P1 admission only. No optimizer, training, development or automatic retry."""
import argparse,hashlib,importlib.util,json,os,random,socket,sys,threading,time,traceback
from pathlib import Path

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def control(path,digest):
    p=Path(path);need(p.resolve(strict=True)==p and p.stat().st_size<=2097152 and sha(p)==digest,'control identity');return json.loads(p.read_bytes())
def authorize(q,h,a,ah,r):
    need(q['schema']=='bcsp-sbc-p1-cuda-v1' and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and q['execution_authorized'] is False,'pending P1 request')
    need(a==dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=a.get('user_authorization_text')) and isinstance(a['user_authorization_text'],str) and h in a['user_authorization_text'],'separate exact authorization')
    need(r==dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah),'runtime binding')
def validate(q,lock,ledger):
    expected=dict(full_forward=20,native_FC_calls=20,extra_FC_forward=35,autograd_grad=23,backward=28,optimizer_step=0)
    need(q['counts']==expected and len(ledger['full_forward_schedule'])==20,'P1 exact ledger')
    batches=lock['batches'];flat=sum(batches,[])
    need(len(batches)==5 and all(len(x)==8 for x in batches) and len(flat)==len(set(flat))==40,'five distinct mixed B8 batches')
    need([r['case_id'] for r in lock['cases']]==flat,'case order identity')
    need(len(ledger['extra_FC_schedule'])==35 and ledger['this_P1_request_max']['autograd_grad']==23,'extra FC/autograd ledger')
    for i,(row,b) in enumerate(zip(ledger['extra_FC_schedule'][2:7],batches)):
        need(all(row[k]==v for k,v in dict(call=i+3,phase='calibration',batch_index=i,batch=b,grad_enabled=True,autograd_grad_calls=7 if i==0 else 4).items()),'calibration schedule identity')
    need(q['model_seed']==2026112102 and q['head_seed']==2026112402,'frozen donor construction seeds')
    need(q['parent']['environment']['CUDA_VISIBLE_DEVICES']==q['identity']['gpu_uuid'],'current GPU environment binding')
    need(q['training_authorized'] is False and q['lambda_values']==dict(lambda_H=None,lambda_band=None),'no training/guessed lambda')
    need(q['resources']['wall_seconds']==1800 and q['resources']['torch_peak_bytes']==20*1024**3,'unchanged resource budget')

def run(q,support,out,emit,sample):
    lock=json.loads(support.exact(q['bindings']['batches']).read_bytes());ledger=json.loads(support.exact(q['bindings']['ledger']).read_bytes());validate(q,lock,ledger)
    parent=q['parent'];parent['identity'].update(q['identity'])
    native=load('sbc_p1_native',support.exact(q['bindings']['native']));constructor=load('sbc_p1_constructor',support.exact(q['bindings']['constructor']))
    torch,np,helper,_=native.prepare_models(parent,support);helper._MONITOR=None
    fc=load('sbc_p1_capture',support.exact(q['bindings']['capture']));loss=load('sbc_p1_loss',support.exact(q['bindings']['loss']));core=load('sbc_p1_core',support.exact(q['bindings']['core']))
    need(not torch.backends.cuda.matmul.allow_tf32 and not torch.backends.cudnn.allow_tf32,'TF32 disabled')
    random.seed(2026112807);np.random.seed(2026112807);torch.manual_seed(2026112807)
    model,_=constructor.build_model(parent,support,torch,helper,q['model_seed'],q['head_seed'])
    checkpoint=torch.load(support.exact(q['checkpoint']),map_location='cpu',weights_only=True);donor=checkpoint['base_model'];del checkpoint
    model.load_state_dict(donor,strict=True);model.eval().to('cuda:0')
    for p in model.parameters():p.requires_grad_(False)
    ch=sys.modules.get('extensions.chamfer_dist');need(ch is not None,'real imported Chamfer module');support.exact(q['chamfer'])
    need(str(Path(ch.__file__).resolve())==q['chamfer']['path'],'actual Chamfer source path')
    bridge=loss.FrozenChamferBridge(ch)
    rows={r['case_id']:r for r in q['cases']};cpu={};peak_all=[0]
    for cid,r in rows.items():
        with np.load(support.exact(r['cache']),allow_pickle=False) as z:arrays={k:z[k].copy() for k in ('H','Q','P0')}
        with np.load(support.exact(r['point']),allow_pickle=False) as z:arrays.update(G=z['implant'].copy(),partial=z['partial'].copy())
        with np.load(support.exact(r['labels']),allow_pickle=False) as z:arrays['labels']=z['labels_G'].copy()
        for k in ('G','partial'):need(arrays[k].shape==(8192,3) and arrays[k].dtype==np.float32,'point FP32 layout')
        for k,key in (('G','target_sha256'),('partial','partial_sha256'),('labels','labels_array_sha256')):need(hashlib.sha256(arrays[k].tobytes()).hexdigest()==r[key],'frozen ordered rows '+cid)
        need(arrays['H'].shape==(256,384) and arrays['Q'].shape==(256,3) and arrays['P0'].shape==(8192,3),'cached actual FC layout')
        need(all(np.isfinite(v).all() for v in arrays.values()),'finite cached inputs');cpu[cid]=arrays
    def data(cid):
        a=cpu[cid];result={k:torch.from_numpy(a[k].copy()).unsqueeze(0).cuda() for k in ('H','Q','P0')};result['case_id']=cid;return result
    def capture(m,cid):
        r=rows[cid];provenance={k:r[k] for k in ('case_id','source_id','partial_sha256','center','scale')}
        provenance.update(donor_sha256=q['checkpoint']['sha256'],source_sha256=parent['implementation']['oasg_entry']['sha256'])
        return fc.capture_native(m,torch.from_numpy(cpu[cid]['partial'].copy()).unsqueeze(0).cuda(),provenance,verify_replay=False)
    def checked_sample():
        peak_all[0]=max(peak_all[0],torch.cuda.max_memory_allocated(0));need(peak_all[0]<=q['resources']['torch_peak_bytes'],'numeric peak cap');sample(peak_all[0])
    class Ops:
        def batch(self,ids):
            result={k:torch.from_numpy(np.stack([cpu[c][k] for c in ids])).cuda() for k in ('H','Q','P0','G','labels')}
            result['scale']=torch.tensor([rows[c]['scale'] for c in ids],device='cuda',dtype=torch.float32)
            result['region_records']=[dict(case_id=c,target_sha256=rows[c]['target_sha256'],labels_sha256=rows[c]['labels_array_sha256']) for c in ids];return result
        def synchronize(self):torch.cuda.synchronize(0)
        def time(self):return time.perf_counter()
        def reset_peak(self):
            peak_all[0]=max(peak_all[0],torch.cuda.max_memory_allocated(0));torch.cuda.reset_peak_memory_stats(0)
        def peak(self):return torch.cuda.max_memory_allocated(0)
        def free_bytes(self):return torch.cuda.mem_get_info(0)[0]
        def coarse_geometry(self,a,b,cache):
            # D-only native comparison, fixed training GT reference; never official performance.
            cid=cache['case_id']
            g=torch.from_numpy(cpu[cid]['G'].copy()).cuda();labels=torch.from_numpy(cpu[cid]['labels'].copy()).cuda();scale=rows[cid]['scale']
            def metrics(p):
                dist=torch.cdist(p[0],g)*scale;pg=dist.min(1).values;gp=dist.min(0).values
                v={'far20_pp':float((pg>20).float().mean()*100)}
                for name,label in (('E',0),('J',1)):
                    d=gp[labels==label];v[name+'_P95_mm']=float(torch.quantile(d,.95))
                    for t in (1,2,3):v[name+'_Cover'+str(t)+'_pp']=float((d<=t).float().mean()*100)
                return v
            ma,mb=metrics(a),metrics(b);deltas={k:abs(ma[k]-mb[k]) for k in ma}
            need(all(v<=1e-4 for v in deltas.values()),'nonbyte Q geometry stability');return dict(reference='training sampled GT; diagnostic only',native=ma,cache=mb,abs_delta=deltas)
    def original(c,p,g):
        result=model.get_loss((c,c[:,:0],p[:,:0],p),g,0)
        need(len(result)==2,'actual model.get_loss return');return result[0]+result[1]
    result=core.run(torch,np,model,donor,fc,loss,bridge,lock['batches'],ledger,data,capture,original,Ops(),emit,checked_sample)
    result['torch_peak_allocated_bytes_all_phases']=peak_all[0];return result

def main():
    p=argparse.ArgumentParser()
    for k in ('request','request-sha256','authorization','authorization-sha256','runtime','runtime-sha256'):p.add_argument('--'+k,required=True)
    a=p.parse_args();q=control(a.request,a.request_sha256);authorize(q,a.request_sha256,control(a.authorization,a.authorization_sha256),a.authorization_sha256,control(a.runtime,a.runtime_sha256))
    need([a.request,a.authorization,a.runtime]==q['control_paths'],'exact controls')
    i=q['identity'];need((socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),os.environ.get('CUDA_VISIBLE_DEVICES'))==(i['hostname'],i['uid'],i['python_realpath'],i['gpu_uuid']),'current runtime identity')
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated Python')
    s=q['parent']['p2_support'];need(sha(s['path'])==s['sha256'],'resource helper');support=load('sbc_p1_support',s['path'])
    for b in q['bindings'].values():support.exact(b)
    for b in q['reused_assets']:support.exact(b)
    need(Path(__file__).resolve()==Path(q['bindings']['worker']['path']),'worker identity')
    validate(q,json.loads(support.exact(q['bindings']['batches']).read_bytes()),json.loads(support.exact(q['bindings']['ledger']).read_bytes()))
    out=support.clean(q['output']);need(out.parent.is_dir() and not os.path.lexists(out),'fresh output')
    res=dict(identity=i,resources=q['resources'],output=str(out));support.resources(res,out,initial=True)
    for k,v in q['parent']['environment'].items():os.environ[k]=str(v)
    need(os.environ['CUDA_VISIBLE_DEVICES']==i['gpu_uuid'],'GPU selector after environment setup')
    out.mkdir()
    for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):
        f=out/k;f.mkdir();os.environ[k]=str(f)
    lock=threading.Lock();stop=threading.Event();begun=time.monotonic()
    def emit(r):
        with lock,(out/'events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(r,allow_nan=False)+'\n')
    def sample(peak=None):
        need(time.monotonic()-begun<=q['resources']['wall_seconds'],'wall budget');emit(dict(event='resource',torch_peak_allocated_bytes=peak,**support.resources(res,out)))
    def monitor():
        while not stop.wait(2):
            try:sample()
            except Exception:emit(dict(event='resource_failure',traceback=traceback.format_exc()));os._exit(29)
    thread=threading.Thread(target=monitor,daemon=True);thread.start();code=1
    try:
        sys.path.insert(0,q['parent']['site_packages']);result=run(q,support,out,emit,sample);result.update(request_sha256=a.request_sha256,seconds=time.monotonic()-begun)
        with (out/'completion.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
        code=0
    except Exception:
        failure=dict(status='FAILED_STOP_NO_RETRY',request_sha256=a.request_sha256,traceback=traceback.format_exc(),seconds=time.monotonic()-begun)
        emit(dict(event='failure',**failure))
        with (out/'failure.json').open('x',encoding='utf-8') as f:json.dump(failure,f,indent=2)
    finally:stop.set();thread.join(20)
    return code
if __name__=='__main__':raise SystemExit(main())
