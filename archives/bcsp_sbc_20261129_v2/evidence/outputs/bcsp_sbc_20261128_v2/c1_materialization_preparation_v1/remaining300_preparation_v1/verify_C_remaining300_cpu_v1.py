"""Artificial CPU contracts: no extra FC call, joint gates, complete300 dispatch."""
from pathlib import Path
import ast,copy,hashlib,importlib.util,json,sys
from types import SimpleNamespace
import numpy as np
import torch
from torch import nn
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
OUT=HERE/'CPU_validation_v1'
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def rejected(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('invalid contract accepted')
def h(b):return hashlib.sha256(b).hexdigest()
def extract(path,name,env):
    n=next(n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.ClassDef) and n.name==name)
    exec(compile(ast.Module(body=[n],type_ignores=[]),str(path),'exec'),env);return env[name]
def main():
    OUT.mkdir(exist_ok=False);checks=[];torch.set_num_threads(2);torch.manual_seed(2026112807)
    def save(status):
        (OUT/'receipt_v1.json').write_text(json.dumps(dict(status=status,checks=checks,CUDA_initialized=torch.cuda.is_initialized(),
            real_model_forwards=0,real_checkpoints_loaded=0,real_training_updates=0),ensure_ascii=False,indent=2),encoding='utf-8')
    def check(name,fn):
        try:r=fn();checks.append(dict(check=name,status='PASS',details=r));save('RUNNING');print('PASS',name,flush=True)
        except Exception as exc:checks.append(dict(check=name,status='FAIL',error=repr(exc)));save('FAIL_STOP');raise
    entry=load('sbc300_cpu_entry',HERE/'sbc_C_remaining300_entry_v1.py')
    fc=load('sbc300_cpu_observer',HERE.parents[1]/'p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py')
    statpath=ROOT/'outputs/bcsp_sbc_20261128_v2/p0b_pilot15_preparation_v1/sbc_pilot_support_v1.py'
    assert h(statpath.read_bytes())=='ce0db7b1bc2e3d6b4a9b8b59c714523df39514f7b771f3eab6c8007caa90d13b'
    stats=load('sbc300_cpu_stats',statpath)
    types=('bilateral','frontoorbital','parietotemporal','random_1','random_2')
    ids=[f'cpu__{i:03d}__{t}' for i in range(63) for t in types]
    pilot=[];used=set()
    for t in types:
        chosen=[]
        for cid in ids:
            source=cid.split('__')[1]
            if cid.split('__')[2]==t and source not in used:
                used.add(source);chosen.append(cid)
                if len(chosen)==3:break
        pilot.extend(chosen)
    counts=dict(full_forward=300,native_FC_calls=300,cache_FC_replay=0,loss=0,backward=0,optimizer_step=0)
    gates=dict(active_rows_min=32,active_fraction_min=.1,distinct_parent_groups_min=16,TV_min=.1,
        joint_cases_min=252,sources_ge3_joint_min=50,joint_per_source_min=3,joint_per_type_min=45)
    q0=dict(fold='C',mother_seed=2026112101,head_seed=2026112402,refinement_seed=2026112807,checkpoint=dict(path='ARTIFICIAL',sha256='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022'),pilot=dict(case_ids=pilot),cases=[dict(case_id=cid) for cid in ids if cid not in set(pilot)],canonical_case_ids_315=ids,counts=counts,support_gate=gates)
    def schedule():
        entry.validate_schedule(q0)
        for key,val in [('fold','D'),('mother_seed',2026112102),('head_seed',1),('refinement_seed',1)]:
            bad=copy.deepcopy(q0);bad[key]=val;rejected(lambda:entry.validate_schedule(bad))
        bad=copy.deepcopy(q0);bad['cases'][0]['case_id']=pilot[0];rejected(lambda:entry.validate_schedule(bad))
        bad=copy.deepcopy(q0);bad['counts']['cache_FC_replay']=300;rejected(lambda:entry.validate_schedule(bad))
        bad=copy.deepcopy(q0);bad['cases'].reverse();rejected(lambda:entry.validate_schedule(bad))
        bad=copy.deepcopy(q0);bad['support_gate']['joint_cases_min']=251;rejected(lambda:entry.validate_schedule(bad))
    check('01_15_plus300_disjoint_order_budget_and_gate_lock',schedule)
    base_metric=dict(E=dict(n=1024,active_rows=1024,active_fraction=1.,distinct_parents=32,support_pass=True),
        J=dict(n=7168,active_rows=7168,active_fraction=1.,distinct_parents=224,support_pass=True),support_pass=True,TV=.375)
    records=[dict(case_id=cid,source_id='cpu:'+cid.split('__')[1],metrics=copy.deepcopy(base_metric)) for cid in ids]
    def gates_test():
        assert entry.joint_decision(records)['joint_cases']==315
        bad=copy.deepcopy(records)
        for r in bad[:64]:r['metrics']['TV']=None
        d=entry.joint_decision(bad);assert d['support_only_cases']==315 and d['joint_cases']==251 and d['status']=='FULL315_SUPPORT_OR_TV_STOP'
        bad=copy.deepcopy(records)
        for r in bad:
            if r['case_id'].split('__')[2]=='bilateral' and int(r['case_id'].split('__')[1])<19:r['metrics']['TV']=0.
        d=entry.joint_decision(bad);assert d['joint_cases']==296 and d['type_joint_counts']['bilateral']==44 and d['status'].endswith('STOP')
        bad=copy.deepcopy(records)
        for r in bad:
            if int(r['case_id'].split('__')[1])<14 and r['case_id'].split('__')[2] in types[:3]:r['metrics']['TV']=0.
        d=entry.joint_decision(bad);assert d['joint_cases']==273 and d['sources_joint_ge3']==49 and d['status'].endswith('STOP')
        rejected(lambda:entry.joint_decision(records[:-1]))
    check('02_joint_intersection_source_and_type_gates_not_two_separate80percent_gates',gates_test)
    def auth():
        q=dict(schema='bcsp-sbc-C1-remaining300-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False)
        a=dict(schema='bcsp-development-authorization-v1',request_sha256='a'*64,explicit_user_authorization=True,user_authorization_text='authorize '+'a'*64)
        rt=dict(schema='bcsp-development-runtime-v1',request_sha256='a'*64,authorization_sha256='b'*64)
        entry.authorize(q,'a'*64,a,'b'*64,rt)
        rejected(lambda:entry.authorize(q,'c'*64,a,'b'*64,rt))
    check('03_actual_hash_authorize_path',auth)
    def observer():
        modelpath=ROOT/'outputs/bcsp_publish_20261104_v2/models/AdaPoinTr.py'
        mlppath=ROOT/'outputs/cranial_bcsp_geov1_20261024/implementation_candidate_v4/overlay/models/Transformer_utils.py'
        assert h(modelpath.read_bytes())=='1f3eb07ad0c3e2f78756682dcb273d745939dc7efda5563c6528915d6d89a1d4'
        assert h(mlppath.read_bytes())=='cd562e02755ffd46382cc539cdb361225b844b12e89df9d98741d37238a6bf5f'
        env=dict(torch=torch,nn=nn);extract(mlppath,'Mlp',env);FC=extract(modelpath,'SimpleRebuildFCLayer',env)
        class Prefix(nn.Module):
            def forward(self,x):return x[:,:256,:1].expand(-1,-1,384),x[:,:256],0,None
        class Native(nn.Module):
            def __init__(self):
                super().__init__();self.decoder_type='fc';self.num_query=256;self.factor=32
                self.base_model=Prefix();self.reduce_map=nn.Linear(384,384);self.decode_head=FC(768,32)
            def forward(self,x):
                f,q,_,_=self.base_model(x);f=self.reduce_map(f)
                return q,(self.decode_head(f)+q.unsqueeze(-2)).reshape(1,8192,3)
        model=Native().eval()
        for p in model.parameters():p.requires_grad_(False)
        x=torch.randn(1,8192,3);prov=dict(case_id='CPU',source_id='CPU',partial_sha256=fc.digest(x[0]),donor_sha256='0'*64,source_sha256='1'*64,center=[0,0,0],scale=1.)
        hits=[];hook=model.decode_head.register_forward_hook(lambda *args:hits.append(1))
        try:
            a=fc.capture_native(model,x,prov,verify_replay=False);assert len(hits)==1
            hits.clear();b=fc.capture_native(model,x,prov,verify_replay=True);assert len(hits)==2
            for k in ('H','Q','P0','parent_id'):assert torch.equal(a[k],b[k])
            rejected(lambda:fc.capture_native(model,x,prov,verify_replay=0))
        finally:hook.remove()
        return dict(actual_frozen_FC_class_on_artificial_prefix=True,false_branch_FC_calls=1,true_branch_FC_calls=2,cache_arrays_identical=True)
    check('04_actual_FC_observer_no_extra_replay_and_identical_cache',observer)
    def full_fixture():
        work=OUT/'artificial_run_fixture';work.mkdir();out=work/'output';out.mkdir()
        x=np.zeros((8192,3),dtype=np.float32);lab=np.array([0]*1024+[1]*7168,dtype=np.uint8)
        point=work/'point.npz';label=work/'label.npz';np.savez(point,partial=x,implant=x);np.savez(label,labels_G=lab)
        def bind(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=h(p.read_bytes()))
        fingerprint=dict(state={'p':'fixture'},buffers={},modes={'':False},requires_grad={'p':False},rng='0'*64)
        oldrecords=[r for r in records if r['case_id'] in set(pilot)]
        oldrecords=sorted(oldrecords,key=lambda r:pilot.index(r['case_id']))
        oldcache=work/'pilot_cache.fixture';oldcache.write_bytes(b'artificial frozen cache')
        for r in oldrecords:r['cache_sha256']=h(oldcache.read_bytes())
        pc=dict(status='PILOT_SUPPORT_PASS',request_sha256='a'*64,counts=dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0),
            cases=oldrecords,state_before=fingerprint,state_after=fingerprint)
        completion=work/'pilot_completion.json';completion.write_text(json.dumps(pc),encoding='utf-8')
        q=copy.deepcopy(q0);q['pilot'].update(completion=bind(completion),request_sha256='a'*64,caches=[dict(bind(oldcache),case_id=cid) for cid in pilot])
        for row in q['cases']:
            row.update(source_id='cpu:'+row['case_id'].split('__')[1],point=bind(point),labels=bind(label),target_sha256=h(x.tobytes()),
                labels_array_sha256=h(lab.tobytes()),partial_sha256=h(x.tobytes()),center=[0,0,0],scale=1.)
        fold=work/'fold.json';fold.write_text(json.dumps({'folds':{'C':{'train_case_ids':ids,'train_sources':['cpu:'+f'{i:03d}' for i in range(63)],'dev_case_ids':['SEALED'],'dev_sources':['SEALED_SOURCE']}}}),encoding='utf-8')
        q['mother_full_state_map_sha256']=h(json.dumps(fingerprint['state'],sort_keys=True,separators=(',',':')).encode())
        q.update(parent=dict(fold=bind(fold),identity={},implementation=dict(oasg_entry=dict(sha256='0'*64))),identity={},
            bindings={k:dict(path=k) for k in ('native','constructor','capture','stats')},checkpoint=dict(path='ARTIFICIAL',sha256='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022'),resources=dict(torch_peak_bytes=1024))
        class Model(nn.Module):
            def __init__(self):super().__init__();self.p=nn.Parameter(torch.ones(1))
            def to(self,*a,**k):return self
        hits=[];seeds=[]
        def build(*args):seeds.append(args[-2:]);return Model(),None
        def capture(model,x,prov,*,verify_replay):
            assert verify_replay is False;hits.append(prov['case_id'])
            return dict(H=torch.zeros(1,256,384),Q=torch.zeros(1,256,3),P0=torch.zeros(1,8192,3),parent_id=torch.arange(256).repeat_interleave(32),
                trace=['coarse','reduce_map','FC_input','FC_output'],hashes={})
        modules=dict(native=SimpleNamespace(prepare_models=lambda q,s:(torch,np,SimpleNamespace(),None)),
            constructor=SimpleNamespace(build_model=build),
            capture=SimpleNamespace(check_fc=lambda m:None,fingerprint=lambda m:fingerprint,capture_native=capture),
            stats=SimpleNamespace(nearest=lambda t,p,g:(torch.full((8192,),2.),torch.arange(8192)),summarize=stats.summarize))
        originals=(entry.load,torch.load,torch.Tensor.cuda,torch.cuda.max_memory_allocated,entry.sys.addaudithook)
        samples=[];events=[]
        try:
            entry.load=lambda n,p:modules[str(p)];torch.load=lambda *a,**k:dict(base_model={'p':torch.ones(1)},scq_prime_run_identity=dict(variant='A',fold='C',seed=2026112101),epoch=99,updates=3900);entry.sys.addaudithook=lambda *a:None
            torch.Tensor.cuda=lambda self,*a,**k:self;torch.cuda.max_memory_allocated=lambda *a:128
            support=SimpleNamespace(exact=lambda r:Path(r['path']))
            r=entry.run(q,support,out,events.append,samples.append)
            assert r['status']=='FULL315_JOINT_SUPPORT_PASS' and r['counts']==counts and r['total_with_pilot']['cache_FC_replay']==15
            assert seeds==[(2026112101,2026112402)]
            assert hits==[r['case_id'] for r in q['cases']] and not set(hits)&set(pilot)
            assert len(list(out.glob('*.npz')))==300 and len(r['cases_full315'])==315
            assert len(samples)==600 and set(samples)=={128} and r['torch_peak_allocated_bytes']==128
            assert len(events)==600 and r['decision']['joint_cases']==315
        finally:entry.load,torch.load,torch.Tensor.cuda,torch.cuda.max_memory_allocated,entry.sys.addaudithook=originals
        assert not torch.cuda.is_initialized()
        return dict(artificial_dispatches=300,reused15_not_dispatched=True,extra_FC_replays=0,peak_records=600)
    check('05_complete300_fixture_reuse15_budget_joint_merge_and_numeric_peak_logging',full_fixture)
    def static():
        tree=ast.parse((HERE/'sbc_C_remaining300_entry_v1.py').read_bytes())
        assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('backward','step') for n in ast.walk(tree))
        old=HERE.parent/'constructor_cpu_regression_v1/CPU_receipt_v1.json'
        prior=json.loads(old.read_bytes());assert len(prior['checks'])==7 and all(x['status']=='PASS' for x in prior['checks'])
        assert not torch.cuda.is_initialized()
    check('06_no_training_calls_and_prior_real_seed_path_evidence_retained',static)
    save('REMAINING300_ARTIFICIAL_CPU_CONTRACT_PASS_NOT_CUDA_OR_SCIENTIFIC_PASS')
    print('REMAINING300_CPU_PASS',len(checks))
if __name__=='__main__':main()
