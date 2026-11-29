"""LGCS first-two identity/resource pilot. Six complete forwards at most; no update.

No installation or authorization materialization is performed by this entry.
The reference pass examines ALL original main-call centers, never an outcome subset.
"""
import argparse
from contextlib import contextmanager
from datetime import datetime
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import threading
import time
import traceback

SCHEMA='LGCS-P0-first2-native6-v1'
IDS=['train__031__bilateral','train__025__frontoorbital']
COUNTS=dict(complete_forward=6,loss=0,backward=0,optimizer_step=0)

def need(ok,message):
    if not ok: raise ValueError(message)

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()

def exact(r):
    p=Path(r['path'])
    need(p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents)),'canonical file')
    a=p.stat(); need(p.is_file() and a.st_size==r['bytes'] and digest(p)==r['sha256'],'exact '+str(p))
    b=p.stat(); need((a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_ino,b.st_size,b.st_mtime_ns),'stable read')
    return p

def source(name,r):
    need(name not in sys.modules,'fresh module '+name)
    p=exact(r); spec=importlib.util.spec_from_file_location(name,p); m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m; exec(compile(p.read_bytes(),str(p),'exec',dont_inherit=True),m.__dict__); return m

def read_control(path,sha):
    p=Path(path); need(p.stat().st_size<=262144 and digest(p)==sha,'control hash/size')
    return json.loads(p.read_bytes())

def authorize(q,h,a,ah,r):
    need(q['schema']==SCHEMA and q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and q['execution_authorized'] is False,'pending request')
    need(q['counts']==COUNTS and [v['case_id'] for v in q['cases']]==IDS,'immutable two-case six-forward scope')
    need(q['mother_seed']==2026112102 and q['fold']=='D' and q['head_seed']==2026112402,'frozen donor identity')
    need(a==dict(schema='lgcs-p0-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=a.get('user_authorization_text')) and isinstance(a['user_authorization_text'],str) and h in a['user_authorization_text'],'separate exact-hash execution authorization')
    need(r==dict(schema='lgcs-p0-runtime-v1',request_sha256=h,authorization_sha256=ah),'one-way runtime')

class ForwardBudget:
    def __init__(self,event):
        self.event=event; self.started=0; self.completed=0
        self.expected=[(cid,mode) for cid in IDS for mode in ('baseline','observed1','observed2')]
    def claim(self,cid,mode):
        need(self.started<6 and self.expected[self.started]==(cid,mode),'ordered forward ceiling')
        self.started+=1; self.event(dict(event='forward_start',case_id=cid,mode=mode,started=self.started))
    def done(self): self.completed+=1

def prepare_model(q):
    """Frozen source setup; original registered seed-builder, full checkpoint load."""
    p=q['parent']
    sys.path[:0]=[str(Path(p['provider'][0]['path']).parent.parent),p['site_packages']]
    helper=source('lgcs_frozen_preflight',p['implementation']['preflight_helper'])
    scope=json.loads(exact(p['parent_scope']).read_bytes()); root=Path(p['model_root'])
    source_map=helper.source_map(scope)
    for rel,r in source_map.items(): exact(dict(r,path=str(root/rel)))
    cfg=exact(dict(scope['bindings']['base_config'],path=str(root/'base_model.yaml')))
    helper.namespace_packages(root); sys.meta_path.insert(0,helper.FiniteProjectImports(root,source_map))
    import numpy as np
    import torch
    import timm
    import yaml
    from easydict import EasyDict
    i=q['identity']
    need((torch.__version__,np.__version__,timm.__version__,torch.version.cuda)==tuple(i[k] for k in ('torch_version','numpy_version','timm_version','torch_cuda_version')),'native software identity')
    need(torch.cuda.is_available() and torch.cuda.device_count()==1,'one CUDA device')
    torch.cuda.set_device(0); helper.configure_numeric(torch)
    helper.check_backend(importlib.import_module('extensions.chamfer_dist'),importlib.import_module('utils.pointnet2_utils'),importlib.import_module('pointnet2_ops.pointnet2_utils'))
    need(str(Path(importlib.import_module('pointnet2_ops._ext').__file__).resolve())==p['provider'][2]['path'],'PointNet2 native binary')
    loaded={}
    for key in ('encoder','factory','lqi_decoder','lqi_factory','scq_residual','scq_factory','prime_entry','prime_seeded_parent','oasg_head','oasg_entry'):
        loaded[key]=source(p['module_names'][key],p['implementation'][key])
    importlib.import_module('models.Transformer_utils').enable_bcsp_knn()
    cls=importlib.import_module('models.AdaPoinTr').AdaPoinTr
    config=json.loads(exact(p['static_config']).read_bytes())['model']
    need(config==yaml.safe_load(cfg.read_text())['model'],'same frozen model configuration')
    seeded=loaded['prime_seeded_parent']; oasg=loaded['oasg_entry']
    # Inspect the ORIGINAL seed guard, never replace or widen it.
    import ast
    _,tree=oasg._source(seeded._build,p['implementation']['prime_seeded_parent']['sha256'])
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_build')
    wanted=ast.parse("variant != 'M0' or type(seed) is not int or seed not in (2026112101, 2026112102)",mode='eval').body
    need(isinstance(node.body[0],ast.If) and ast.dump(node.body[0].test)==ast.dump(wanted),'original registered-seed guard')
    with torch.random.fork_rng(devices=[]):
        model,info=seeded._build(lambda:cls(EasyDict(config)),'M0',q['mother_seed'],seeded.native_mixer,artificial_fixture=False)
        model,_=loaded['lqi_factory']._install(model,info,seeded.native_mixer,False)
        model,_=loaded['scq_factory'].install(model,'B',None)
        model.base_model.forward=oasg._oasg_forward(model.base_model)
        torch.random.default_generator.manual_seed(q['head_seed'])
        model.base_model.coarse_pred=loaded['oasg_head'].ObservationAnchoredHead()
    need(info['seed']==q['mother_seed'] and sum(x.numel() for x in model.parameters())==39907012,'actual construction identity')
    helper.validate_model(model)
    checkpoint=torch.load(exact(q['checkpoint']),map_location='cpu',weights_only=True)
    need(checkpoint.get('scq_prime_run_identity')==dict(variant='A',fold='D',seed=2026112102) and checkpoint.get('epoch')==99 and checkpoint.get('updates')==3900,'checkpoint payload identity')
    model.load_state_dict(checkpoint['base_model'],strict=True); del checkpoint
    model.eval().to('cuda:0')
    for x in model.parameters(): x.requires_grad_(False)
    need(all(x.dtype==torch.float32 for x in model.parameters()),'FP32 donor')
    helper._MONITOR=None
    return model,torch,np

def phase_guard(q,out,phase):
    allowed={}
    allowed['native']={r['point']['path'] for r in q['cases']}|{q['checkpoint']['path']}
    allowed['D_replay']=allowed['native']|{r['D']['path'] for r in q['cases']}
    allowed['point_weights']=allowed['native']
    allowed['reference']=allowed['D_replay']|{r['G_reference']['path'] for r in q['cases']}
    def guard(event,args):
        if event!='open' or isinstance(args[0],int): return
        p=Path(os.fsdecode(args[0])).absolute()
        write=bool(args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_APPEND|os.O_TRUNC))
        if write: need(out in p.resolve().parents,'write outside fresh output')
        if p.suffix.lower() in ('.nrrd','.npz','.npy','.pth','.pt','.ckpt','.ply','.stl','.nii'):
            need(not any(x.is_symlink() for x in (p,*p.parents)),'payload symlink')
            need((not write and (str(p) in allowed[phase[0]] or out in p.parents)) or (write and out in p.parents),'phase-specific payload boundary')
    return guard

def to_cpu(torch,v):
    if isinstance(v,torch.Tensor): return v.detach().cpu()
    if isinstance(v,dict): return {k:to_cpu(torch,x) for k,x in v.items()}
    if isinstance(v,list): return [to_cpu(torch,x) for x in v]
    if isinstance(v,tuple): return tuple(to_cpu(torch,x) for x in v)
    return v

def point_weights(np,kernels,world,trace,tick):
    centers=trace.calls[0]['center_input_rows'].numpy(); donors=trace.calls[0]['donor_input_rows'].numpy()
    n=len(centers); C=np.zeros((n,16)); L=C.copy(); U=C.copy(); C0=C.copy(); rho=np.zeros(n); valid=np.zeros(n,bool); reasons=[]
    # Fixed point-only calculation. No D/G/reference object is an argument.
    for i,row in enumerate(centers):
        if i%64==0: tick()
        ids=[]
        for j in donors[i]:
            if int(j)!=int(row) and int(j) not in ids: ids.append(int(j))
        if not ids: reasons.append('EMPTY_NATIVE_SUPPORT'); continue
        normal=kernels.direction(world,world[row]); rho[i]=normal['rho']
        v=kernels.controls(world[ids]-world[row],normal['normal'],normal['rho'])
        reasons.append(v['reason']); valid[i]=v['valid']
        # Retain original K slots, including duplicate-index zero bookkeeping.
        slots=[int(np.flatnonzero(donors[i]==j)[0]) for j in ids]
        U[i,slots]=1/len(ids)
        if 'C0' in v: C0[i,slots]=v['C0']
        if v['valid']: C[i,slots]=v['C']; L[i,slots]=v['L']
        else: C[i]=U[i]; L[i]=U[i]  # unmatched contributes exactly zero difference.
    return dict(C=C,L=L,C0=C0,U=U,rho=rho,valid=valid,reason=np.asarray(reasons))

def reference_pass(np,reference,D,A,o,G,provenance,world,trace,check):
    begun=time.monotonic(); g=reference.build_graph(D,A,o); check(begun)
    s=g['surface']; xyz,axis,sign=s
    need(np.array_equal(g['surface'][0],provenance['face_table'][:,:3]),'exact reference face enumeration')
    other=xyz.copy(); other[np.arange(len(other)),axis]+=sign
    inside=np.all((other>=0)&(other<np.asarray(G.shape)),axis=1)
    J=np.zeros(len(other),bool); J[inside]=G[tuple(other[inside].T)]
    centers=trace.calls[0]['center_input_rows'].numpy(); donors=trace.calls[0]['donor_input_rows'].numpy()
    face=provenance['face_index']; codes=np.full(donors.shape,-1,np.int16); reasons=[]; reason_ids={}
    original=reference.bounded_paths
    try:
        for i,row in enumerate(centers):
            if i%16==0: check(begun)
            source=int(face[row]); cache={}
            # Reuse a single bounded source search per center, not one per edge.
            def cached(graph,f,radius):
                if f==source and radius!=3.:
                    if 'paths' not in cache: cache['paths']=original(graph,f,45.)
                    return {k:v for k,v in cache['paths'].items() if v<=radius+1e-6}
                return original(graph,f,radius)
            reference.bounded_paths=cached
            seen=set()
            for k,col in enumerate(donors[i]):
                col=int(col)
                if col==int(row) or col in seen: reason='SELF_OR_DUPLICATE'
                else:
                    seen.add(col); fi,fj=source,int(face[col])
                    v=reference.classify(g,fi,fj,world[row],world[col],region_i='J' if J[fi] else 'E',region_j='J' if J[fj] else 'E')
                    reason=v['reason_code']
                if reason not in reason_ids: reason_ids[reason]=len(reasons); reasons.append(reason)
                codes[i,k]=reason_ids[reason]
    finally: reference.bounded_paths=original
    check(begun)
    return dict(label_codes=codes,reason_names=np.asarray(reasons),J_D=J,graph_faces=len(g['centers']),reference_seconds=time.monotonic()-begun,full_centers=len(centers))

def run(q,out,event,sample,reference_deadline):
    phase=['native']; sys.addaudithook(phase_guard(q,out,phase))
    model,torch,np=prepare_model(q)
    obs=source('lgcs_native_observer_v1',q['bindings']['observer'])
    replay=source('lgcs_d_replay_v1',q['bindings']['replay'])
    kernels=source('lgcs_point_kernels_v1',q['bindings']['kernels'])
    reference=source('lgcs_reference_v1',q['bindings']['reference'])
    state=obs.state_hashes(model); rng=obs.rng_hashes(); budget=ForwardBudget(event); files=[]
    fold=json.loads(exact(q['parent']['fold']).read_bytes())['folds']['D']
    need(set(IDS)<=set(fold['train_case_ids']) and not set(IDS)&set(fold['dev_case_ids']),'D training-only pilot')
    for row in q['cases']:
        cid=row['case_id']; phase[0]='D_replay'; sample()
        exact(row['point']); exact(row['D'])
        with np.load(row['point']['path'],allow_pickle=False) as z: x=z['partial']
        D,A,o=replay.read_D(row['D']['path'],row['D']['sha256'])
        provenance=replay.replay_arrays(D,A,o,row['center'],row['scale'],x)
        with (out/(cid+'_D_rows.npz')).open('xb') as f:
            np.savez_compressed(f,row=provenance['row'],face_index=provenance['face_index'],face_key=provenance['face_key'],uv=provenance['uv'])
        event(dict(event='D_row_replay_pass',case_id=cid,normalization_delta=provenance['normalization_delta'],partial_sha256=provenance['partial_sha256'],face_table_sha256=provenance['face_table_sha256'],D_sha256=row['D']['sha256'],affine_rows=A.tolist(),origin=o.tolist()))
        phase[0]='native'; tensor=torch.from_numpy(x.copy())[None].cuda(); baseline=None; traces=[]
        for mode in ('baseline','observed1','observed2'):
            sample(); budget.claim(cid,mode)
            with torch.no_grad():
                if mode=='baseline':
                    output=model(tensor)
                    need(isinstance(output,tuple) and len(output)==2 and output[0].shape==(1,256,3) and output[1].shape==(1,8192,3),'baseline Native output shapes')
                    need(all(bool(torch.isfinite(t).all()) for t in output),'finite baseline')
                    baseline=tuple(t.detach().cpu().clone() for t in output)
                else:
                    with obs.NativeModelObserver(model,cid) as trace: output=model(tensor)
                    need(all(torch.equal(a,b.detach().cpu()) for a,b in zip(baseline,output)),'ordered baseline/observed Q/P byte identity')
                    traces.append(trace)
                    with (out/(cid+'_'+mode+'_trace.pt')).open('xb') as f:
                        torch.save(to_cpu(torch,dict(native=trace.records,calls=trace.local.calls,fps=trace.local.fps,pool=trace.local.pool,norm=trace.local.normalization)),f)
            torch.cuda.synchronize(); budget.done()
            need(obs.state_hashes(model)==state and obs.rng_hashes()==rng,'Native state and all RNG unchanged')
            need(torch.cuda.max_memory_allocated(0)<=q['resources']['torch_peak_bytes'],'PyTorch peak')
            event(dict(event='forward_complete',case_id=cid,mode=mode,completed=budget.completed)); sample()
        a,b=traces
        need(all(torch.equal(u['indices'],v['indices']) for u,v in zip(a.local.calls,b.local.calls)),'repeat actual KNN identity')
        need(all(torch.equal(u['indices'],v['indices']) for u,v in zip(a.local.fps,b.local.fps)),'repeat actual FPS identity')
        need(a.local.pool['z_sha256']==b.local.pool['z_sha256'],'repeat actual aggregation identity')
        phase[0]='point_weights'; world=x.astype(np.float64)*float(row['scale'])+np.asarray(row['center'])
        weights=point_weights(np,kernels,world,a.local,sample)
        with (out/(cid+'_point_weights.npz')).open('xb') as f: np.savez_compressed(f,**weights)
        phase[0]='reference'; G,B,b0=replay.read_D(row['G_reference']['path'],row['G_reference']['sha256'])
        need(D.shape==G.shape and np.array_equal(A,B) and np.array_equal(o,b0) and not np.any(D&G),'D/G exact shared physical grid and disjoint masks')
        def graph_check(begun):
            sample(); need(time.monotonic()-begun<=q['reference_wall_seconds'],'all-center reference600s cap')
        reference_deadline[0]=time.monotonic()+q['reference_wall_seconds']
        ref=reference_pass(np,reference,D,A,o,G,provenance,world,a.local,graph_check)
        reference_deadline[0]=None
        with (out/(cid+'_reference.npz')).open('xb') as f: np.savez_compressed(f,**ref)
        files.append(dict(case_id=cid,ordered_D_replay=True,observed_identity=True,reference_seconds=ref['reference_seconds'],full_centers=ref['full_centers']))
        del traces,a,b,weights,provenance,D,G,ref,tensor,baseline,output
    need(budget.started==budget.completed==6,'complete six-forward budget')
    final_state=obs.state_hashes(model); final_rng=obs.rng_hashes()
    need(final_state==state and final_rng==rng,'final donor state and all RNG unchanged')
    return dict(status='PILOT_IDENTITY_REFERENCE_RESOURCE_PASS_REQUIRES_FREEZE_AUDIT',cases=files,started=budget.started,completed=budget.completed,loss=0,backward=0,optimizer_step=0,state_before=state,state_after=final_state,RNG_before=rng,RNG_after=final_rng,science_gates_decided=False,B_group_authorized=False,candidate_GPU_kernel_validated=False)

def main():
    p=argparse.ArgumentParser()
    for k in ('request','request-sha256','authorization','authorization-sha256','runtime','runtime-sha256'): p.add_argument('--'+k,required=True)
    a=p.parse_args(); q=read_control(a.request,a.request_sha256)
    authorize(q,a.request_sha256,read_control(a.authorization,a.authorization_sha256),a.authorization_sha256,read_control(a.runtime,a.runtime_sha256))
    need([a.request,a.authorization,a.runtime]==[q['controls'][k] for k in ('request','authorization','runtime')],'exact controls')
    i=q['identity']; need((socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),os.environ.get('CUDA_VISIBLE_DEVICES'))==(i['hostname'],1000,i['python_realpath'],i['gpu_uuid']),'current identity')
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated short entry')
    need(time.time()+q['resources']['wall_seconds']<=datetime.fromisoformat(q['deadline']).timestamp(),'original deadline')
    for r in q['reused_assets']+list(q['bindings'].values())+list(q['payload_assets']): exact(r)
    need(str(Path(__file__).resolve())==q['bindings']['worker']['path'],'worker bytes/path')
    support=source('lgcs_frozen_support',q['parent']['p2_support'])
    out=Path(q['output']); need(not os.path.lexists(out) and out.parent.is_dir() and out.resolve()==out,'fresh canonical output')
    resources=dict(identity=i,resources=q['resources']); support.resources(resources,out,initial=True)
    out.mkdir(); stop=threading.Event(); lock=threading.Lock(); begun=time.monotonic(); reference_deadline=[None]
    for key,value in q['environment'].items(): os.environ[key]=str(value)
    for key in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):
        target=out/key; target.mkdir(); os.environ[key]=str(target)
    def event(v):
        with lock,(out/'events.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps(v,allow_nan=False)+'\n')
    def sample():
        need(time.monotonic()-begun<=q['resources']['wall_seconds'],'total pilot wall cap')
        need(reference_deadline[0] is None or time.monotonic()<=reference_deadline[0],'reference wall cap including graph construction')
        event(dict(event='resources',**support.resources(resources,out)))
    def monitor():
        while not stop.wait(2):
            try: sample()
            except BaseException:
                try: event(dict(event='resource_failure',traceback=traceback.format_exc()))
                finally: os._exit(29)
    thread=threading.Thread(target=monitor,daemon=True); thread.start()
    try:
        result=run(q,out,event,sample,reference_deadline)
        stop.set(); thread.join(20); need(not thread.is_alive(),'monitor closed')
        manifest=[dict(file=x.name,bytes=x.stat().st_size,sha256=digest(x)) for x in sorted(out.iterdir()) if x.is_file()]
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        result['request_sha256']=a.request_sha256
        with (out/'completion.json').open('x',encoding='utf-8') as f: json.dump(result,f,indent=2,allow_nan=False)
        return 0
    except BaseException:
        event(dict(event='failure',traceback=traceback.format_exc())); raise
    finally:
        stop.set(); thread.join(20)

if __name__=='__main__': raise SystemExit(main())
