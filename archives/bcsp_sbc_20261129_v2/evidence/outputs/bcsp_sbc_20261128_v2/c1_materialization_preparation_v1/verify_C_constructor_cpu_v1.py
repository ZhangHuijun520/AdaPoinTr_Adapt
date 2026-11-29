"""Actual frozen builder functions on CPU up to a deliberate legacy-builder stop."""
import ast,hashlib,importlib.util,json,sys
from pathlib import Path
from types import SimpleNamespace,ModuleType
import torch
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=HERE/'constructor_cpu_regression_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def function(path,name,env):
    n=next(n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[n],type_ignores=[]),str(path),'exec'),env)
    return env[name]
def rejected(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('invalid construction accepted')
def main():
    OUT.mkdir(exist_ok=False);checks=[]
    def save(status):
        (OUT/'CPU_receipt_v1.json').write_text(json.dumps(dict(status=status,checks=checks,CUDA_initialized=torch.cuda.is_initialized(),
            actual_full_models_built=0,full_forwards=0,checkpoint_loaded=False,optimizer_steps=0,
            scope='Actual frozen _source/_compile/_build and original RBSS seed_builder executed; legacy builder intentionally aborts before model/Mamba construction.'),indent=2),encoding='utf-8')
    def check(name,fn):
        try:detail=fn();checks.append(dict(check=name,status='PASS',details=detail));save('RUNNING');print('PASS',name,flush=True)
        except Exception as exc:checks.append(dict(check=name,status='FAIL',error=repr(exc)));save('FAIL_STOP');raise
    contract=json.loads((HERE.parent/'p0a_readonly_v1/FC_and_actual_L0_static_contract_v1.json').read_bytes())
    sources={r['key']:r for r in contract['source_bindings']}
    seeded_path=Path(sources['prime_seeded_parent']['path']);oasg_path=Path(sources['oasg_entry']['path'])
    prefix_path=ROOT/'outputs/bcsp_rbss_20261126_v2/p0b_prefix16_v1/rbss_prefix16_v1.py'
    assert sha(seeded_path)==sources['prime_seeded_parent']['sha256']
    assert sha(oasg_path)==sources['oasg_entry']['sha256']
    assert sha(prefix_path)=='1541ed8b285a8088afc0dd9c0f9b40ca0245bf5fdca3ce4674bd2ad6b18469ad'
    adapter=load('sbc_constructor_candidate',HERE/'sbc_C_constructor_adapter_v1.py')
    env=dict(ast=ast,Path=Path,hashlib=hashlib,require=adapter.need)
    oasg=SimpleNamespace(_source=function(oasg_path,'_source',env),_compile=function(oasg_path,'_compile',env))
    parent=SimpleNamespace(_build=function(seeded_path,'_build',dict(torch=torch)),native_mixer=lambda:None)
    original=parent._build
    oldenv=dict(ast=ast,need=adapter.need,INITIALIZATIONS=((2026112701,2026112703),(2026112801,2026112803)))
    historical=function(prefix_path,'seed_builder',oldenv)
    calls=[]
    class DeliberateCPUStop(Exception):pass
    def legacy():
        calls.append(torch.initial_seed());raise DeliberateCPUStop('registered guard passed; stop before any model')
    def call_until_stop(builder):
        before=torch.get_rng_state().clone()
        try:builder(legacy,'M0',2026112101,parent.native_mixer,artificial_fixture=False)
        except DeliberateCPUStop:pass
        else:raise AssertionError('expected explicit CPU stop')
        assert torch.equal(before,torch.get_rng_state())
    def original_identity():
        returned=adapter.seed_builder(parent,oasg,adapter.PARENT_SHA)
        assert returned is original and parent._build is original
        return {'returned_original_function':True,'original_code_not_recompiled_or_mutated':True}
    check('01_verified_original_function_returned_by_identity',original_identity)
    def old_failure():
        old=historical(parent,oasg,adapter.PARENT_SHA);n=len(calls)
        rejected(lambda:old(legacy,'M0',2026112101,parent.native_mixer,artificial_fixture=False))
        assert len(calls)==n
        return {'old_RBSS_guard_rejects_seed2_before_legacy':True}
    check('02_exact_historical_seed_builder_reproduces_failure',old_failure)
    def new_success():
        n=len(calls);call_until_stop(adapter.seed_builder(parent,oasg,adapter.PARENT_SHA))
        assert len(calls)==n+1 and calls[-1]==2026112101
    check('03_real_seeded_build_accepts_seed2_private_RNG_restored',new_success)
    def guards():
        n=len(calls)
        for variant,seed in [('M0',2026112701),('M0',2026112801),('T0',2026112101),('M0',True),('M0','2026112101')]:
            rejected(lambda:original(legacy,variant,seed,parent.native_mixer,artificial_fixture=False))
        assert len(calls)==n
        rejected(lambda:adapter.seed_builder(parent,oasg,'0'*64))
        rejected(lambda:adapter.seed_builder(SimpleNamespace(_build=lambda:None),oasg,adapter.PARENT_SHA))
    check('04_invalid_seed_variant_type_and_source_hash_still_rejected',guards)
    def same_graph():
        old=next(n for n in ast.parse(prefix_path.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=='build_model')
        new=next(n for n in ast.parse((HERE/'sbc_C_constructor_adapter_v1.py').read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=='build_model')
        dump=lambda seq:[ast.dump(n,include_attributes=False) for n in seq]
        assert dump(new.body[:2])==dump(old.body[:2]) and dump(new.body[3:])==dump(old.body[2:])
        return {'only_addition_to_build_model_body':'fixed donor/head seed identity guard','graph_install_and_parameter_assertions_unchanged':True}
    check('05_build_model_body_AST_matches_original_except_fixed_seed_guard',same_graph)
    def real_adapter_path():
        # Keep adapter.seed_builder and frozen parent._build real; only stop the legacy CPU class.
        fake_name='sbc_frozen_seeded_parent_cpu';oasg_name='sbc_frozen_oasg_cpu'
        previous={k:sys.modules.get(k) for k in (fake_name,oasg_name,'models.AdaPoinTr','easydict')}
        oldnames=[]
        q=dict(module_names=dict(prime_seeded_parent=fake_name,oasg_entry=oasg_name),
            implementation=dict(prime_seeded_parent=dict(sha256=adapter.PARENT_SHA)),static_config=dict(path=str(OUT/'fixture_config.json')))
        (OUT/'fixture_config.json').write_text('{"model":{}}',encoding='utf-8')
        fake=ModuleType('models.AdaPoinTr');fake.AdaPoinTr=lambda config:legacy()
        ed=ModuleType('easydict');ed.EasyDict=lambda config:config
        try:
            sys.modules[fake_name]=parent;sys.modules[oasg_name]=oasg;sys.modules['models.AdaPoinTr']=fake;sys.modules['easydict']=ed
            before=torch.get_rng_state().clone();n=len(calls)
            try:adapter.build_model(q,SimpleNamespace(exact=lambda r:Path(r['path'])),torch,None,2026112101,2026112402)
            except DeliberateCPUStop:pass
            else:raise AssertionError('legacy stop missing')
            assert len(calls)==n+1 and calls[-1]==2026112101 and torch.equal(before,torch.get_rng_state())
            for seed,head in ((2026112102,2026112402),(2026112101,2026112401)):
                rejected(lambda:adapter.build_model(q,None,torch,None,seed,head))
            assert len(calls)==n+1
        finally:
            for k,v in previous.items():
                if v is None:sys.modules.pop(k,None)
                else:sys.modules[k]=v
    check('06_actual_adapter_to_real_builder_path_and_wrong_donor_head_rejection',real_adapter_path)
    def bindings():
        oldq=HERE.parent/'p0b_pilot15_preparation_v1/SBC_P0b_pilot15_execution_request_mt93wz_v1.json'
        assert sha(oldq)=='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f'
        assert sha(seeded_path)==sources['prime_seeded_parent']['sha256'] and sha(prefix_path)=='1541ed8b285a8088afc0dd9c0f9b40ca0245bf5fdca3ce4674bd2ad6b18469ad'
        assert not torch.cuda.is_initialized()
    check('07_historical_sources_request_and_CUDA_boundary_unchanged',bindings)
    save('REAL_SEED_BUILDER_CPU_REGRESSION_PASS_NOT_CUDA_ADMISSION')
    (OUT/'source_bindings_v1.json').write_text(json.dumps([dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p)) for p in
        (seeded_path,oasg_path,prefix_path,HERE/'sbc_C_constructor_adapter_v1.py',Path(__file__))],indent=2),encoding='utf-8')
    print('CONSTRUCTOR_CPU_PASS',len(checks))
if __name__=='__main__':main()
