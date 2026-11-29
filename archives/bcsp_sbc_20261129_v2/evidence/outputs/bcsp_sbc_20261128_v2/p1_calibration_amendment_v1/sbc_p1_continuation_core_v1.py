"""Cache-only one-time amended P1: 0 full,28 FC,13 grad,28 backward,0 step."""
import copy,math,statistics,struct,traceback
LIMITS=dict(full_forward=0,native_FC_calls=0,extra_FC_forward=28,autograd_grad=13,backward=28,optimizer_step=0)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def norm(torch,gs):return math.sqrt(sum(float(g.detach().double().square().sum()) for g in gs))
def describe(torch,gs,names):
 need(len(gs)==5 and all(g is not None and bool(torch.isfinite(g).all()) for g in gs),'finite connected fourFC/P gradients')
 return dict(FC=norm(torch,gs[:4]),P=norm(torch,gs[4:]),parameters={n:dict(norm=norm(torch,[g]),nonzero=int((g!=0).sum()),numel=g.numel()) for n,g in zip(names,gs[:4])})
def comparison(torch,a,b):
 need(len(a)==len(b) and all(bool(torch.isfinite(x).all()) and bool(torch.isfinite(y).all()) for x,y in zip(a,b)),'comparison finite')
 delta=[x-y for x,y in zip(a,b)];den=norm(torch,b);need(den>1e-12,'nondegenerate gradient comparison')
 r=dict(max_abs=max(float(d.abs().max()) for d in delta),relative_L2=norm(torch,delta)/den)
 r['pass']=r['max_abs']<=1e-6 and r['relative_L2']<=1e-4;return r
def norm_comparison(actual,expected):
 need(math.isfinite(actual) and math.isfinite(expected) and expected>1e-12,'norm comparison denominator')
 error=abs(actual-expected);return dict(actual=actual,expected=expected,abs_error=error,relative_error=error/expected,pass_gate=(error<=1e-6 or error/expected<=1e-4))
def calibrate(np,loss,rows,emit):
 need(len(rows)==5,'frozen five calibration rows')
 ratios={a:[] for a in ('H','B','S')}
 for r in rows:
  need(all(math.isfinite(r[k]) and r[k]>1e-12 for k in ('L0','grad_L0_FC','grad_L0_P')),'calibration denominators')
  for a in ratios:
   v=[r[a][k] for k in ('value','grad_FC','grad_P')];need(all(math.isfinite(x) and x>=0 for x in v),'calibration numerator')
   ratios[a].append(tuple(x/r[k] for x,k in zip(v,('L0','grad_L0_FC','grad_L0_P'))))
 def choose(arms):
  return min(.1,*[limit/max(v[j] for a in arms for v in ratios[a]) if max(v[j] for a in arms for v in ratios[a])>0 else math.inf for j,limit in enumerate((.2,.25,.5))])
 candidate=dict(lambda_H=choose(('H',)),lambda_band=choose(('B','S')))
 enc={k:dict(value=v,binary64_hex=struct.pack('>d',v).hex(),float_hex=v.hex(),effective_FP32=float(np.float32(v)),effective_FP32_hex=struct.pack('>f',v).hex()) for k,v in candidate.items()}
 gates={}
 for a,rs in ratios.items():
  lam=candidate['lambda_H' if a=='H' else 'lambda_band'];effective=float(np.float32(lam))
  gates[a]=dict(weighted=[dict(loss=lam*v[0],FC=lam*v[1],P=lam*v[2]) for v in rs],effective_batches=sum(lam*v[1]>=.02 for v in rs),
    FP32_coefficient_weighted=[dict(loss=effective*v[0],FC=effective*v[1],P=effective*v[2]) for v in rs])
 emit(dict(event='calibration_candidate',encoding=enc,ratios=ratios,gates=gates,source='frozen old five batches; no fresh calibration forward'))
 frozen=loss.freeze_lambdas(rows);need(all(frozen[k]==v for k,v in candidate.items()),'same unique parsed calibration formula')
 for a,g in gates.items():
  need(sum(v['FC']>=.02-1e-6 for v in g['FP32_coefficient_weighted'])>=4,'FP32 effective FC batches')
  need(all(v['loss']<=.2+1e-6 and v['FC']<=.25+1e-6 and v['P']<=.5+1e-6 for v in g['FP32_coefficient_weighted']),'FP32 coefficient protected ratios')
 emit(dict(event='lambda_frozen_for_admission',encoding=enc,training_authorized=False));return candidate,enc
def run(torch,np,model,fc,loss,bridge,rows,ids,ops,original,emit,sample):
 counts={k:0 for k in LIMITS};phase='begin';saved_head=model.decode_head;before=None;enabled=False;primary=None;restoration=None
 def tick(k):
  need(counts[k]<LIMITS[k],k+' ceiling');counts[k]+=1;emit(dict(event='call',phase=phase,kind=k,counts=dict(counts)))
 def enable(on):
  nonlocal enabled
  enabled=on
  for n,p in model.named_parameters():p.requires_grad_(on and n in fc.FC_SHAPES);p.grad=None
 def protected():
  now=fc.fingerprint(model)
  need(all(now[k]==before[k] for k in ('state','buffers','modes','rng')),'protected state/buffer/mode/RNG')
  need(all(p.requires_grad==(enabled and n in fc.FC_SHAPES) for n,p in model.named_parameters()),'exact FC trainability')
  need(all(p.grad is None for n,p in model.named_parameters() if n not in fc.FC_SHAPES),'prefix grad absent')
 names=list(fc.FC_SHAPES)
 def grad(v,p):
  tick('autograd_grad');gs=torch.autograd.grad(v,tuple(dict(model.named_parameters())[n] for n in names)+(p,),retain_graph=True,allow_unused=True)
  describe(torch,gs,names);return tuple(g.detach() for g in gs)
 try:
  fc.check_fc(model);need(not any(p.requires_grad for p in model.parameters()),'initial donor fully frozen')
  before=fc.fingerprint(model);emit(dict(event='state_before',fingerprint=before,counts=dict(counts)))
  need(len(rows)==5 and rows[0]['batch']==ids,'fixed first calibration batch');phase='frozen_calibration'
  coefficients,encoding=calibrate(np,loss,rows,emit);timing={};numeric=[];weighted=[]
  for arm in ('R','H','B','S'):
   phase=arm+'_warmup';model.decode_head=copy.deepcopy(saved_head).eval();enable(True);protected();b=ops.batch(ids)
   regions=None if arm in ('R','B') else loss.bind_regions(b['G'],b['labels'],ids,b['region_records'])
   times=[];ops.reset_peak()
   for i in range(7):
    phase=arm+('_warmup_' if i<2 else '_measure_')+str(i)
    for p in model.parameters():p.grad=None
    ops.synchronize();start=ops.time();tick('extra_FC_forward');pred=fc.replay_fc(model,b['H'],b['Q'])
    coefficient=0. if arm=='R' else coefficients['lambda_H' if arm=='H' else 'lambda_band']
    terms=loss.objective(bridge,b['Q'],pred,b['G'],arm,coefficient,b['scale'],regions)
    if i==0:
     error=float((pred-b['P0']).abs().max());emit(dict(event='cache_FC_identity',arm=arm,max_abs=error,hard_cap=1e-5))
     need(error<=1e-5,'frozen cache replay hard ceiling')
     base_value=float(terms['L0'].detach());gb=grad(terms['L0'],pred)
     if arm=='R':
      # Release each downstream dense-distance graph before creating the next.
      del terms;ref_values=[];ref_grads=[]
      for j in range(3):
       if j<2:v=original(b['Q'],pred,b['G'])
       else:
        v,coarse,dense,d=bridge.l0(b['Q'],pred,b['G']);del coarse,dense,d
       ref_values.append(float(v.detach()));ref_grads.append(grad(v,pred))
       if j<2:del v
      for a,c,name in ((0,1,'original_repeat'),(2,None,'bridge_repeat'),(0,None,'bridge_vs_original')):
       rv=base_value if c is None else ref_values[c];rg=gb if c is None else ref_grads[c]
       record=dict(check=name,loss_abs=abs(ref_values[a]-rv),FC=comparison(torch,ref_grads[a][:4],rg[:4]),P=comparison(torch,ref_grads[a][4:],rg[4:]))
       emit(dict(event='numeric_check',record=record));numeric.append(record)
       need(record['loss_abs']<=1e-6 and record['FC']['pass'] and record['P']['pass'],'actual original loss numeric equivalence')
      total=v;del ref_values,ref_grads,v
     else:
      weighted_aux=coefficient*terms['auxiliary'];gw=grad(weighted_aux,pred);gt=grad(terms['loss'],pred)
      effective=float(np.float32(coefficient));expected=tuple(a+b for a,b in zip(gb,gw));dg=describe(torch,gw,names);base=describe(torch,gb,names)
      record=dict(arm=arm,coefficient=coefficient,effective_FP32=effective,actual_weighted_gradient=dg,baseline_gradient=base,
        FC_sum=comparison(torch,gt[:4],expected[:4]),P_sum=comparison(torch,gt[4:],expected[4:]),
        frozen_FC_norm=norm_comparison(dg['FC'],effective*rows[0][arm]['grad_FC']),frozen_P_norm=norm_comparison(dg['P'],effective*rows[0][arm]['grad_P']),
        ratios=dict(loss=float(weighted_aux.detach())/base_value,FC=dg['FC']/base['FC'],P=dg['P']/base['P']))
      emit(dict(event='actual_weighted_gradient',record=record));weighted.append(record)
      need(record['FC_sum']['pass'] and record['P_sum']['pass'] and record['frozen_FC_norm']['pass_gate'] and record['frozen_P_norm']['pass_gate'],'actual weighted gradient linearity/frozen norm')
      rr=record['ratios'];need(rr['loss']<=.2+1e-6 and rr['FC']<=.25+1e-6 and rr['P']<=.5+1e-6 and rr['FC']>=.02-1e-6,'actual weighted first-batch protection/effectiveness')
      total=terms['loss'];del gw,gt,expected,dg,base,weighted_aux,terms
     del gb
    else:total=terms['loss'];del terms
    tick('backward');total.backward();del total
    gs=[p.grad for n,p in model.named_parameters() if n in fc.FC_SHAPES]
    need(len(gs)==4 and all(g is not None and bool(torch.isfinite(g).all()) for g in gs),'finite actual backward FC gradient')
    ops.synchronize();duration=ops.time()-start;need(duration>0,'positive timing')
    if i>=2:times.append(duration)
    emit(dict(event='FC_iteration',arm=arm,repeat=i,measured=i>=2,seconds=duration))
    del pred,gs
    for p in model.parameters():p.grad=None
    sample();protected()
   peak=ops.peak();free=ops.free_bytes();record=dict(samples=times,P50=statistics.median(times),peak_allocated_bytes=peak,free_bytes=free)
   emit(dict(event='timing_arm',arm=arm,record=record));timing[arm]=record
   need(peak<=20*1024**3 and free>=1024**3,'absolute peak/free reserve')
   del b,regions
  phase='relative_resource_gates'
  for arm in ('H','B','S'):
   gate=dict(arm=arm,P50_ratio=timing[arm]['P50']/timing['R']['P50'],extra_peak_bytes=timing[arm]['peak_allocated_bytes']-timing['R']['peak_allocated_bytes'])
   emit(dict(event='relative_resource_gate',record=gate))
   need(gate['P50_ratio']<=1.25 and gate['extra_peak_bytes']<=512*1024**2,'unchanged relative resource gates')
  need(counts==LIMITS,'exact continuation counts')
  result=dict(status='AMENDED_P1_CACHE_NUMERIC_GRADIENT_RESOURCE_PASS',counts=dict(counts),lambda_freeze=encoding,numeric=numeric,weighted=weighted,timing=timing,
    before=before,training_authorized=False,old_P1_result='FAILED_NOT_ADMITTED_UNCHANGED',native_identity_detail_not_recreated=True)
 except BaseException:
  primary=traceback.format_exc();emit(dict(event='core_failure',phase=phase,counts=dict(counts),traceback=primary));raise
 finally:
  model.decode_head=saved_head;enable(False)
  try:
   after=fc.fingerprint(model);matched=before is not None and after==before
   restoration=dict(event='terminal_state',fingerprint=after,before_available=before is not None,exact_match=matched,counts=dict(counts),all_grad_none=all(p.grad is None for p in model.parameters()),primary_failure=primary is not None)
   emit(restoration)
   if primary is None:need(matched and restoration['all_grad_none'],'terminal full state/RNG/flags/grad')
  except BaseException:
   emit(dict(event='terminal_state_capture_failed',counts=dict(counts),traceback=traceback.format_exc()))
   if primary is None:raise
 result['after']=restoration['fingerprint'];return result
