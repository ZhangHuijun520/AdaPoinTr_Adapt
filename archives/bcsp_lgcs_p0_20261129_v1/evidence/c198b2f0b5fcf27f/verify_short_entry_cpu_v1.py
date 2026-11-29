"""Synthetic short-entry contracts, authorization and actual main lifecycle; no CUDA."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np

HERE=Path(__file__).resolve().parent; BASE=HERE.parent
sys.path.insert(0,str(BASE/'implementation_v1'))
from lgcs_d_replay_v1 import surface,sample
import lgcs_reference_v1 as reference
import lgcs_point_kernels_v1 as kernels

def load(name,p):
    s=importlib.util.spec_from_file_location(name,p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

entry=load('synthetic_lgcs_entry',HERE/'lgcs_pilot2_entry_v1.py')
launcher=load('synthetic_lgcs_launcher',HERE/'lgcs_pilot2_launcher_v1.py')

def main(out):
    out=Path(out); out.mkdir(exist_ok=False); checks=[]
    def check(name,fn): fn(); checks.append(dict(name=name,status='PASS'))
    def rejects(fn):
        try: fn()
        except (ValueError,RuntimeError,FileExistsError): return
        raise AssertionError('expected rejection')
    h='a'*64; ah='b'*64
    q=dict(schema=entry.SCHEMA,status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,counts=entry.COUNTS.copy(),cases=[dict(case_id=x) for x in entry.IDS],mother_seed=2026112102,fold='D',head_seed=2026112402)
    auth=dict(schema='lgcs-p0-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text='synthetic '+h)
    runtime=dict(schema='lgcs-p0-runtime-v1',request_sha256=h,authorization_sha256=ah)
    def authorization():
        entry.authorize(q,h,auth,ah,runtime)
        rejects(lambda:entry.authorize(q,'c'*64,auth,ah,runtime))
        rejects(lambda:entry.authorize(dict(q,cases=q['cases'][::-1]),h,auth,ah,runtime))
        rejects(lambda:entry.authorize(dict(q,counts=dict(entry.COUNTS,complete_forward=7)),h,auth,ah,runtime))
        rejects(lambda:entry.authorize(q,h,dict(auth,explicit_user_authorization=False),ah,runtime))
    check('exact_hash_authorization_and_immutable_scope',authorization)
    def budget():
        journal=[]; b=entry.ForwardBudget(journal.append)
        rejects(lambda:b.claim(entry.IDS[1],'baseline'))
        for cid,mode in b.expected: b.claim(cid,mode); b.done()
        rejects(lambda:b.claim(entry.IDS[0],'baseline'))
        assert b.started==b.completed==6 and len(journal)==6
    check('six_ordered_forward_ceiling',budget)
    with tempfile.TemporaryDirectory(dir=out,prefix='synthetic_') as tmp:
        t=Path(tmp).resolve(); output=t/'out'; output.mkdir()
        pq=dict(cases=[dict(point=dict(path=str(t/'X.npz')),D=dict(path=str(t/'D.nrrd')),G_reference=dict(path=str(t/'G.nrrd')))],checkpoint=dict(path=str(t/'weight.pth')))
        phase=['native']; guard=entry.phase_guard(pq,output,phase)
        def phases():
            guard('open',(str(t/'X.npz'),'r',os.O_RDONLY))
            rejects(lambda:guard('open',(str(t/'G.nrrd'),'r',os.O_RDONLY)))
            rejects(lambda:guard('open',(str(t/'D.nrrd'),'r',os.O_RDONLY)))
            phase[0]='D_replay'; guard('open',(str(t/'D.nrrd'),'r',os.O_RDONLY))
            rejects(lambda:guard('open',(str(t/'G.nrrd'),'r',os.O_RDONLY)))
            phase[0]='point_weights'; rejects(lambda:guard('open',(str(t/'G.nrrd'),'r',os.O_RDONLY)))
            phase[0]='reference'; guard('open',(str(t/'G.nrrd'),'r',os.O_RDONLY))
            rejects(lambda:guard('open',(str(t/'foreign.pth'),'r',os.O_RDONLY)))
            rejects(lambda:guard('open',(str(t/'foreign.json'),'w',os.O_WRONLY|os.O_CREAT)))
            guard('open',(str(output/'allowed.npz'),'w',os.O_WRONLY|os.O_CREAT))
        check('phase_G_isolation_and_exact_payload_boundary',phases)
    def cache_reference():
        D=np.zeros((15,15,7),bool); D[2:13,2:13,3:5]=True
        A=np.eye(3); o=np.zeros(3); s=surface(D); world,face,*_=sample(s,A,o)
        table=np.column_stack(s).astype(np.int32)
        class Array:
            def __init__(self,x): self.x=x
            def numpy(self): return self.x
        centers=np.array([0,1]); donors=np.array([[0,2,3,4],[1,5,6,7]])
        trace=SimpleNamespace(calls=[dict(center_input_rows=Array(centers),donor_input_rows=Array(donors))])
        before=reference.bounded_paths
        actual=entry.reference_pass(np,reference,D,A,o,np.zeros_like(D),dict(face_table=table,face_index=face),world,trace,lambda _:None)
        assert reference.bounded_paths is before and actual['full_centers']==2
        g=reference.build_graph(D,A,o)
        for i,row in enumerate(centers):
            for k,col in enumerate(donors[i]):
                wanted='SELF_OR_DUPLICATE' if col==row else reference.classify(g,int(face[row]),int(face[col]),world[row],world[col],region_i='E',region_j='E')['reason_code']
                assert actual['reason_names'][actual['label_codes'][i,k]]==wanted
    check('all_center_reference_cache_matches_uncached_classifier',cache_reference)
    def point_support():
        class Array:
            def __init__(self,x): self.x=x
            def numpy(self): return self.x
        world=np.column_stack((np.arange(40),np.zeros(40),np.zeros(40))).astype(float)
        donors=np.array([[0]*16,list(range(2,18))])
        trace=SimpleNamespace(calls=[dict(center_input_rows=Array(np.array([0,1])),donor_input_rows=Array(donors))])
        calls=[]; got=entry.point_weights(np,kernels,world,trace,lambda:calls.append(1))
        assert got['reason'][0]=='EMPTY_NATIVE_SUPPORT' and not got['valid'][0] and np.all(got['C'][0]==0)
        assert got['valid'][1] and np.array_equal(got['C'][1],got['L'][1]) and abs(got['C'][1].sum()-1)<1e-12
        assert len(calls)==1 and np.isfinite(got['C']).all()
    check('streamed_point_weights_empty_and_fallback_accounting',point_support)
    def source_contract():
        tree=ast.parse((HERE/'lgcs_pilot2_entry_v1.py').read_bytes())
        text=(HERE/'lgcs_pilot2_entry_v1.py').read_text(encoding='utf-8')
        assert "seeded._build(lambda:cls(EasyDict(config)),'M0',q['mother_seed']" in text
        assert "(2026112101, 2026112102)" in text
        assert "model.load_state_dict(checkpoint['base_model'],strict=True)" in text
        assert 'os._exit(29)' in text and 'reference_deadline[0]' in text
        assert "reference_deadline[0]=time.monotonic()+q['reference_wall_seconds']" in text
        assert "helper._MONITOR=None" in text
        assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('backward','step','get_loss') for n in ast.walk(tree))
        assert not any(isinstance(n,ast.Subscript) and isinstance(n.slice,ast.Constant) and n.slice.value=='implant' for n in ast.walk(tree))
    check('real_builder_seed_and_loss_free_source_boundary',source_contract)
    def exact_hashes():
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            p=Path(tmp).resolve()/'file'; p.write_bytes(b'fixed')
            r=dict(path=str(p),bytes=5,sha256=hashlib.sha256(b'fixed').hexdigest())
            assert entry.exact(r)==p
            p.write_bytes(b'wrong'); rejects(lambda:entry.exact(r))
    check('exact_read_binding_rejects_changed_bytes',exact_hashes)
    def main_lifecycle(fail=False):
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            t=Path(tmp).resolve(); work=HERE/'lgcs_pilot2_entry_v1.py'; worker=dict(path=str(work),bytes=work.stat().st_size,sha256=hashlib.sha256(work.read_bytes()).hexdigest())
            qp=t/'request.json'; ap=t/'authorization.json'; rp=t/'runtime.json'
            qq=dict(q,controls=dict(request=str(qp),authorization=str(ap),runtime=str(rp)),identity=dict(hostname=entry.socket.gethostname(),uid=1000,python_realpath=str(Path(sys.executable).resolve()),gpu_uuid='GPU-SYNTHETIC'),deadline='2030-01-01T00:00:00+08:00',resources=dict(wall_seconds=1),reused_assets=[],bindings=dict(worker=worker),payload_assets=[],parent=dict(p2_support={}),output=str(t/'fresh_output'),environment={})
            qp.write_text(json.dumps(qq),encoding='utf-8'); qh=entry.digest(qp)
            aa=dict(auth,request_sha256=qh,user_authorization_text=qh); ap.write_text(json.dumps(aa),encoding='utf-8'); aah=entry.digest(ap)
            rr=dict(runtime,request_sha256=qh,authorization_sha256=aah); rp.write_text(json.dumps(rr),encoding='utf-8')
            argv=['entry','--request',str(qp),'--request-sha256',qh,'--authorization',str(ap),'--authorization-sha256',aah,'--runtime',str(rp),'--runtime-sha256',entry.digest(rp)]
            calls=[]
            def artificial_run(q,out,event,sample,deadline):
                calls.append('artificial_run'); sample()
                if fail: raise RuntimeError('synthetic failure')
                return dict(status='SYNTHETIC_ONLY',started=6,completed=6)
            support=SimpleNamespace(resources=lambda *a,**k:dict(rss_bytes=1))
            env=os.environ.copy()
            flags=SimpleNamespace(**{name:getattr(sys.flags,name) for name in dir(sys.flags) if not name.startswith('_') and not callable(getattr(sys.flags,name))})
            flags.isolated=1; flags.no_site=1
            try:
                with patch.object(entry,'source',return_value=support),patch.object(entry,'run',side_effect=artificial_run),patch.object(entry.os,'getuid',return_value=1000,create=True),patch.dict(os.environ,{'CUDA_VISIBLE_DEVICES':'GPU-SYNTHETIC'}),patch.object(sys,'argv',argv),patch.object(sys,'flags',flags),patch.object(sys,'dont_write_bytecode',True):
                    if fail: rejects(entry.main)
                    else: assert entry.main()==0
                target=t/'fresh_output'
                assert len(calls)==1 and target.is_dir()
                if fail:
                    assert not (target/'completion.json').exists() and 'synthetic failure' in (target/'events.jsonl').read_text()
                else:
                    assert json.loads((target/'completion.json').read_bytes())['request_sha256']==qh
            finally:
                os.environ.clear(); os.environ.update(env)
    check('actual_main_authorize_start_sample_complete_lifecycle',main_lifecycle)
    check('actual_main_failure_evidence_no_completion_or_retry',lambda:main_lifecycle(True))
    def launcher_timeout():
        text=(HERE/'lgcs_pilot2_launcher_v1.py').read_text(encoding='utf-8')
        ast.parse(text)
        assert 'subprocess.run' in text and 'timeout=' in text and 'stdin=subprocess.DEVNULL' in text
        assert 'except subprocess.TimeoutExpired:' in text and 'attempts=1' in text
        assert 'root.mkdir()' in text and 'os.path.lexists(root)' in text
    check('single_launcher_hard_timeout_and_fresh_evidence',launcher_timeout)
    evidence=dict(status='PASS',checks=checks,patient_arrays=0,server_operations=0,real_complete_forward=0,model_constructed=False,CUDA_calls=0,scope='Synthetic entry/control contracts; full Mamba and native providers not exercised')
    (out/'CPU_short_entry_receipt_v1.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    print(json.dumps(dict(status='PASS',checks=len(checks),CUDA_calls=0)))

if __name__=='__main__': main(sys.argv[1])
