"""Shared entry preconditions; no CLI/launch until full-group readiness is frozen."""
import datetime
def need(v,s):
    if not v:raise ValueError(s)
def validate(q,shared,order,reference_index,group,now,free_bytes):
    need(q['fold'] in ('C','D') and q['arm'] in ('R','S','K','T'),'matrix identity')
    need(shared['updates_each']==780 and shared['batch']==8 and shared['epochs']==20 and shared['trainable_parameters']==442976,'original FC780 contract')
    need(shared['optimizer']==dict(name='AdamW',lr=3e-5,betas=[.9,.999],eps=1e-8,weight_decay=.01,clip_max_norm=10.,groups=1,parameter_tensors=4,lr_schedule='constant'),'unchanged AdamW')
    need(q['lambda_band']==.00398726344172444 and q['lambda_NCP']==.09999999403953552,'fixed lambda')
    need(order['fold']==q['fold'] and len(order['canonical_case_ids'])==315 and len(order['steps'])==780,'fold/order identity')
    for f in ('C','D'):
        r=reference_index['folds'][f];need(r['formal_freeze_pass'] and len(r['cases'])==len(set(r['cases']))==315,'both-fold all315 reference freeze')
    need(set(reference_index['folds'][q['fold']]['cases'])==set(order['canonical_case_ids']),'full exact reference roster')
    need(group['GPU_reserved_seconds']>=21600 and group['user_GPU_reservation_confirmed'],'whole-group GPU reservation')
    need(group['total_remaining_seconds']<=72000 and now+group['total_remaining_seconds']<=datetime.datetime(2026,12,2,15,59,tzinfo=datetime.timezone.utc).timestamp(),'whole-group deadline')
    need(free_bytes>=group['required_group_free_bytes'],'whole-group storage')
    need(q['counts']==dict(full_forward=0,FC_forward=780,loss=780,backward=780,optimizer_step=780,autograd_grad=0 if q['arm']=='R' else 10,exposures=6240,dropped_positions=60),'exact per-arm counters')
