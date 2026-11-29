"""CPU artificial complete scheduler + actual native FC/loss isolation. No CUDA."""
import ast,copy,hashlib,importlib.util,json,os,sys,time,traceback
from pathlib import Path
import numpy as np
import torch
from torch import nn
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def rejected(f):
    try:f()
    except (ValueError,AssertionError):return
    raise AssertionError('invalid input accepted')
def main():
    out=HERE/'CPU_validation_v3';out.mkdir();started=time.perf_counter();checks=[];receipt=dict(status='RUNNING',checks=checks,CUDA_operations=0,real_case_forwards=0,checkpoint_loads=0,optimizer_steps=0)
    def save():
        receipt['seconds']=time.perf_counter()-started;(out/'receipt_v1.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    def check(name,f):
        try:r=f();checks.append(dict(name=name,status='PASS',details=r));print('PASS',name,flush=True);save()
        except Exception:
            checks.append(dict(name=name,status='FAIL',traceback=traceback.format_exc()));receipt['status']='FAILED_STOP_NO_RETRY';save();raise
    torch.set_num_threads(2);assert os.environ.get('CUDA_VISIBLE_DEVICES')=='-1' and not torch.cuda.is_initialized()
    old=load('sbc_p1_cpu_helpers',HERE.parent/'p1_isolated_cpu_v1/verify_sbc_cpu_v4.py')
    fc=load('sbc_p1_cpu_fc',HERE.parent/'p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py')
    loss=load('sbc_p1_cpu_loss',HERE.parent/'p1_isolated_cpu_v1/bcsp_sbc_loss_v1.py');core=load('sbc_p1_cpu_core',HERE/'sbc_p1_core_v1.py');entry=load('sbc_p1_cpu_entry',HERE/'sbc_p1_entry_v1.py')
    lock=json.loads((HERE/'P1_fixed40_batches_v1.json').read_bytes());ledger=json.loads((HERE/'P1_remaining_call_ledger_v1.json').read_bytes())
    def source_checks():
        for path,expected in old.SOURCES.values():assert hashlib.sha256(path.read_bytes()).hexdigest()==expected
        for p in (HERE/'sbc_p1_core_v1.py',HERE/'sbc_p1_entry_v1.py'):
            compile(p.read_bytes(),str(p),'exec');tree=ast.parse(p.read_bytes())
            assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('step','Adam','AdamW','SGD') for n in ast.walk(tree))
        return 'frozen FC/MLP/Chamfer/config exact; new entry/core compile; no optimizer calls'
    check('01_source_identity_and_no_optimizer',source_checks)
    env=dict(torch=torch,nn=nn);env['Mlp']=old.extract_class(old.SOURCES['mlp'][0],'Mlp',env)
    FC=old.extract_class(old.SOURCES['model'][0],'SimpleRebuildFCLayer',env)
    class Model(nn.Module):
        def __init__(self):
            super().__init__();self.decode_head=FC(768,step=32);self.register_buffer('frozen_test_buffer',torch.tensor([3.]));self.prefix=nn.Linear(2,2);self.decoder_type='fc';self.num_query=256;self.factor=32
    torch.manual_seed(123);model=Model().eval()
    for p in model.parameters():p.requires_grad_(False)
    donor=copy.deepcopy(model.state_dict())
    def schedule():
        q=dict(parent=dict(environment=dict(CUDA_VISIBLE_DEVICES='GPU-TEST')),identity=dict(gpu_uuid='GPU-TEST'),counts=core.LIMITS,model_seed=2026112102,head_seed=2026112402,training_authorized=False,lambda_values=dict(lambda_H=None,lambda_band=None),resources=dict(wall_seconds=1800,torch_peak_bytes=20*1024**3))
        entry.validate(q,lock,ledger);bad=copy.deepcopy(q);bad['counts']['autograd_grad']=20;rejected(lambda:entry.validate(bad,lock,ledger))
        bad=copy.deepcopy(q);bad['model_seed']=2026112701;rejected(lambda:entry.validate(bad,lock,ledger))
        bad=copy.deepcopy(q);bad['parent']['environment']['CUDA_VISIBLE_DEVICES']='GPU-OLD';rejected(lambda:entry.validate(bad,lock,ledger))
        return 'real 40-case order, B8, donor seeds; wrong budget/seed/stale GPU selector rejected'
    check('02_actual_ledger_and_constructor_seed_contract',schedule)
    def auth():
        q=dict(schema='bcsp-sbc-p1-cuda-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False)
        h='a'*64;a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=h);r=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256='b'*64)
        entry.authorize(q,h,a,'b'*64,r);bad=dict(a,request_sha256='c'*64);rejected(lambda:entry.authorize(q,h,bad,'b'*64,r))
        p=out/'identity_fixture.json';p.write_text('{}');rejected(lambda:entry.control(p,'0'*64))
        return 'real authorize path; foreign hash and bad control digest rejected'
    check('03_real_authorize_and_file_hash',auth)
    ch=old.load('sbc_p1_actual_chamfer',old.SOURCES['chamfer'][0]);original=old.original_loss(ch);bridge=loss.FrozenChamferBridge(ch)
    def numeric():
        q=torch.randn(2,7,3);g=torch.randn(2,11,3);p=torch.randn(2,11,3,requires_grad=True)
        v,c,d,dist=bridge.l0(q,p,g);a,b=original.get_loss((q,q[:,:0],p[:,:0],p),g,0);ref=a+b
        torch.testing.assert_close(v,ref,rtol=0,atol=0)
        x=torch.autograd.grad(v,p,retain_graph=True)[0];y=torch.autograd.grad(ref,p)[0];torch.testing.assert_close(x,y,rtol=0,atol=0)
        assert not c.requires_grad and float(c)>0
        return dict(loss_abs=float((v-ref).abs()),gradient_max_abs=float((x-y).abs().max()),coarse_constant=float(c))
    check('04_actual_unmodified_get_loss_numeric_and_gradient',numeric)
    def band():
        x=torch.tensor([.5,1.,1.4,2.,2.6,3.,4.],dtype=torch.float64,requires_grad=True);v=loss.band_phi(x);grad=torch.autograd.grad(v.sum(),x)[0]
        u=((x.detach().numpy()-1)/2).clip(0,1);expected=3*u*u-2*u*u*u
        assert np.max(np.abs(v.detach().numpy()-expected))<=1e-10
        eps=1e-5;fd=(loss.band_phi(x.detach()+eps)-loss.band_phi(x.detach()-eps))/(2*eps)
        assert float((grad-fd).abs().max())<=1e-5
        z=torch.tensor([0.,2.,2.],requires_grad=True);ix=torch.argsort(z.detach(),descending=True,stable=True);assert ix.tolist()==[1,2,0]
        return 'FP64 formula1e-10, finite difference1e-5; stable row tie and saturated band gradients'
    check('05_band_formula_finite_difference_and_ties',band)
    allids=set(sum(lock['batches'],[]))|set(sum(lock['B8_replay_batches'],[]));cache={}
    for i,cid in enumerate(sorted(allids)):
        h=torch.randn(1,256,384)*.01;q=torch.randn(1,256,3)*.01
        with torch.no_grad():p=fc.replay_fc(model,h,q)
        g=(p[0]+torch.tensor([.02,0.,0.])).contiguous();lab=torch.arange(8192).remainder(2).to(torch.uint8)
        cache[cid]=dict(H=h,Q=q,P0=p,G=g,labels=lab)
    class Bridge:
        # Artificial diagonal support distance deliberately avoids a 8192^2 CPU matrix.
        def l0(self,q,p,g):
            d=(p-g).square().sum(-1).sqrt();coarse=p.new_tensor(.01);dense=d.mean();return coarse+dense,coarse,dense,d
    class Ops:
        clock=0.
        def batch(self,ids):
            r={k:torch.cat([cache[c][k] for c in ids]) if k in ('H','Q','P0') else torch.stack([cache[c][k] for c in ids]) for k in ('H','Q','P0','G','labels')}
            r['scale']=torch.full((len(ids),),100.);r['region_records']=[dict(case_id=c,target_sha256=loss.tensor_sha(cache[c]['G']),labels_sha256=loss.tensor_sha(cache[c]['labels'])) for c in ids];return r
        def synchronize(self):pass
        def time(self):self.clock+=1.;return self.clock
        def reset_peak(self):pass
        def peak(self):return 1000000
        def free_bytes(self):return 2*1024**3
        def coarse_geometry(self,*a):raise AssertionError('unexpected synthetic Q drift')
    events=[];actual={'native':0,'fc':0,'autograd':0,'backward':0}
    hook=model.decode_head.register_forward_hook(lambda *a:actual.__setitem__('fc',actual['fc']+1))
    ag=torch.autograd.grad;back=torch.Tensor.backward
    def counted_grad(*a,**kw):actual['autograd']+=1;return ag(*a,**kw)
    def counted_backward(self,*a,**kw):actual['backward']+=1;return back(self,*a,**kw)
    def capture(m,cid):
        actual['native']+=1;c=cache[cid]
        with torch.no_grad():p=fc.replay_fc(m,c['H'],c['Q'])
        return dict(H=c['H'],Q=c['Q'],P0=p)
    def complete_graph():
        torch.autograd.grad=counted_grad;torch.Tensor.backward=counted_backward
        try:r=core.run(torch,np,model,donor,fc,loss,Bridge(),lock['batches'],ledger,lambda c:cache[c],capture,lambda q,p,g:Bridge().l0(q,p,g)[0],Ops(),events.append,lambda:None)
        finally:torch.autograd.grad=ag;torch.Tensor.backward=back;hook.remove()
        assert r['counts']==core.LIMITS and actual==dict(native=20,fc=55,autograd=23,backward=28)
        assert all(r['before'][k]==r['after'][k] for k in r['before'])
        assert len(r['calibration'])==5 and len(r['numeric'])==3
        (out/'artificial_scheduler_result_v1.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
        return dict(actual_calls=actual,whole_eval=True,state_RNG_flags_restored=True,artificial_only=True)
    check('06_full_counted_graph_actual_FC_autograd_and_backward',complete_graph)
    def negatives():
        b=core.Budget(lambda r:None);b.counts['optimizer_step']=0;rejected(lambda:b.tick('optimizer_step'))
        rows=json.loads((out/'artificial_scheduler_result_v1.json').read_bytes())['calibration'];bad=copy.deepcopy(rows);bad[0]['grad_L0_FC']=0;rejected(lambda:loss.freeze_lambdas(bad))
        bad=copy.deepcopy(rows)
        for row in bad:row['S']['grad_FC']=0
        rejected(lambda:loss.freeze_lambdas(bad));rejected(lambda:core.describe(torch,[torch.tensor(float('nan'))]*5,list(fc.FC_SHAPES)))
        return 'optimizer/budget, degenerate denominator, ineffective arm, NaN gradient stop'
    check('07_fail_stop_boundaries',negatives)
    assert not torch.cuda.is_initialized();receipt['status']='ARTIFICIAL_CPU_CONTRACT_PASS_NOT_CUDA_OR_SCIENCE_PASS';receipt['source_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (HERE/'sbc_p1_core_v1.py',HERE/'sbc_p1_entry_v1.py',Path(__file__))};save()
if __name__=='__main__':main()
