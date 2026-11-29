"""Bounded SBC P1 graph:20 native,35 extra FC,23 autograd,28 backward,0 step."""
import copy,math,statistics,struct

LIMITS=dict(full_forward=20,native_FC_calls=20,extra_FC_forward=35,autograd_grad=23,backward=28,optimizer_step=0)
def need(ok,msg):
    if not ok:raise ValueError(msg)
class Budget:
    def __init__(self,emit):self.counts={k:0 for k in LIMITS};self.emit=emit
    def tick(self,k):
        self.counts[k]+=1;need(self.counts[k]<=LIMITS[k],k+' ceiling');self.emit(dict(event='call',kind=k,counts=dict(self.counts)))
    def complete(self):need(self.counts==LIMITS,'complete exact P1 budget')
def norm(torch,grads):return math.sqrt(sum(float(g.detach().double().square().sum()) for g in grads))
def describe(torch,grads,names):
    need(len(grads)==5 and all(g is not None and bool(torch.isfinite(g).all()) for g in grads),'missing/nonfinite FC/P gradient')
    return dict(grad_FC=norm(torch,grads[:4]),grad_P=norm(torch,grads[4:]),
        parameters={n:dict(norm=norm(torch,[g]),nonzero=int((g!=0).sum()),numel=g.numel()) for n,g in zip(names,grads[:4])})
def cosine(torch,a,b):
    na,nb=norm(torch,a),norm(torch,b)
    return None if min(na,nb)<=1e-12 else sum(float((x.double()*y.double()).sum()) for x,y in zip(a,b))/(na*nb)
def compare_grad(torch,a,b):
    diff=[x-y for x,y in zip(a,b)];den=norm(torch,b);need(den>1e-12,'numeric gradient denominator')
    maximum=max(float(x.abs().max()) for x in diff);relative=norm(torch,diff)/den
    need(maximum<=1e-6 and relative<=1e-4,'fixed numeric gradient gate')
    return dict(max_abs=maximum,relative_L2=relative)
def tensor_error(torch,a,b):
    need(a.shape==b.shape and a.dtype==b.dtype,'identity tensor contract')
    return float((a-b).abs().max())
def run(torch,np,model,donor,fc,loss,bridge,batches,ledger,data,capture,original,ops,emit,sample):
    """Callbacks separate frozen loading/observation from this counted graph."""
    budget=Budget(emit);fc.check_fc(model)
    need(not any(p.requires_grad for p in model.parameters()),'initial frozen mother')
    before=fc.fingerprint(model);names=list(fc.FC_SHAPES);enabled=[False]
    def protected():
        now=fc.fingerprint(model)
        need(now['state']==before['state'] and now['buffers']==before['buffers'] and now['modes']==before['modes'] and now['rng']==before['rng'],'protected state/buffer/mode/RNG')
        need(all(p.grad is None for n,p in model.named_parameters() if n not in fc.FC_SHAPES),'prefix gradient')
        need(all(p.requires_grad==(enabled[0] and n in fc.FC_SHAPES) for n,p in model.named_parameters()),'exact trainable boundary')
    def enable(value):
        enabled[0]=value
        for n,p in model.named_parameters():p.requires_grad_(value and n in fc.FC_SHAPES);p.grad=None
    def fc_forward(h,q):budget.tick('extra_FC_forward');return fc.replay_fc(model,h,q)
    def gradients(value,p,retain):
        budget.tick('autograd_grad')
        g=torch.autograd.grad(value,tuple(dict(model.named_parameters())[n] for n in names)+(p,),retain_graph=retain,allow_unused=True)
        describe(torch,g,names);return tuple(x.detach() for x in g)
    native_records=[];repeats={};limits={}
    for row in ledger['full_forward_schedule']:
        if row['phase']=='initial_state_load_path':
            protected();model.load_state_dict(donor,strict=True)
            if row['arm']!='N':model.decode_head.load_state_dict({n.removeprefix('decode_head.'):donor[n] for n in names},strict=True)
            protected()
        budget.tick('full_forward');budget.tick('native_FC_calls')
        observed=capture(model,row['case_id']);cache=data(row['case_id']);errors={k:tensor_error(torch,observed[k],cache[k]) for k in ('H','Q','P0')}
        if row['phase']=='native_repeat':
            repeats.setdefault(row['case_id'],[]).append(observed)
            if row['repeat']==5:
                values=repeats[row['case_id']]
                err=max(tensor_error(torch,a[k],values[0][k]) for a in values for k in ('H','Q','P0'))
                tol=max(1e-6,2*err);need(tol<=1e-5,'native repeat exceeds fixed ceiling');limits[row['case_id']]=tol
                need(all(max(tensor_error(torch,a[k],cache[k]) for k in ('H','Q','P0'))<=tol for a in values),'cache/native repeat drift')
        else:need(max(errors.values())<=limits[row['case_id']],'initial-load path identity')
        # A non-byte-equal Q needs the predeclared geometry score check, not a silent waiver.
        q_exact=torch.equal(observed['Q'],cache['Q'])
        geometry=None if q_exact else ops.coarse_geometry(observed['Q'],cache['Q'],cache)
        native_records.append(dict(condition=row,max_abs=errors,Q_byte_equal=q_exact,geometry=geometry))
        protected();sample()
    del repeats
    b8=[]
    with torch.no_grad():
        for row in ledger['extra_FC_schedule'][:2]:
            batch=ops.batch(row['batch']);p=fc_forward(batch['H'],batch['Q'])
            err=tensor_error(torch,p,batch['P0']);need(err<=max(limits.values()),'B8 cache replay frozen repeat bound')
            b8.append(dict(batch=row['batch'],padding=row['padding'],max_abs=err));del batch,p
    enable(True);rows=[];numeric=[]
    for index,ids in enumerate(batches):
        batch=ops.batch(ids);p=fc_forward(batch['H'],batch['Q']);g=batch['G']
        region=loss.bind_regions(g,batch['labels'],ids,batch['region_records'])
        l0,coarse,dense,d=bridge.l0(batch['Q'],p,g)
        objectives={'L0':l0,'H':loss.auxiliary(d,g,'H',regions=region),
            'B':loss.auxiliary(d,g,'B',batch['scale']), 'S':loss.auxiliary(d,g,'S',batch['scale'],region)}
        values={k:float(v.detach()) for k,v in objectives.items()};grads={}
        for k,value in objectives.items():grads[k]=gradients(value,p,retain=True)
        row=dict(L0=values['L0'],coarse_cd=float(coarse.detach()),dense_cd=float(dense.detach()),batch_index=index,batch=ids,
                 L0_gradient=describe(torch,grads['L0'],names),
                 **{k:describe(torch,grads[k],names) for k in ('H','B','S')})
        row['grad_L0_FC']=row['L0_gradient']['grad_FC'];row['grad_L0_P']=row['L0_gradient']['grad_P']
        for k in ('H','B','S'):
            row[k]['value']=values[k];row[k]['cos_FC_to_L0']=cosine(torch,grads[k][:4],grads['L0'][:4]);row[k]['cos_P_to_L0']=cosine(torch,grads[k][4:],grads['L0'][4:])
        base=grads['L0'];base_value=values['L0']
        del objectives,l0,coarse,dense,d,value
        if index==0:
            ref_grads=[];ref_values=[]
            for n in range(3):
                if n<2:v=original(batch['Q'],p,g)
                else:
                    v,ref_coarse,ref_dense,distance=bridge.l0(batch['Q'],p,g);del ref_coarse,ref_dense,distance
                gg=gradients(v,p,retain=n<2);ref_values.append(float(v.detach()));ref_grads.append(gg);del v,gg
            for a,b,label in [(0,1,'original_repeat'),(2,None,'bridge_repeat'),(0,None,'bridge_vs_original')]:
                aa=ref_grads[a];bb=base if b is None else ref_grads[b]
                av=ref_values[a];bv=base_value if b is None else ref_values[b]
                need(abs(av-bv)<=1e-6,'fixed loss numeric gate')
                numeric.append(dict(check=label,loss_abs=abs(av-bv),FC=compare_grad(torch,aa[:4],bb[:4]),P=compare_grad(torch,aa[4:],bb[4:])))
            del ref_grads,ref_values
        rows.append(row);emit(dict(event='calibration_batch',record=row));del p,g,batch,region,grads,base;protected();sample()
    coefficients=loss.freeze_lambdas(rows)
    encoding={k:dict(value=coefficients[k],hex=coefficients[k].hex(),binary64_hex=struct.pack('>d',coefficients[k]).hex(),
               effective_FP32=float(np.float32(coefficients[k])),effective_FP32_hex=np.float32(coefficients[k]).tobytes().hex()) for k in ('lambda_H','lambda_band')}
    emit(dict(event='lambda_frozen',encoding=encoding,ratios=coefficients['ratios']))
    timing={};saved_head=model.decode_head
    try:
        for arm in ('R','H','B','S'):
            model.decode_head=copy.deepcopy(saved_head).eval();enable(True);batch=ops.batch(batches[0])
            regions=None if arm in ('R','B') else loss.bind_regions(batch['G'],batch['labels'],batches[0],batch['region_records'])
            times=[];ops.reset_peak()
            for i in range(7):
                for param in model.parameters():param.grad=None
                ops.synchronize();start=ops.time()
                pred=fc_forward(batch['H'],batch['Q'])
                coefficient=0. if arm=='R' else coefficients['lambda_H' if arm=='H' else 'lambda_band']
                terms=loss.objective(bridge,batch['Q'],pred,batch['G'],arm,coefficient,batch['scale'],regions)
                budget.tick('backward');terms['loss'].backward()
                grads_fc=[p.grad for n,p in model.named_parameters() if n in fc.FC_SHAPES]
                need(all(t is not None and bool(torch.isfinite(t).all()) for t in grads_fc),'timed FC gradients')
                ops.synchronize();duration=ops.time()-start;need(duration>0,'positive duration')
                if i>=2:times.append(duration)
                del pred,terms,grads_fc
                for param in model.parameters():param.grad=None
                sample();protected()
            peak=ops.peak();need(peak<=20*1024**3,'absolute peak20GiB')
            need(ops.free_bytes()>=1024**3,'GPU free reserve1GiB')
            timing[arm]=dict(samples=times,P50=statistics.median(times),peak_allocated_bytes=peak)
            emit(dict(event='timing_arm',arm=arm,record=timing[arm]))
            del batch,regions
        for arm in ('H','B','S'):
            need(timing[arm]['P50']<=1.25*timing['R']['P50'],'P50 ratio cap')
            need(timing[arm]['peak_allocated_bytes']<=timing['R']['peak_allocated_bytes']+512*1024**2,'relative peak512MiB')
    finally:model.decode_head=saved_head;enable(False)
    protected();need(fc.fingerprint(model)==before,'final full state/RNG/flags');budget.complete()
    return dict(status='P1_NUMERIC_GRADIENT_RESOURCE_PASS',counts=budget.counts,calibration=rows,
        lambda_freeze=encoding,numeric=numeric,native_identity=native_records,B8_replays=b8,timing=timing,
        before=before,after=fc.fingerprint(model),training_authorized=False)
