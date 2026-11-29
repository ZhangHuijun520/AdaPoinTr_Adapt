"""Artificial CPU checks for the exact support boundary and hash authorization."""
import ast,hashlib,importlib.util,json,sys
from pathlib import Path
import torch
HERE=Path(__file__).resolve().parent
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def rejected(fn):
 try:fn()
 except ValueError:return
 raise AssertionError('invalid input accepted')
def main():
 out=HERE/'pilot_cpu_validation_v1';out.mkdir(exist_ok=False)
 stats=load('sbc_stats_test',HERE/'sbc_pilot_support_v1.py')
 entry=load('sbc_entry_test',HERE/'sbc_pilot15_entry_v1.py')
 records=[]
 def check(name,fn):
  try:detail=fn();records.append(dict(check=name,status='PASS',detail=detail))
  except Exception as exc:
   records.append(dict(check=name,status='FAIL',error=repr(exc)));save('FAIL_STOP');raise
 def save(status):
  (out/'receipt.json').write_text(json.dumps(dict(status=status,checks=records,CUDA_initialized=torch.cuda.is_initialized(),
   actual_model_forwards=0,real_data_computations=0,optimizer_steps=0),indent=2),encoding='utf-8')
 torch.set_num_threads(2)
 def bins():
  d=torch.tensor([0.,1.,1.5,2.,2.5,3.,4.,21.]*8)
  lab=torch.tensor([0]*32+[1]*32,dtype=torch.uint8)
  r=stats.summarize(d,torch.arange(64),lab,1.)
  assert r['E']['bins_counts']==r['J']['bins_counts']==[8,4,8,12]
  assert r['E']['active_rows']==12 and r['E']['far20_rows']==4
  assert r['TV']==0. and not r['support_pass']
  assert r['E']['phi_prime_quantiles'][0]==0
  return r
 check('01_exact_bins_thresholds_saturation_TV_zero',bins)
 def support():
  lab=torch.tensor([0]*320+[1]*320,dtype=torch.uint8)
  d=torch.full((640,),4.);d[:32]=2.;d[320:352]=2.
  ix=torch.zeros(640,dtype=torch.int64);ix[:32]=torch.arange(32)*32;ix[320:352]=torch.arange(32)*32
  r=stats.summarize(d,ix,lab,1.);assert r['support_pass']
  assert r['E']['active_fraction']==.1 and r['E']['distinct_parents']==32
  assert r['E']['top8_parent_fraction']==.25
  d[31]=3.;assert not stats.summarize(d,ix,lab,1.)['support_pass']
  d[31]=2.;ix[:32]=0;assert not stats.summarize(d,ix,lab,1.)['support_pass']
 check('02_32_rows_10percent_16parents_joint_support_boundaries',support)
 def tv():
  lab=torch.tensor([0]*32+[1]*96,dtype=torch.uint8)
  r=stats.summarize(torch.full((128,),2.),torch.arange(128)*32,lab,1.)
  assert abs(r['TV']-.25)<1e-14
  r=stats.summarize(torch.full((128,),4.),torch.arange(128)*32,lab,1.)
  assert r['TV'] is None and r['TV_pass'] is None
  assert r['E']['saturated_loss_fraction']==1
 check('03_unequal_region_TV_and_zero_gradient_denominator',tv)
 def near():
  p=torch.tensor([[-1.,0,0],[1.,0,0],[4.,0,0]])
  g=torch.tensor([[0.,0,0],[3.,0,0]])
  d,ix=stats.nearest(torch,p,g)
  assert d.tolist()==[1.,1.] and ix.tolist()==[0,2]
  z=stats.nearest(torch,p[:1],p[:1]);assert z[0].item()==0 and z[1].item()==0
  rejected(lambda:stats.nearest(torch,p.double(),g))
 check('04_G_to_P_and_first_dense_row_tie_and_zero',near)
 def physical():
  lab=torch.tensor([0]*32+[1]*32,dtype=torch.uint8);ix=torch.arange(64)*32
  a=stats.summarize(torch.full((64,),.02),ix,lab,100.)
  b=stats.summarize(torch.full((64,),2.),ix,lab,1.)
  assert abs(a['E']['phi_mean']-b['E']['phi_mean'])<1e-6
  rejected(lambda:stats.summarize(torch.ones(64),ix,lab,0.))
  rejected(lambda:stats.summarize(torch.ones(64),ix,lab.bool(),1.))
  rejected(lambda:stats.summarize(torch.full((64,),float('nan')),ix,lab,1.))
 check('05_physical_scale_and_invalid_inputs',physical)
 def auth():
  h='a'*64;ah='b'*64;q=dict(status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False)
  a=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text='Authorize '+h)
  r=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256=ah)
  entry.authorize(q,h,a,ah,r)
  rejected(lambda:entry.authorize(q,'c'*64,a,ah,r))
  rejected(lambda:entry.authorize(q,h,{**a,'user_authorization_text':'yes'},ah,r))
  rejected(lambda:entry.authorize(q,h,a,'d'*64,r))
 check('06_real_authorize_path_exact_hash_and_one_way_runtime',auth)
 def graph():
  for f in ('sbc_pilot15_entry_v1.py','sbc_pilot_support_v1.py'):ast.parse((HERE/f).read_bytes())
  s=(HERE/'sbc_pilot15_entry_v1.py').read_text()
  assert "counts['full_forward']<15" in s and "counts==q['counts']" in s
  assert '.backward(' not in s and '.step(' not in s
  assert 'model.load_state_dict(checkpoint[\'base_model\'],strict=True)' in s
  assert "hashlib.sha256(lab.tobytes())" in s
  assert "fingerprint(model)==before" in s
  assert not torch.cuda.is_initialized()
 check('07_short_entry_loading_budget_hash_state_and_no_update_static_contract',graph)
 save('ARTIFICIAL_CPU_PASS_NOT_REAL_CUDA_ADMISSION')
 print(json.dumps({'CPU_pass':len(records),'CUDA_initialized':torch.cuda.is_initialized()}))
if __name__=='__main__':main()
