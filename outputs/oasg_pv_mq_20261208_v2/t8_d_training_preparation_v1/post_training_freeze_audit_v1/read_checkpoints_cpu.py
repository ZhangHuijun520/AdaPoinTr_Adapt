import torch,hashlib as h,json,os
root='/home/jovyan/pv_mq_'
m=root+'m8_d_way2lg_v1/'
t=root+'t8_d_way2lg_v1/'
def load(p): return torch.load(p,map_location='cpu',weights_only=True)
def sha(b): return h.sha256(b).hexdigest()
def ledger(d):
 return {k:dict(shape=list(v.shape),dtype=str(v.dtype),bytes=v.numel()*v.element_size(),sha256=sha(v.detach().contiguous().numpy().tobytes())) for k,v in d.items()}
def digest(d): return sha(b''.join(json.dumps([k,v['dtype'],v['shape'],v['sha256']]).encode() for k,v in d.items()))
a,b,f=load(m+'initial_state.pth'),load(t+'initial_state.pth'),load(t+'ckpt-last.pth')
assert a['run_identity']==dict(variant='M8',fold='D',seed=2026120801)
assert b['run_identity']==dict(variant='T8',fold='D',seed=2026120801)
x,y,z=map(lambda v:ledger(v['base_model']),(a,b,f))
p=[f'base_model.encoder.blocks.blocks.{i}.attn.mixer.' for i in range(6)]+[f'base_model.decoder.blocks.{i}.{kind}.' for i in range(8) for kind in ('self_ssm','cond_ssm')]
cx={k:v for k,v in x.items() if not k.startswith(tuple(p))}
cy={k:v for k,v in y.items() if not k.startswith(tuple(p))}
assert cx==cy
for s in p:
 assert {k[len(s):] for k in y if k.startswith(s)}=={'qkv.weight','qkv.bias','output.weight','output.bias'}
 assert any(k.startswith(s) for k in x)
assert f['scq_prime_run_identity']==b['run_identity'] and f['epoch']==99 and f['updates']==3900 and x.keys()!=y.keys() and y.keys()==z.keys()
print(json.dumps(dict(m8_initial=digest(x),t8_initial=digest(y),t8_final=digest(z),common_keys=len(cx),replacement_count=len(p),common_ledger=sha(json.dumps(cx,sort_keys=True,separators=(',',':')).encode()),m8_keys=len(x),t8_keys=len(y),epoch=f['epoch'],updates=f['updates'],optimizer_states=len(f['optimizer']['state']),bn={k:int(f['base_model'][k]) for k in z if k.endswith('num_batches_tracked')},rng=list(f['pv_mq_rng']))))
