"""Hash-authorized SBC pilot: 15 native forwards +15 FC replays, no loss/backward/step."""
import argparse,hashlib,importlib.util,json,os,random,socket,sys,threading,time,traceback
from pathlib import Path

def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s)
    sys.modules[name]=m;s.loader.exec_module(m);return m
def control(path,digest):
    p=Path(path);need(p.resolve(strict=True)==p and sha(p)==digest,'control identity')
    return json.loads(p.read_bytes())
def authorize(q,h,auth,ah,rt):
    need(q['schema']=='bcsp-sbc-C1-pilot15-v1' and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized'],'C pilot request state')
    need(q['fold']=='C' and q['mother_seed']==2026112101 and q['head_seed']==2026112402 and q['counts']==dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0),'exact15/15 zero-update contract')
    need(len(q['cases'])==len({r['case_id'] for r in q['cases']})==15 and len({r['source_id'] for r in q['cases']})==15,'15 fixed distinct training sources')
    need(auth==dict(schema='bcsp-development-authorization-v1',request_sha256=h,
        explicit_user_authorization=True,user_authorization_text=auth.get('user_authorization_text')) and
        isinstance(auth['user_authorization_text'],str) and h in auth['user_authorization_text'],'exact hash authorization')
    need(rt==dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah),'runtime binding')

def data_boundary(q,out):
    read={Path(r[k]['path']) for r in q['cases'] for k in ('point','labels')}|{Path(q['checkpoint']['path'])}
    read|={out/(row['case_id']+'.npz') for row in q['cases']}
    def guard(event,args):
        if event!='open' or isinstance(args[0],int):return
        p=Path(os.fsdecode(args[0])).absolute();write=bool(args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_APPEND|os.O_TRUNC))
        if write:need(out in p.resolve().parents,'write outside new C cache output')
        if p.suffix.lower() in ('.npz','.npy','.pth','.pt','.ckpt','.nrrd','.nii','.stl','.ply') or p.name.endswith('.nii.gz'):
            need(not any(x.is_symlink() for x in (p,*p.parents)) and (not write and p in read or write and out in p.parents),'C training payload boundary')
    return guard

def run(q,support,out,emit,sample):
    sys.addaudithook(data_boundary(q,out))
    fold=json.loads(support.exact(q['parent']['fold']).read_bytes())['folds']['C']
    need(set(r['case_id'] for r in q['cases'])<=set(fold['train_case_ids']) and not set(r['case_id'] for r in q['cases'])&set(fold['dev_case_ids']),'C pilot training-only identity')
    parent=q['parent'];parent['identity'].update(q['identity'])
    native=load('sbc_frozen_native',support.exact(q['bindings']['native']))
    prefix=load('sbc_frozen_constructor',support.exact(q['bindings']['prefix']))
    torch,np,helper,_=native.prepare_models(parent,support)
    fc=load('sbc_frozen_fc',support.exact(q['bindings']['fc']))
    stats=load('sbc_support',support.exact(q['bindings']['stats']))
    helper._MONITOR=None
    random.seed(2026112807);np.random.seed(2026112807);torch.manual_seed(2026112807)
    model,_=prefix.build_model(parent,support,torch,helper,2026112101,2026112402)
    checkpoint=torch.load(support.exact(q['checkpoint']),map_location='cpu',weights_only=True)
    need(checkpoint.get('scq_prime_run_identity')==dict(variant='A',fold='C',seed=2026112101) and checkpoint.get('epoch')==99 and checkpoint.get('updates')==3900,'actual C mother checkpoint identity')
    model.load_state_dict(checkpoint['base_model'],strict=True);del checkpoint
    model.eval().to('cuda:0')
    for p in model.parameters():p.requires_grad_(False)
    fc.check_fc(model);before=fc.fingerprint(model)
    need(hashlib.sha256(json.dumps(before['state'],sort_keys=True,separators=(',',':')).encode()).hexdigest()==q['mother_full_state_map_sha256'],'actual C tensor-map fingerprint')
    def checked_sample():
        sample()
        need(torch.cuda.max_memory_allocated(0)<=q['resources']['torch_peak_bytes'],'PyTorch peak cap')
    results=[];counts=dict(full_forward=0,cache_FC_replay=0,loss=0,backward=0,optimizer_step=0)
    for row in q['cases']:
        checked_sample()
        with np.load(support.exact(row['point']),allow_pickle=False) as z:x,g=z['partial'],z['implant']
        with np.load(support.exact(row['labels']),allow_pickle=False) as z:lab=z['labels_G']
        need(x.shape==g.shape==(8192,3) and x.dtype==g.dtype==np.float32,'actual point rows')
        need(hashlib.sha256(g.tobytes()).hexdigest()==row['target_sha256'] and
             hashlib.sha256(lab.tobytes()).hexdigest()==row['labels_array_sha256'],'ordered label/target identity')
        provenance={k:row[k] for k in ('case_id','source_id','partial_sha256','center','scale')}
        provenance.update(donor_sha256=q['checkpoint']['sha256'],source_sha256=q['parent']['implementation']['oasg_entry']['sha256'])
        need(counts['full_forward']<15,'forward ceiling')
        counts['full_forward']+=1;counts['cache_FC_replay']+=1
        emit(dict(event='call_start',case_id=row['case_id'],counts=dict(counts)))
        cache=fc.capture_native(model,torch.from_numpy(x.copy()).unsqueeze(0).cuda(),provenance)
        with torch.no_grad():
            d,ix=stats.nearest(torch,cache['P0'][0],torch.from_numpy(g.copy()).cuda())
            metrics=stats.summarize(d,ix,torch.from_numpy(lab.copy()).cuda(),float(row['scale']))
        name=row['case_id']+'.npz';target=out/name
        with target.open('xb') as f:
            np.savez_compressed(f,H=cache['H'][0].cpu().numpy(),Q=cache['Q'][0].cpu().numpy(),
                P0=cache['P0'][0].cpu().numpy(),parent_id=cache['parent_id'].numpy(),
                G_to_P=d.cpu().numpy(),nearest_dense=ix.cpu().numpy())
        rec=dict(case_id=row['case_id'],source_id=row['source_id'],metrics=metrics,trace=cache['trace'],
                 array_hashes=cache['hashes'],cache_file=name,cache_sha256=sha(target),provenance=provenance)
        results.append(rec);emit(dict(event='case_complete',**rec));del cache,d,ix
        checked_sample()
    need(len(results)==15 and counts==q['counts'],'complete exact pilot budget')
    need(fc.fingerprint(model)==before,'final state/RNG unchanged')
    passed=sum(r['metrics']['support_pass'] for r in results)
    return dict(status='PILOT_SUPPORT_PASS' if passed>=12 else 'BAND_SUPPORT_STOP',support_pass_cases=passed,
        cases=results,counts=counts,state_before=before,state_after=fc.fingerprint(model),
        TV_gate_applied=False,training_authorized=False)

def main():
    a=argparse.ArgumentParser()
    for k in ('request','request-sha256','authorization','authorization-sha256','runtime','runtime-sha256'):a.add_argument('--'+k,required=True)
    args=a.parse_args();q=control(args.request,args.request_sha256)
    authorize(q,args.request_sha256,control(args.authorization,args.authorization_sha256),args.authorization_sha256,control(args.runtime,args.runtime_sha256))
    need([args.request,args.authorization,args.runtime]==q['control_paths'],'control paths')
    i=q['identity'];need((socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),os.environ.get('CUDA_VISIBLE_DEVICES'))==
        (i['hostname'],i['uid'],i['python_realpath'],i['gpu_uuid']),'device/interpreter identity')
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated short entry')
    p=q['parent']['p2_support'];control_hash=sha(p['path']);need(control_hash==p['sha256'],'frozen support')
    support=load('sbc_frozen_support',p['path'])
    for b in q['bindings'].values():support.exact(b)
    need(Path(__file__).resolve()==Path(q['bindings']['worker']['path']),'worker identity')
    for row in q['cases']:
        for k in ('point','labels'):support.exact(row[k])
    support.exact(q['checkpoint'])
    for r in q['reused_assets']:support.exact(r)
    need(len(q['cases'])==15 and len({r['source_id'] for r in q['cases']})==15,'fixed15 sources')
    out=Path(q['output']);need(not os.path.lexists(out) and out.parent.is_dir() and out.resolve()==out,'fresh output')
    res=dict(identity=i,resources=q['resources'],output=str(out))
    support.resources(res,out,initial=True)
    for k,v in q['parent']['environment'].items():os.environ[k]=str(v)
    os.environ['CUDA_VISIBLE_DEVICES']=i['gpu_uuid']
    out.mkdir()
    for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):
        p=out/k;p.mkdir();os.environ[k]=str(p)
    lock=threading.Lock();stop=threading.Event();begun=time.monotonic()
    def emit(r):
        with lock,(out/'events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(r,allow_nan=False)+'\n')
    def sample():
        need(time.monotonic()-begun<=q['resources']['wall_seconds'],'wall limit')
        emit(dict(event='resource',**support.resources(res,out)))
    def monitor():
        while not stop.wait(2):
            try:sample()
            except Exception:
                emit(dict(event='resource_failure',traceback=traceback.format_exc()));os._exit(29)
    monitor_thread=threading.Thread(target=monitor,daemon=True);monitor_thread.start()
    try:
        sys.path.insert(0,q['parent']['site_packages'])
        result=run(q,support,out,emit,sample);result['request_sha256']=args.request_sha256
        stop.set();monitor_thread.join(20);need(not monitor_thread.is_alive(),'monitor ended before completion')
        with (out/'completion.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
        return 0 if result['status']=='PILOT_SUPPORT_PASS' else 2
    except Exception:
        emit(dict(event='failure',traceback=traceback.format_exc()));raise
    finally:stop.set();monitor_thread.join(20)
if __name__=='__main__':raise SystemExit(main())
