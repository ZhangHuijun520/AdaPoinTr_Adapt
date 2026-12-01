"""Fixed FC-only D1 training loop; caller must separately authorize an exact arm request."""
import math,time,traceback
MONITOR_STEPS={1,39,195,390,780}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def norm(torch,gs):return math.sqrt(sum(float(g.detach().double().square().sum()) for g in gs))
def validate_order(order):
 ids=order['canonical_case_ids'];need(len(ids)==len(set(ids))==315,'315 canonical training IDs')
 need(len(order['permutations_20x315'])==20 and len(order['steps'])==780 and len(order['drops'])==20,'20x39 full order')
 for epoch,perm in enumerate(order['permutations_20x315']):
  need(sorted(perm)==list(range(315)),'epoch permutation')
  for b in range(39):
   row=order['steps'][epoch*39+b];ix=perm[b*8:(b+1)*8]
   need(row==dict(step=epoch*39+b+1,epoch=epoch,batch_index=b,indices=ix,case_ids=[ids[i] for i in ix]),'complete batch order content')
  need(order['drops'][epoch]==dict(epoch=epoch,indices=perm[312:],case_ids=[ids[i] for i in perm[312:]]),'tail3 identity')
 need(order['exposures']==6240 and order['drops_count']==60,'exact exposure/drop ledger')
def run(torch,model,fc,loss,bridge,Adapter,arm,order,initial,lambdas,ops,emit,sample,save_initial,save_final):
 need(arm in ('R','S','K','T'),'fixed arm');validate_order(order);fc.check_fc(model)
 before=fc.fingerprint(model);need(before==initial['model_fingerprint_before_FC_unfreeze'],'exact shared donor/RNG before FC unfreeze')
 need(initial['starting_RNG_sha256']==before['rng'],'shared starting RNG')
 coefficient=0. if arm=='R' else 1.
 need(lambdas==dict(lambda_band=.00398726344172444,lambda_NCP=.09999999403953552),'frozen common coefficients')
 counts=dict(full_forward=0,FC_forward=0,loss=0,backward=0,optimizer_step=0,autograd_grad=0,exposures=0,dropped_positions=0)
 phase='initialization';adapter=None;hooks=[]
 def counted(kind,limit):
  need(counts[kind]<limit,kind+' budget');counts[kind]+=1;emit(dict(event='call',phase=phase,kind=kind,counts=dict(counts)))
 try:
  adapter=Adapter(model,fc);need(not adapter.optimizer.state,'fresh empty AdamW state')
  need(adapter.initial['rng']==before['rng'],'optimizer initialization RNG unchanged')
  emit(dict(event='initial_state',arm=arm,before=before,after_FC_unfreeze=adapter.initial,coefficient=coefficient,optimizer_defaults={k:adapter.optimizer.param_groups[0][k] for k in ('lr','betas','eps','weight_decay')}))
  save_initial(model,adapter.optimizer,before)
  def optimizer_post(*unused):counted('optimizer_step',780)
  hooks.append(adapter.optimizer.register_step_post_hook(optimizer_post))
  for row in order['steps']:
   phase='step_'+str(row['step']);sample();b=ops.batch(row['case_ids']);records={};started=time.perf_counter()
   counted('FC_forward',780)
   def objective(pred):
    counted('loss',780)
    loss.bind_batch(b,row['case_ids'])
    regions=None if arm=='R' else loss.bind_regions(b['G'],b['labels'],row['case_ids'],b['region_records'])
    terms=loss.objective(bridge,b['Q'],pred,b['G'],arm,coefficient,b.get('scale'),regions)
    records.update(lambda_band=0. if arm in ('R','K') else .00398726344172444,lambda_NCP=0. if arm in ('R','S') else .09999999403953552,
      band_value=None if terms.get('band_value') is None else float(terms['band_value'].detach()),keep_value=None if terms.get('keep') is None else float(terms['keep'].detach()),
      keep_support=None if terms.get('keep_info') is None else terms['keep_info']['support'],native_reference_provenance=None if arm in ('R','S') else b['native_reference'].provenance)
    records.update(L0=float(terms['L0'].detach()),coarse_cd=float(terms['coarse_cd'].detach()),dense_cd=float(terms['dense_cd'].detach()),
      auxiliary=None if terms['auxiliary'] is None else float(terms['auxiliary'].detach()),coefficient=coefficient,total_loss=float(terms['loss'].detach()))
    if arm!='R' and row['step'] in MONITOR_STEPS:
     params=tuple(p for p in model.parameters() if p.requires_grad)
     counted('autograd_grad',10);g0=torch.autograd.grad(terms['L0'],params,retain_graph=True,allow_unused=True)
     counted('autograd_grad',10);ga=torch.autograd.grad(terms['auxiliary'],params,retain_graph=True,allow_unused=True)
     need(all(g is not None and bool(torch.isfinite(g).all()) for g in (*g0,*ga)),'finite monitoring gradients')
     n0,na=norm(torch,g0),norm(torch,ga);records['diagnostic']=dict(L0_FC_norm=n0,auxiliary_FC_norm=na,weighted_FC_ratio=None if n0<=1e-12 else coefficient*na/n0)
     del g0,ga
    terms['loss'].register_hook(lambda g:(counted('backward',780),None)[1])
    return terms
   result=adapter.step(b['H'],b['Q'],objective);counts['exposures']+=8
   params=[p for p in model.parameters() if p.requires_grad];post=norm(torch,[p.grad for p in params]);need(post<=10.+1e-5,'post-clip bound')
   need(adapter.steps==row['step']==counts['optimizer_step']==counts['backward'],'completed update identity')
   records.update(result);records.update(step=row['step'],epoch=row['epoch'],batch_index=row['batch_index'],case_ids=row['case_ids'],
      lr=adapter.optimizer.param_groups[0]['lr'],FC_gradient_norm_after_clip=post,seconds=time.perf_counter()-started,counts=dict(counts))
   emit(dict(event='step_complete',arm=arm,record=records));del b
   if row['batch_index']==38:
    counts['dropped_positions']+=3;emit(dict(event='epoch_complete',arm=arm,epoch=row['epoch'],drops=order['drops'][row['epoch']],counts=dict(counts)))
  phase='final_freeze';adapter.validate();after=fc.fingerprint(model)
  changed={n:after['state'][n]!=before['state'][n] for n in fc.FC_SHAPES};need(any(changed.values()),'effective nonzero FC update')
  need(counts==dict(full_forward=0,FC_forward=780,loss=780,backward=780,optimizer_step=780,autograd_grad=0 if arm=='R' else 10,exposures=6240,dropped_positions=60),'complete exact training counts')
  checkpoint=save_final(model,adapter.optimizer,counts,after)
  emit(dict(event='training_complete',counts=dict(counts),FC_changed=changed,after=after,checkpoint=checkpoint))
  return dict(status='FC780_TRAINING_COMPLETE_AWAITING_FORMAL_FREEZE_AUDIT',arm=arm,counts=counts,before=before,after=after,FC_changed=changed,checkpoint=checkpoint,development_run=False)
 except BaseException:
  emit(dict(event='training_failure',phase=phase,counts=dict(counts),completed_optimizer_steps=0 if adapter is None else adapter.steps,traceback=traceback.format_exc()))
  try:emit(dict(event='failure_state',fingerprint=fc.fingerprint(model),counts=dict(counts),note='Partial trained FC retained in process; no rollback, retry or resume.'))
  except BaseException:emit(dict(event='failure_state_unavailable',traceback=traceback.format_exc(),counts=dict(counts)))
  raise
 finally:
  for h in hooks:h.remove()
