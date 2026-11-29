"""Bounded deployment schedule and synchronized whole-native measurement. No model imports."""
import time

COUNTS=dict(forward=128,warmup_forward=8,measured_forward=120,loss=0,backward=0,optimizer_step=0,extra_FC_replay=0)
PATHS=('cold_CPU_to_GPU','hot_GPU_input')
def need(ok,why):
 if not ok:raise ValueError(why)
def schedule(ids):
 need(len(ids)==len(set(ids))==10,'ten fixed training cases');out=[];warmed=set();block=0
 for pi,path in enumerate(PATHS):
  for repeat in range(3):
   arms=('N','S') if (pi+repeat)%2==0 else ('S','N')
   for arm in arms:
    block+=1
    if (path,arm) not in warmed:
     for w in range(2):out.append(dict(index=len(out)+1,block=block,path=path,arm=arm,case_id=ids[0],warmup=True,repeat=w))
     warmed.add((path,arm))
    for cid in ids:out.append(dict(index=len(out)+1,block=block,path=path,arm=arm,case_id=cid,warmup=False,repeat=repeat))
 need(len(out)==128 and sum(r['warmup'] for r in out)==8,'128 exact calls');return out
class Budget:
 def __init__(self,rows):self.rows=rows;self.used=0
 def claim(self,row):
  need(self.used<len(self.rows) and row==self.rows[self.used],'exact call order and upper bound');self.used+=1
 def finish(self):need(self.used==128,'all128 calls completed')
def measure(torch,model,cpu,path,*,transfer=None,clock_ns=time.perf_counter_ns):
 """Cold transfer is inside synchronized wall time; hot transfer is outside."""
 need(path in PATHS,'known timed path')
 if transfer is None:transfer=lambda x:x.to('cuda:0')
 with torch.inference_mode():
  x=transfer(cpu) if path==PATHS[1] else None
  torch.cuda.synchronize(0);torch.cuda.reset_peak_memory_stats(0)
  resident_allocated=torch.cuda.memory_allocated(0);resident_reserved=torch.cuda.memory_reserved(0)
  start=clock_ns()
  if path==PATHS[0]:x=transfer(cpu)
  result=model(x)
  torch.cuda.synchronize(0);elapsed=(clock_ns()-start)/1e9
  allocated=torch.cuda.max_memory_allocated(0);reserved=torch.cuda.max_memory_reserved(0)
 need(elapsed>0,'positive synchronized wall duration')
 return result,dict(seconds=elapsed,resident_allocated_bytes=resident_allocated,resident_reserved_bytes=resident_reserved,peak_allocated_bytes=allocated,peak_reserved_bytes=reserved)
def summarize(np,rows):
 need(len(rows)==128 and sum(r['warmup'] for r in rows)==8,'complete timing records');groups={};checks={}
 for path in PATHS:
  groups[path]={}
  for arm in ('N','S'):
   samples=[r for r in rows if r['path']==path and r['arm']==arm and not r['warmup']]
   need(len(samples)==30 and len({r['case_id'] for r in samples})==10,'all30 samples per path/arm')
   v=np.array([r['seconds'] for r in samples],dtype=np.float64);need(np.isfinite(v).all() and np.all(v>0),'finite timings')
   groups[path][arm]=dict(samples=30,cases=10,P50_seconds=float(np.percentile(v,50)),P95_seconds=float(np.percentile(v,95)),minimum_seconds=float(v.min()),maximum_seconds=float(v.max()),peak_allocated_bytes=max(r['peak_allocated_bytes'] for r in samples),peak_reserved_bytes=max(r['peak_reserved_bytes'] for r in samples),sampled_post_forward_SMI_used_MiB_max=max(r['post_forward_resources']['used_MiB'] for r in samples),resident_allocated_bytes_min=min(r['resident_allocated_bytes'] for r in samples),resident_allocated_bytes_max=max(r['resident_allocated_bytes'] for r in samples))
  n,s=groups[path]['N'],groups[path]['S'];a=s['P50_seconds']/n['P50_seconds'];b=s['P95_seconds']/n['P95_seconds'];m=s['peak_allocated_bytes']-n['peak_allocated_bytes']
  checks[path]=dict(P50_ratio=a,P50_ratio_max=1.10,P50_pass=a<=1.10,P95_ratio=b,P95_ratio_max=1.15,P95_pass=b<=1.15,peak_allocated_extra_bytes=m,peak_allocated_extra_bytes_max=16*1024**2,peak_pass=m<=16*1024**2)
 return dict(status='MEASUREMENTS_COMPLETE_AWAITING_FORMAL_FREEZE',groups=groups,threshold_checks=checks,all_preregistered_timing_thresholds_pass=all(c['P50_pass'] and c['P95_pass'] and c['peak_pass'] for c in checks.values()),counts=COUNTS,aggregation='All30 unfiltered samples per path/arm, np.percentile default linear; no fastest-subset selection',SMI_note='SMI is sampled outside timed regions and by the resource monitor; reported maximum is a sampled occupancy maximum, not a guaranteed instantaneous hardware peak',original_training_to_inference_same_GPU_criterion_met=False)
