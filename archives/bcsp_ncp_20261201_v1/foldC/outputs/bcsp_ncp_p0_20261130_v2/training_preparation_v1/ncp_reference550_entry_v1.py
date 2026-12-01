"""Separately authorized reference550 worker; no calibration/training/optimizer."""
import argparse,copy,hashlib,importlib.util,json,os,shutil,socket,sys,threading,time,traceback
from pathlib import Path
sys.dont_write_bytecode=True
def need(v,s):
    if not v:raise ValueError(s)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def exact(r):
    p=Path(r['path']);need(p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),'exact path')
    need(p.stat().st_size==r['bytes'] and sha(p)==r['sha256'],'exact bytes '+str(p));return p
def load(name,r):
    p=exact(r);s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def authorize(q,qh,a):
    need(a==dict(action='NCP_REFERENCE550_ONCE',request_sha256=qh,counts=q['counts'],automatic_retry=False,training=False),'exact separate reference authorization')
def validate_manifest(m,core):
    need(set(m['folds'])=={'C','D'},'two folds')
    for fold,f in m['folds'].items():
        need(len(f['cases'])==315 and set(f['cases'])==set(f['canonical_ids']),'exact full315 assets')
        core.validate_batches(fold,f['canonical_ids'],list(f['reused_references']),f['batches'])
        slots=set()
        for cid,r in f['reused_references'].items():
            need(r['format']=='batch_pth_slot' and 0<=r['slot']<8,'audited reused reference format/slot')
            key=(r['file']['path'],r['slot']);need(key not in slots,'duplicate reused reference slot');slots.add(key)
        for cid,r in f['cases'].items():
            need(r['fold']==fold and r['role']=='train' and r['mother_sha256']==f['mother_sha256'],'case/mother identity')
            if cid not in f['reused_references']:need('input' in r and 'array_hashes' in r,'restored input for each new reference')
def execute(q,qh,authorization):
    authorize(q,qh,authorization);need(socket.gethostname()==q['identity']['hostname'] and os.getuid()==1000,'container identity')
    need(str(Path(sys.executable).resolve())==q['identity']['python_realpath'] and sys.version.split()[0]==q['identity']['python_version'],'interpreter identity')
    need(os.environ.get('CUDA_VISIBLE_DEVICES')==q['identity']['gpu_uuid'],'GPU selector')
    rt=load('ncp_ref550_runtime',q['sources']['runtime'])
    def smi():
        import subprocess
        i=q['identity'];x=subprocess.run(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8)
        need(x.returncode==0,'SMI '+x.stderr);g=[v.strip() for v in x.stdout.strip().split(',')]
        need(g[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')],'GPU/driver identity');return g
    g=smi();need(int(g[4])<=256 and int(g[3])-int(g[4])>=20480,'idle/free GPU')
    for r in list(q['sources'].values())+q['dependencies']+[q['manifest']]:exact(r)
    m=json.loads(exact(q['manifest']).read_bytes())
    core=load('ncp_ref550_core',q['sources']['core']);validate_manifest(m,core)
    extra=[]
    for f in m['folds'].values():
        extra.append(f['N_FC'])
        extra += [v['file'] for v in f['reused_references'].values()]
        extra += [r['input'] for cid,r in f['cases'].items() if cid not in f['reused_references']]
    extra=list({r['path']:r for r in extra}.values())
    for r in extra:exact(r)
    out=rt.clean(q['output']);need(out.parent.is_dir() and not os.path.lexists(out),'fresh output')
    need(shutil.disk_usage(out.parent).free>=q['resources']['minimum_disk_bytes']+q['resources']['output_bytes'],'disk reserve')
    need(shutil.disk_usage(out.parent).free>=q['staged_storage']['required_staged_start_free_bytes'],'full staged-group peak reserve')
    need(int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024>=q['resources']['rss_bytes'],'available host RAM')
    need(time.time()<q['deadline_epoch'],'calendar deadline')
    out.mkdir();started=time.monotonic();stop=threading.Event();policy=None;failure=None;fc=None;baseline=None;before=None;budget=core.Budget();results=[];refs={};events=[]
    def save(name,v):
        with (out/name).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,allow_nan=False,indent=2);f.flush();os.fsync(f.fileno())
    def sample():
        import resource
        gpu=smi();rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024;peak=torch.cuda.max_memory_allocated()
        need(time.monotonic()-started<=q['resources']['wall_seconds'] and time.time()<q['deadline_epoch'],'wall/deadline')
        need(rss<=q['resources']['rss_bytes'] and peak<=q['resources']['torch_peak_bytes'] and int(gpu[4])<=22000,'memory cap')
        need(shutil.disk_usage(out).free>=q['resources']['minimum_disk_bytes'] and sum(p.stat().st_size for p in out.iterdir() if p.is_file())<=q['resources']['output_bytes'],'disk/output cap')
        return dict(seconds=time.monotonic()-started,rss_bytes=rss,torch_peak_bytes=peak,gpu=gpu)
    def watchdog():
        while not stop.wait(2):
            try:sample()
            except BaseException:
                try:save('watchdog_failure.json',dict(traceback=traceback.format_exc(),restoration_certified=False))
                finally:os._exit(70)
    rng=None;restoration={}
    try:
        sys.path.insert(0,q['site_packages']);import torch,numpy as np
        need(torch.__version__==q['identity']['torch_version'] and np.__version__==q['identity']['numpy_version'] and torch.version.cuda==q['identity']['torch_cuda_version'],'numerical runtime')
        torch.set_num_threads(2);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        torch.cuda.set_device(0);torch.cuda.init();torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
        rng=rt.rng_capture(torch,np);rng_hash=rt.rng_fingerprint(torch,np,rng)
        binding=load('ncp_reference_binding_v1',q['sources']['binding']);core=load('ncp_ref550_core',q['sources']['core'])
        legacy=load('ncp_ref550_legacy',q['sources']['legacy']);chamfer=load('ncp_ref550_chamfer',q['sources']['chamfer']);need(chamfer.chamfer is None,'original torch fallback backend only')
        bridge=legacy.FrozenChamferBridge(chamfer);fc=rt.build_fc(torch,q['sources']['mlp'],q['sources']['head']).cuda().eval()
        fc.load_state_dict(rt.head_state(torch,m['folds']['C']['N_FC']),strict=True)
        for p in fc.parameters():p.requires_grad_(False);p.grad=None
        baseline=copy.deepcopy(fc.state_dict());before=rt.fingerprint(torch,fc)
        reads=[q['request_path'],q['authorization_path'],q['manifest']['path']]+[r['path'] for r in list(q['sources'].values())+q['dependencies']+extra]
        policy=rt.FilePolicy(reads,[str(out/n) for n in q['output_files']],q['environment_readonly_roots']);policy.install()
        thread=threading.Thread(target=watchdog,daemon=True);thread.start()
        for fold,f in m['folds'].items():
            fc.load_state_dict(rt.head_state(torch,f['N_FC']),strict=True);refs[fold]=dict(f['reused_references'])
            budget.seen.update((fold,c) for c in f['reused_references'])
            for scope in f['batches']:
                fields={k:[] for k in ('H','Q','G','labels','scale','P0')}
                for cid in scope['valid_ids']:
                    r=f['cases'][cid]
                    with np.load(exact(r['input']),allow_pickle=False) as z:
                        for k in fields:
                            v=z[k];need(hashlib.sha256(v.tobytes()).hexdigest()==r['array_hashes'][k],'input array bytes '+cid+'/'+k);fields[k].append(v.copy())
                n=len(scope['valid_ids']);fields['H'] += [fields['H'][0]]*(8-n);fields['Q'] += [fields['Q'][0]]*(8-n)
                batch={k:torch.from_numpy(np.concatenate(v) if k=='scale' else np.stack(v)).cuda() for k,v in fields.items()}
                batch.update(training_ids=set(f['canonical_ids']),mother_sha256=f['mother_sha256'],provenance=[f['cases'][c] for c in scope['valid_ids']])
                reference,event=core.materialize(fc,bridge,batch,fold,scope,budget);sample()
                for i,cid in enumerate(scope['valid_ids']):
                    name=fold+'_'+cid+'_native_reference.npz'
                    with (out/name).open('xb') as fp:
                        np.savez_compressed(fp,native=reference.native[i].cpu().numpy(),labels=reference.labels[i].cpu().numpy(),scale=reference.scale[i:i+1].cpu().numpy(),masks=reference.masks[i].cpu().numpy());fp.flush();os.fsync(fp.fileno())
                    refs[fold][cid]=dict(format='case_npz',file=dict(path=str(out/name),bytes=(out/name).stat().st_size,sha256=sha(out/name)),case_id=cid,fold=fold,role='train',target_sha256=binding.sha(batch['G'][i]),native_sha256=binding.sha(reference.native[i]),labels_sha256=binding.sha(reference.labels[i]),scale_sha256=binding.sha(reference.scale[i:i+1]),masks_sha256=binding.sha(reference.masks[i]),mother_sha256=f['mother_sha256'],cache_sha256=f['cases'][cid]['cache_sha256'])
                events.append(event);del batch,reference
        need(budget.counts==core.LIMITS and len(budget.seen)==630 and all(len(r)==315 for r in refs.values()),'complete550 plus80 reuse and exact calls')
        save('reference_index630.json',dict(status='COMPLETE_PENDING_FORMAL_FREEZE_AUDIT',folds={f:dict(cases=r,formal_freeze_pass=False) for f,r in refs.items()},counts=budget.counts))
        save('batch_events70.json',events);save('resources.json',sample())
    except BaseException:failure=traceback.format_exc()
    finally:
        stop.set()
        if 'thread' in locals():thread.join(timeout=10)
        try:
            if fc is not None and baseline is not None:
                fc.load_state_dict(baseline,strict=True);restoration.update(model_before=before,model_after=rt.fingerprint(torch,fc));need(restoration['model_before']==restoration['model_after'],'teacher state restore')
            if rng is not None:
                rt.rng_restore(torch,np,rng);restoration.update(rng_before=rng_hash,rng_after=rt.rng_fingerprint(torch,np,rt.rng_capture(torch,np)));need(restoration['rng_before']==restoration['rng_after'],'RNG restore')
            restoration['pass']=rng is not None and baseline is not None
        except BaseException:failure=(failure or '')+'\nRESTORATION\n'+traceback.format_exc();restoration['pass']=False
        if policy is not None:policy.active=False
        save('restoration.json',restoration)
        if failure:save('failure.json',dict(status='FAILED_STOP_NO_RETRY',traceback=failure,counts=budget.counts))
        records=[dict(name=p.name,bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(out.iterdir()) if p.is_file()]
        save('completion.json',dict(status='FAILED_STOP' if failure else 'COMPLETE_PENDING_FORMAL_FREEZE_AUDIT',counts=budget.counts,files=records,request_sha256=qh,optimizer_step=0,backward=0,autograd_grad=0,full_Native_forward=0,seconds=time.monotonic()-started,restoration_pass=restoration.get('pass',False)))
    return 1 if failure else 0
def main():
    p=argparse.ArgumentParser()
    for k in ('request','request-sha256','authorization','authorization-sha256'):p.add_argument('--'+k,required=True)
    a=p.parse_args();need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated -I -S -B')
    need(sha(a.request)==a.request_sha256 and sha(a.authorization)==a.authorization_sha256,'control SHA256')
    q=json.loads(Path(a.request).read_bytes());need(q['request_path']==a.request and q['authorization_path']==a.authorization and Path(__file__).resolve()==Path(q['sources']['entry']['path']),'exact control and entry paths')
    return execute(q,a.request_sha256,json.loads(Path(a.authorization).read_bytes()))
if __name__=='__main__':sys.exit(main())
