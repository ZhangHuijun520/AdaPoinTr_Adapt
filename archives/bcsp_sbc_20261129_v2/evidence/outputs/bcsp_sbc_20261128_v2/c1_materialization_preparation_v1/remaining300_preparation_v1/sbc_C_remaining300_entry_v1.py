"""300 new native forwards, reuse frozen15; no extra FC replay/loss/backward/step."""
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
    p=Path(path);need(p.resolve(strict=True)==p and p.stat().st_size<=2097152 and sha(p)==digest,'control identity')
    return json.loads(p.read_bytes())
def authorize(q,h,a,ah,r):
    need(q['schema']=='bcsp-sbc-C1-remaining300-v1' and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized'],'request state')
    need(a==dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,
         user_authorization_text=a.get('user_authorization_text')) and isinstance(a['user_authorization_text'],str) and h in a['user_authorization_text'],'exact hash authorization')
    need(r==dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah),'runtime binding')
def validate_schedule(q):
    need(q['fold']=='C' and q['mother_seed']==2026112101 and q['head_seed']==2026112402 and q['refinement_seed']==2026112807,'C seeds')
    need(q['checkpoint']['sha256']=='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022','C mother hash')
    pilot=q['pilot']['case_ids'];new=[r['case_id'] for r in q['cases']];allids=q['canonical_case_ids_315']
    need(len(pilot)==len(set(pilot))==15 and len(new)==len(set(new))==300 and not set(pilot)&set(new),'disjoint15+300')
    need(len(allids)==len(set(allids))==315 and set(allids)==set(pilot)|set(new),'canonical315 identity')
    need(new==[cid for cid in allids if cid not in set(pilot)],'frozen remaining order')
    need(q['counts']==dict(full_forward=300,native_FC_calls=300,cache_FC_replay=0,loss=0,backward=0,optimizer_step=0),'zero-extra-FC budget')
    need(q['support_gate']==dict(active_rows_min=32,active_fraction_min=.1,distinct_parent_groups_min=16,
        TV_min=.1,joint_cases_min=252,sources_ge3_joint_min=50,joint_per_source_min=3,joint_per_type_min=45),'unchanged support gates')
def validate_C_partition(q,support):
    fold=json.loads(support.exact(q['parent']['fold']).read_bytes())['folds']['C']
    ids=q['canonical_case_ids_315']
    need(ids==fold['train_case_ids'] and len(fold['train_sources'])==63 and not set(ids)&set(fold['dev_case_ids']),'exact C training partition')
    need(set(r['source_id'] for r in q['cases'])==set(fold['train_sources']) and not set(fold['train_sources'])&set(fold['dev_sources']),'C source separation')

def data_boundary(q,out):
    read={Path(r[k]['path']) for r in q['cases'] for k in ('point','labels')}|{Path(q['checkpoint']['path'])}
    read|={out/(row['case_id']+'.npz') for row in q['cases']}
    read|={Path(r['path']) for r in q['pilot']['caches']}
    def guard(event,args):
        if event!='open' or isinstance(args[0],int):return
        p=Path(os.fsdecode(args[0])).absolute();write=bool(args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_APPEND|os.O_TRUNC))
        if write:need(out in p.resolve().parents,'write outside new C cache output')
        if p.suffix.lower() in ('.npz','.npy','.pth','.pt','.ckpt','.nrrd','.nii','.stl','.ply') or p.name.endswith('.nii.gz'):
            need(not any(x.is_symlink() for x in (p,*p.parents)) and (not write and p in read or write and out in p.parents),'C training payload boundary')
    return guard

def joint_decision(records):
    need(len(records)==315 and len({r['case_id'] for r in records})==315,'315 exact records')
    sources={};types={};joint=0;support=0;tvcount=0
    for r in records:
        metrics=r['metrics'];tv=metrics['TV'];s=metrics['support_pass'];t=tv is not None and tv>=.1
        # Recompute the frozen support decision from each region's raw counts.
        for region in ('E','J'):
            a=metrics[region];need(a['n']>=32 and a['active_fraction']==a['active_rows']/a['n'],'region denominator')
            need(a['support_pass']==(a['active_rows']>=32 and a['active_fraction']>=.1 and a['distinct_parents']>=16),'region gate')
        need(s==all(metrics[k]['support_pass'] for k in ('E','J')),'case support gate')
        valid=bool(s and t);joint+=valid;support+=bool(s);tvcount+=bool(t)
        sources.setdefault(r['source_id'],[]).append(valid)
        types.setdefault(r['case_id'].split('__')[2],[]).append(valid)
    need(len(sources)==63 and all(len(v)==5 for v in sources.values()),'63x5 sources')
    expected={'bilateral','frontoorbital','parietotemporal','random_1','random_2'}
    need(set(types)==expected and all(len(v)==63 for v in types.values()),'five types x63')
    source_counts={k:sum(v) for k,v in sources.items()};type_counts={k:sum(v) for k,v in types.items()}
    gate=joint>=252 and sum(v>=3 for v in source_counts.values())>=50 and all(v>=45 for v in type_counts.values())
    return dict(status='FULL315_JOINT_SUPPORT_PASS' if gate else 'FULL315_SUPPORT_OR_TV_STOP',
        support_only_cases=support,TV_ge_0_10_cases=tvcount,joint_cases=joint,
        sources_joint_ge3=sum(v>=3 for v in source_counts.values()),source_joint_counts=source_counts,
        type_joint_counts=type_counts,training_authorized=False)
def verify_pilot(q,support):
    pilot=q['pilot'];completion=control(str(support.exact(pilot['completion'])),pilot['completion']['sha256'])
    need(completion['status']=='PILOT_SUPPORT_PASS' and completion['request_sha256']==pilot['request_sha256'],'frozen pilot completion')
    need(completion['counts']==dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0),'pilot counts')
    need([r['case_id'] for r in completion['cases']]==pilot['case_ids'],'pilot case identity')
    for r,b in zip(completion['cases'],pilot['caches']):
        need(r['case_id']==b['case_id'] and r['cache_sha256']==b['sha256'],'pilot cache identity');support.exact(b)
    need(completion['state_before']==completion['state_after'],'pilot unchanged state/RNG')
    return completion
def run(q,support,out,emit,sample):
    validate_schedule(q);validate_C_partition(q,support);pilot=verify_pilot(q,support)
    sys.addaudithook(data_boundary(q,out))
    parent=q['parent'];parent['identity'].update(q['identity'])
    native=load('sbc300_frozen_native',support.exact(q['bindings']['native']))
    constructor=load('sbc300_frozen_constructor',support.exact(q['bindings']['constructor']))
    torch,np,helper,_=native.prepare_models(parent,support);helper._MONITOR=None
    fc=load('sbc300_capture',support.exact(q['bindings']['capture']))
    stats=load('sbc300_stats',support.exact(q['bindings']['stats']))
    random.seed(2026112807);np.random.seed(2026112807);torch.manual_seed(2026112807)
    model,_=constructor.build_model(parent,support,torch,helper,2026112101,2026112402)
    ck=torch.load(support.exact(q['checkpoint']),map_location='cpu',weights_only=True)
    need(ck.get('scq_prime_run_identity')==dict(variant='A',fold='C',seed=2026112101) and ck.get('epoch')==99 and ck.get('updates')==3900,'C mother checkpoint identity')
    model.load_state_dict(ck['base_model'],strict=True);del ck
    model.eval().to('cuda:0')
    for p in model.parameters():p.requires_grad_(False)
    fc.check_fc(model);before=fc.fingerprint(model)
    need(before==pilot['state_before'],'same donor state/RNG as verified pilot')
    need(hashlib.sha256(json.dumps(before['state'],sort_keys=True,separators=(',',':')).encode()).hexdigest()==q['mother_full_state_map_sha256'],'C mother tensor map')
    def checked_sample():
        peak=torch.cuda.max_memory_allocated(0);need(peak<=q['resources']['torch_peak_bytes'],'PyTorch peak cap');sample(peak)
    counts=dict(full_forward=0,native_FC_calls=0,cache_FC_replay=0,loss=0,backward=0,optimizer_step=0);records=[]
    for row in q['cases']:
        checked_sample()
        with np.load(support.exact(row['point']),allow_pickle=False) as z:x,g=z['partial'],z['implant']
        with np.load(support.exact(row['labels']),allow_pickle=False) as z:lab=z['labels_G']
        need(x.shape==g.shape==(8192,3) and x.dtype==g.dtype==np.float32,'point shape/dtype')
        need(hashlib.sha256(g.tobytes()).hexdigest()==row['target_sha256'] and hashlib.sha256(lab.tobytes()).hexdigest()==row['labels_array_sha256'],'GT/label row identity')
        provenance={k:row[k] for k in ('case_id','source_id','partial_sha256','center','scale')}
        provenance.update(donor_sha256=q['checkpoint']['sha256'],source_sha256=parent['implementation']['oasg_entry']['sha256'])
        need(counts['full_forward']<300,'new300 ceiling')
        counts['full_forward']+=1;counts['native_FC_calls']+=1
        emit(dict(event='call_start',case_id=row['case_id'],counts=dict(counts)))
        cache=fc.capture_native(model,torch.from_numpy(x.copy()).unsqueeze(0).cuda(),provenance,verify_replay=False)
        with torch.no_grad():
            d,ix=stats.nearest(torch,cache['P0'][0],torch.from_numpy(g.copy()).cuda())
            metrics=stats.summarize(d,ix,torch.from_numpy(lab.copy()).cuda(),float(row['scale']))
        filename=row['case_id']+'.npz'
        with (out/filename).open('xb') as f:
            np.savez_compressed(f,H=cache['H'][0].cpu().numpy(),Q=cache['Q'][0].cpu().numpy(),P0=cache['P0'][0].cpu().numpy(),
                parent_id=cache['parent_id'].numpy(),G_to_P=d.cpu().numpy(),nearest_dense=ix.cpu().numpy())
        record=dict(case_id=row['case_id'],source_id=row['source_id'],metrics=metrics,trace=cache['trace'],array_hashes=cache['hashes'],
            cache_file=filename,cache_sha256=sha(out/filename),provenance=provenance)
        records.append(record);emit(dict(event='case_complete',**record));del cache,d,ix;checked_sample()
    need(len(records)==300 and counts==q['counts'],'exact300 budget')
    need(fc.fingerprint(model)==before,'final state/RNG unchanged')
    need(verify_pilot(q,support)==pilot,'reused pilot artifacts unchanged after new collection')
    by_id={r['case_id']:r for r in pilot['cases']+records};need(len(by_id)==315,'disjoint complete collection')
    merged=[by_id[cid] for cid in q['canonical_case_ids_315']];decision=joint_decision(merged)
    peak=torch.cuda.max_memory_allocated(0);need(peak<=q['resources']['torch_peak_bytes'],'final peak cap')
    return dict(status=decision['status'],counts=counts,cases_new300=records,reused_pilot_request_sha256=q['pilot']['request_sha256'],
        cases_full315=merged,decision=decision,state_before=before,state_after=fc.fingerprint(model),
        torch_peak_allocated_bytes=peak,total_with_pilot=dict(full_forward=315,native_FC_calls=315,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0),
        training_authorized=False)
def main():
    parser=argparse.ArgumentParser()
    for k in ('request','request-sha256','authorization','authorization-sha256','runtime','runtime-sha256'):parser.add_argument('--'+k,required=True)
    a=parser.parse_args();q=control(a.request,a.request_sha256)
    authorize(q,a.request_sha256,control(a.authorization,a.authorization_sha256),a.authorization_sha256,control(a.runtime,a.runtime_sha256));validate_schedule(q)
    need([a.request,a.authorization,a.runtime]==q['control_paths'],'control paths')
    i=q['identity'];need((socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),os.environ.get('CUDA_VISIBLE_DEVICES'))==
        (i['hostname'],i['uid'],i['python_realpath'],i['gpu_uuid']),'device identity')
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated short entry')
    p=q['parent']['p2_support'];need(sha(p['path'])==p['sha256'],'support source');support=load('sbc300_support',p['path'])
    for b in q['bindings'].values():support.exact(b)
    need(Path(__file__).resolve()==Path(q['bindings']['worker']['path']),'worker identity')
    for r in q['cases']:
        support.exact(r['point']);support.exact(r['labels'])
    support.exact(q['checkpoint']);validate_C_partition(q,support);verify_pilot(q,support)
    for r in q['reused_assets']:support.exact(r)
    out=Path(q['output']);need(out.is_absolute() and out.resolve()==out and out.parent.is_dir() and not os.path.lexists(out),'fresh output')
    res=dict(identity=i,resources=q['resources'],output=str(out));support.resources(res,out,initial=True)
    for k,v in q['parent']['environment'].items():os.environ[k]=str(v)
    os.environ['CUDA_VISIBLE_DEVICES']=i['gpu_uuid'];out.mkdir()
    for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):
        p=out/k;p.mkdir();os.environ[k]=str(p)
    lock=threading.Lock();stop=threading.Event();begun=time.monotonic()
    def emit(r):
        with lock,(out/'events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(r,allow_nan=False)+'\n')
    def sample(peak=None):
        need(time.monotonic()-begun<=q['resources']['wall_seconds'],'wall cap')
        emit(dict(event='resource',torch_peak_allocated_bytes=peak,**support.resources(res,out)))
    def monitor():
        while not stop.wait(2):
            try:sample()
            except Exception:emit(dict(event='resource_failure',traceback=traceback.format_exc()));os._exit(29)
    thread=threading.Thread(target=monitor,daemon=True);thread.start()
    try:
        sys.path.insert(0,q['parent']['site_packages']);result=run(q,support,out,emit,sample);result['request_sha256']=a.request_sha256
        stop.set();thread.join(20);need(not thread.is_alive(),'monitor ended before completion')
        with (out/'completion.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
        return 0 if result['status']=='FULL315_JOINT_SUPPORT_PASS' else 2
    except Exception:emit(dict(event='failure',traceback=traceback.format_exc()));raise
    finally:stop.set();thread.join(20)
if __name__=='__main__':raise SystemExit(main())
