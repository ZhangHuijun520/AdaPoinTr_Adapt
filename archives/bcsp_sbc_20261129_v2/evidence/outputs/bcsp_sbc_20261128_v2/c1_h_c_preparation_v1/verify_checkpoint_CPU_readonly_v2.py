"""Server CPU-only checkpoint inspection; no model construction, forward or update."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib,re
HERE=Path(__file__).resolve().parent;OUT=HERE/'post_training_freeze_audit_v1'
def main():
 q=json.loads((HERE/'SBC_H_C_FC780_execution_request_vtsubp_v1.json').read_bytes());snapshot=json.loads((OUT/'snapshot_before.json').read_bytes());files={r['path']:r for r in snapshot['files']}
 code='''import os,socket,sys,json,hashlib,pickle
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
os.environ['CUDA_VISIBLE_DEVICES']='-1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=Path(REQUEST);assert sha(p)==REQSHA;q=json.loads(p.read_bytes());root=Path(q['output'])
def exact(name,h):
 p=root/name;assert not any(x.is_symlink() for x in (p,*p.parents)) and sha(p)==h
 return p
cp=exact('completion.json',COMP);ip=exact('initial-FC-state.pth',INIT);fp=exact('ckpt-last.pth',FINAL)
c=json.loads(cp.read_bytes());sys.path.insert(0,q['parent']['site_packages'])
import torch,numpy as np
torch.set_num_threads(2);assert not torch.cuda.is_initialized()
i=torch.load(ip,map_location='cpu',weights_only=True);f=torch.load(fp,map_location='cpu',weights_only=True)
assert f['fold']=='C'
assert f['step']==780 and f['epoch']==19 and f['arm']=='H' and f['request_sha256']==REQSHA and f['counts']==c['counts']
def th(t):return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()
actual={n:th(t) for n,t in f['base_model'].items()};assert actual==c['after']['state'] and f['fingerprint']==c['after']
fc={n:th(t) for n,t in i['FC'].items()};assert len(fc)==4 and sum(t.numel() for t in i['FC'].values())==442976
assert all(v==c['before']['state'][n] for n,v in fc.items()) and i['fingerprint']==c['before']
assert all(actual[n]==v for n,v in c['before']['state'].items() if n not in fc)
changed={n:actual[n]!=v for n,v in fc.items()};assert changed==c['FC_changed'] and any(changed.values())
assert i['optimizer']['state']=={} and i['optimizer']['param_groups']==f['optimizer']['param_groups']
groups=f['optimizer']['param_groups'];assert len(groups)==1;g=groups[0]
assert (g['lr'],g['betas'],g['eps'],g['weight_decay'])==(3e-5,(.9,.999),1e-8,.01)
assert len(g['params'])==len(f['optimizer']['state'])==4
steps=[]
for ident,t in zip(g['params'],i['FC'].values()):
 s=f['optimizer']['state'][ident];steps.append(float(s['step']))
 assert steps[-1]==780 and s['exp_avg'].shape==s['exp_avg_sq'].shape==t.shape
 assert bool(torch.isfinite(s['exp_avg']).all()) and bool(torch.isfinite(s['exp_avg_sq']).all()) and bool((s['exp_avg_sq']>=0).all())
n=i['numpy_RNG'];rng=[i['python_RNG'],(n['algorithm'],np.array(n['keys'],dtype=np.uint32),n['position'],n['has_gauss'],n['cached_gaussian']),i['torch_CPU_RNG'].numpy()]
rng.extend(t.numpy() for t in i['torch_CUDA_RNG']);rh=hashlib.sha256(pickle.dumps(rng,protocol=4)).hexdigest();assert rh==c['before']['rng']
assert i['request_sha256']==REQSHA and i['mother']==q['checkpoint'] and not torch.cuda.is_initialized()
assert sha(fp)==FINAL and sha(ip)==INIT
print(json.dumps(dict(status='CPU_CHECKPOINT_TENSORS_OPTIMIZER_AND_INITIAL_RNG_PASS',checkpoint_sha256=FINAL,initial_sha256=INIT,
 state_map_sha256=hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(',',':')).encode()).hexdigest(),state_tensors=len(actual),FC_changed=changed,
 initial_FC_hashes=fc,optimizer_steps=steps,initial_rng_sha256=rh,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
'''
 for k,v in dict(REQUEST=repr(q['control_paths'][0]),REQSHA=repr('8a8006c1ebf34d281e8cb58e44601278df2b3d75c733147f2c7b64849367ce55'),COMP=repr(files['completion.json']['sha256']),INIT=repr(files['initial-FC-state.pth']['sha256']),FINAL=repr(files['ckpt-last.pth']['sha256'])).items():code=re.sub(r'\b'+k+r'\b',lambda _:v,code)
 compile(code,'<R-D-checkpoint-CPU-only>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd=q['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"'
 assert len(cmd.encode())<=2048,len(cmd.encode())
 (OUT/'CPU_checkpoint_probe_v1.py').write_text(code,encoding='utf-8')
 p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
 if p.returncode:
  with (OUT/'CPU_checkpoint_probe_failure_v1.json').open('x',encoding='utf-8') as f:json.dump(dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace')[-2500:],stderr=p.stderr.decode('utf-8','replace')[-2500:]),f,indent=2)
  raise RuntimeError('CPU checkpoint inspection failed; no model retry')
 result=json.loads(p.stdout)
 with (OUT/'CPU_checkpoint_inspection_v1.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
 print(json.dumps(dict(status=result['status'],checkpoint_sha256=result['checkpoint_sha256'],optimizer_steps=result['optimizer_steps'],CUDA_initialized=result['CUDA_initialized'])))
if __name__=='__main__':main()
