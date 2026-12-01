"""Artificial-only storage, padding/cropping and exact worker success/failure tests."""
import os
os.environ.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2')
import ast,copy,hashlib,importlib.util,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import torch,numpy as np
HERE=Path(__file__).resolve().parent;B=HERE.parent;ROOT=HERE.parents[2];P=B/'p1_cuda_preparation_v1'
sys.path[:0]=[str(HERE),str(B/'p1_isolated_cpu_v1')]
import ncp_reference550_core_v1 as core,ncp_reference550_entry_v1 as entry,ncp_staged_storage_v1 as storage
def rec(p):return dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def put(p,v):p.write_text(json.dumps(v),encoding='utf-8');return rec(p)
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def scopes(ids):
 out=[]
 for i in range(0,len(ids),8):
  v=ids[i:i+8];n=len(v);out.append(dict(batch_index=len(out),valid_ids=v,physical_FC_slots=v+[v[0]]*(8-n),valid_slots=list(range(n)),discard_FC_padding_slots=list(range(n,8)),distance_pair_only_valid_cases=True))
 return out
class Contracts(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.rt=load('ref550_fixture_runtime',P/'ncp_cuda_runtime_v1.py');cls.legacy=load('ref550_fixture_legacy',ROOT/'outputs/bcsp_sbc_20261128_v2/p1_calibration_amendment_v1/bcsp_sbc_loss_pcap_v2.py');cls.ch=load('ref550_fixture_ch',ROOT/'work/PoinTr_mamba_v12_dev/extensions/chamfer_dist/__init__.py')
  cls.mlp=rec(ROOT/'outputs/cranial_bcsp_geov1_20261024/implementation_candidate_v4/overlay/models/Transformer_utils.py');cls.head=rec(ROOT/'outputs/bcsp_publish_20261104_v2/models/AdaPoinTr.py')
 def fixture(self,n=3,fold='C'):
  torch.manual_seed(739);fc=self.rt.build_fc(torch,self.mlp,self.head).eval()
  for p in fc.parameters():p.requires_grad_(False)
  h=torch.randn(n,2,384);q=torch.randn(n,2,3);H=torch.cat([h,h[:1].expand(8-n,-1,-1)]);Q=torch.cat([q,q[:1].expand(8-n,-1,-1)])
  with torch.no_grad():p0=(fc(H)+Q.unsqueeze(-2)).reshape(8,64,3)[:n].clone()
  G=p0+.125;labels=torch.tensor([[0]*32+[1]*32]*n,dtype=torch.uint8);scale=torch.ones(n);ids=['train__ARTIFICIAL_'+str(i) for i in range(n)]
  batch=dict(H=H,Q=Q,G=G,P0=p0,labels=labels,scale=scale,training_ids=set(ids),mother_sha256='a'*64,provenance=[dict(cache_sha256='b'*64)]*n)
  return fc,batch,scopes(ids)[0]
 def test_01_complete_schedule_and_tail(self):
  ids=['train__ARTIFICIAL_'+str(i) for i in range(315)];b=scopes(ids[40:]);core.validate_batches('C',ids,ids[:40],b)
  self.assertEqual(len(b),35);self.assertEqual(len(b[-1]['valid_ids']),3);self.assertEqual(sum(len(x['valid_ids']) for x in b),275)
  bad=copy.deepcopy(b);bad[-1]['valid_ids'][0]=ids[0]
  with self.assertRaises(ValueError):core.validate_batches('C',ids,ids[:40],bad)
 def test_02_padding_cropped_before_exact_distance(self):
  for n in (3,8):
   fc,b,s=self.fixture(n);budget=core.Budget();calls=[];original=self.legacy.FrozenChamferBridge(self.ch)
   class Bridge:
    def pair(self,p,g):calls.append((p.shape,g.shape));return original.pair(p,g)
   before=self.rt.fingerprint(torch,fc);ref,e=core.materialize(fc,Bridge(),b,'C',s,budget,True)
   self.assertEqual(calls,[(torch.Size((n,64,3)),torch.Size((n,64,3)))]);self.assertEqual(ref.native.shape,(n,64));self.assertEqual(before,self.rt.fingerprint(torch,fc));self.assertEqual(budget.counts['discarded_padding_slots'],8-n)
   with self.assertRaisesRegex(ValueError,'regenerate'):core.materialize(fc,Bridge(),b,'C',s,budget,True)
 def test_03_padding_and_teacher_identity_failures(self):
  for kind in ('pad','P0','grad','dtype'):
   fc,b,s=self.fixture()
   if kind=='pad':b['H'][7]+=1
   elif kind=='P0':b['P0']+=.01
   elif kind=='grad':next(fc.parameters()).requires_grad_(True)
   else:b['G']=b['G'].double()
   with self.assertRaises(ValueError):core.materialize(fc,self.legacy.FrozenChamferBridge(self.ch),b,'C',s,core.Budget(),True)
 def test_04_storage_peak_and_handoff(self):
  self.assertEqual(storage.PEAK,18.75*storage.GiB);storage.gate(20*storage.GiB,40*storage.GiB)
  for args in [(18*storage.GiB,40*storage.GiB,0,False),(20*storage.GiB,35*storage.GiB,0,False),(20*storage.GiB,40*storage.GiB,1,False),(20*storage.GiB,40*storage.GiB,0,True)]:
   with self.assertRaises(ValueError):storage.gate(*args)
 def worker(self,tmp,broken=False):
  root=Path(tmp).resolve();assets=root/'assets';assets.mkdir();fc,b,s=self.fixture(8);manifest=dict(folds={})
  for f in ('C','D'):
   ids=['train__ARTIFICIAL_'+str(i) for i in range(315)];fp=assets/(f+'_FC.pth');torch.save(fc.state_dict(),fp);fm=dict(canonical_ids=ids,cases={},reused_references={},N_FC=rec(fp),mother_sha256='a'*64,batches=scopes(ids[40:]))
   for i,cid in enumerate(ids):
    row=dict(fold=f,role='train',mother_sha256='a'*64,cache_sha256='b'*64)
    if i<40:
     if i%8==0:
      p=assets/(f+'_old_'+str(i//8)+'.pth');p.write_bytes(b'ARTIFICIAL frozen prior reference bytes')
     fm['reused_references'][cid]=dict(format='batch_pth_slot',file=rec(p),slot=i%8)
    else:
     # Repeated geometry is deliberate artificial data; identities remain unique.
     arrays={k:b[k][0].numpy().copy() for k in ('H','Q','G','P0','labels')};arrays['scale']=b['scale'][:1].numpy().copy()
     if broken and f=='C' and i==40:arrays['P0']+=.01
     p=assets/(f+'_'+cid+'.npz');np.savez_compressed(p,**arrays);row.update(input=rec(p),array_hashes={k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in arrays.items()})
    fm['cases'][cid]=row
   manifest['folds'][f]=fm
  mrec=put(root/'manifest.json',manifest)
  q=dict(identity=dict(hostname='ARTIFICIAL',python_realpath=str(Path(sys.executable).resolve()),python_version=sys.version.split()[0],gpu_uuid='MOCK',gpu_name='MOCK',driver_version='MOCK',total_MiB='24564',torch_version=torch.__version__,numpy_version=np.__version__,torch_cuda_version=torch.version.cuda),sources=dict(entry=rec(HERE/'ncp_reference550_entry_v1.py'),core=rec(HERE/'ncp_reference550_core_v1.py'),runtime=rec(P/'ncp_cuda_runtime_v1.py'),binding=rec(B/'p1_isolated_cpu_v1/ncp_reference_binding_v1.py'),legacy=rec(Path(self.legacy.__file__)),chamfer=rec(Path(self.ch.__file__)),mlp=self.mlp,head=self.head),dependencies=[],manifest=mrec,output=str(root/'out'),request_path=str(root/'request.json'),authorization_path=str(root/'auth.json'),deadline_epoch=9999999999,site_packages=str(Path(torch.__file__).parents[1]),environment_readonly_roots=[str(Path(sys.prefix)),str(Path(sys.base_prefix)),os.environ.get('SYSTEMROOT','C:/Windows')],counts=core.LIMITS,resources=dict(minimum_disk_bytes=1024,output_bytes=1024**3,wall_seconds=1800,rss_bytes=8*1024**3,torch_peak_bytes=20*1024**3))
  q['output_files']=['reference_index630.json','batch_events70.json','resources.json','restoration.json','watchdog_failure.json','failure.json','completion.json']+[f+'_'+cid+'_native_reference.npz' for f,v in manifest['folds'].items() for cid in v['canonical_ids'][40:]]
  q['staged_storage']=dict(required_staged_start_free_bytes=storage.PEAK)
  q['sources']['artificial_fixture']=rec(Path(__file__))
  auth=dict(action='NCP_REFERENCE550_ONCE',request_sha256='a'*64,counts=q['counts'],automatic_retry=False,training=False)
  original=self.rt.load_module
  def load(n,r):
   m=original(n,r)
   if n=='ncp_ref550_core':
    original_mat=m.materialize;m.materialize=lambda *a,**kw:original_mat(*a,**dict(kw,synthetic=True))
   return m
  fake=types.SimpleNamespace(RUSAGE_SELF=0,getrusage=lambda _:types.SimpleNamespace(ru_maxrss=1000));orig_read=Path.read_text
  def read(path,*a,**kw):
   if path.as_posix()=='/proc/meminfo':return 'MemAvailable: 10000000 kB\n'
   return orig_read(path,*a,**kw)
  cuda={k:(lambda *a,**kw:None) for k in ('set_device','init','synchronize','reset_peak_memory_stats','set_rng_state_all')};cuda.update(is_initialized=lambda:True,get_rng_state_all=lambda:[],max_memory_allocated=lambda:0)
  with patch.object(entry.socket,'gethostname',return_value='ARTIFICIAL'),patch.object(entry.os,'getuid',return_value=1000,create=True),patch.object(Path,'read_text',read),patch.dict(os.environ,{'CUDA_VISIBLE_DEVICES':'MOCK'}),patch.dict(sys.modules,{'resource':fake}),patch('subprocess.run',return_value=types.SimpleNamespace(returncode=0,stdout='MOCK, MOCK, MOCK, 24564, 1',stderr='')),patch.multiple(torch.cuda,**cuda),patch.object(torch.nn.Module,'cuda',lambda self,*a,**k:self),patch.object(torch.Tensor,'cuda',lambda self,*a,**k:self),patch.object(self.rt,'load_module',side_effect=load):
   # Use the already-bound helper object so the actual worker exercises the patched exact loader.
   original_entry_load=entry.load
   def eload(n,r):return self.rt if n=='ncp_ref550_runtime' else load(n,r) if n=='ncp_ref550_core' else original_entry_load(n,r)
   with patch.object(entry,'load',side_effect=eload):rc=entry.execute(q,'a'*64,auth)
  completion=json.loads((root/'out/completion.json').read_bytes());self.assertTrue(completion['restoration_pass'])
  if broken:
   self.assertEqual(rc,1);self.assertIn('native P0 replay',(root/'out/failure.json').read_text());self.assertEqual(completion['counts']['FC_forward'],1)
  else:
   self.assertEqual(rc,0,(root/'out/failure.json').read_text() if (root/'out/failure.json').exists() else '')
   self.assertEqual(completion['counts'],core.LIMITS);self.assertEqual(len(list((root/'out').glob('*.npz'))),550)
   idx=json.loads((root/'out/reference_index630.json').read_bytes());self.assertFalse(idx['folds']['C']['formal_freeze_pass']);self.assertEqual(len(idx['folds']['C']['cases']),315)
 def test_05_actual_worker_success_550_plus80(self):
  with tempfile.TemporaryDirectory() as t:self.worker(t)
 def test_06_actual_worker_failure_has_trace_and_restore(self):
  with tempfile.TemporaryDirectory() as t:self.worker(t,True)
 def test_07_no_CUDA_and_source_parse(self):
  self.assertFalse(torch.cuda.is_initialized())
  for p in HERE.glob('*.py'):ast.parse(p.read_bytes())
if __name__=='__main__':
 torch.set_num_threads(2);r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Contracts))
 with (HERE/(sys.argv[1] if len(sys.argv)>1 else 'reference550_CPU_receipt_v1.json')).open('x',encoding='utf-8') as f:json.dump(dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),artificial_only=True,actual_worker_success_and_failure_tested=True,real_cases_loaded=0,real_teacher_materializations=0,real_CUDA_calls=0,optimizer_steps=0),f,indent=2)
 sys.exit(0 if r.wasSuccessful() else 1)
