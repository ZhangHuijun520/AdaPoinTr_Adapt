"""Read-only audit of the completed P4 v2 measurement on its original host."""

from collections import Counter
import json
import runpy

from p4_launch_once import HERE, REQUEST, digest, planned_jobs, require, unit_counts, write_exclusive

TRANSPORT = HERE / "transport_mrb8dn_v2"
STEM = "PV1_CB_P4_same_gpu_measurement_mrb8dn"
ROOT = "/home/jovyan/pv1_cb_p4_resource_mrb8dn_v2"
REQUEST_SHA = "2f2280462f5e26fc49ce10f434a24f014533e2725bba6b51942c9a688ec1b613"
COMPLETION_SHA = "c05b68603c7b8ee2a37f6c0d2d9296f2d98a41340b0fdb1cb5d46f4148fcc7e8"

COMMON = """import json,hashlib,socket,math
from pathlib import Path
assert socket.gethostname()==HOST
r=Path(ROOT)/'run'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def emit(x):print('PV1_CB_READONLY='+json.dumps(x,allow_nan=False,separators=(',',':')))
"""

INVENTORY = """import subprocess
c=r/'completion.json'
assert sha(c)==DONE
d=json.loads(c.read_bytes())
l=r/'units.jsonl'
rows=[json.loads(x) for x in l.read_bytes().splitlines()]
assert d['request_sha256']==Q and d['status']=='COMPLETE_PENDING_READONLY_AUDIT'
assert rows==d['units'] and sha(l)==d['units_sha256']
a=r/'attempt.json'
assert json.loads(a.read_bytes())['request_sha256']==Q and not Path('/proc') .joinpath(str(PID)).exists()
names={'attempt.json','completion.json','units.jsonl'}|{x[k] for x in rows for k in ('evidence','log')}
assert {p.name for p in r.iterdir()}==names and all(p.resolve()==p and p.is_file() for p in r.iterdir())
g=subprocess.check_output(['nvidia-smi','--query-gpu=uuid,driver_version','--format=csv,noheader,nounits'],text=True,timeout=8).strip().split(', ')
emit(dict(completion=sha(c),ledger=sha(l),attempt=sha(a),launch_log=sha(r.parent/'launch_v2.log'),gpu=g,
 files=len(names),terminal_rehashes=d['terminal_checkpoints_rehashed'],production_updates=d['production_optimizer_updates']))
"""

VERIFY = """from collections import Counter
ledger=[json.loads(x) for x in (r/'units.jsonl').read_bytes().splitlines()]
out=[]
for ix,job,w,n,slots,state in EXPECT:
 e=ledger[ix]
 f,a,ph,c,s=job;p=ph[0]
 key=(f,a,c,s)
 assert e['job']==job and (e['warm'],e['timed'],e['phase'])==(w,n,p)
 fn='unit_%03d'%ix
 assert (e['evidence'],e['log'])==(fn+'.jsonl',fn+'.log')
 file=r/e['evidence'];log=r/e['log']
 assert sha(file)==e['sha256'] and sha(log)==e['log_sha256']
 b,*rows,z,t=map(json.loads,file.read_bytes().splitlines())
 assert (b['kind'],z['kind'],t['kind'])==('telemetry_before','telemetry_after','terminal')
 assert all(tuple(x[k] for k in ('fold','arm','case_id','session'))==key for x in (b,*rows,z,t))
 assert all(x['phase']==p and x['device']['uuid']==GPU for x in (b,z))
 assert len(rows)==w+n
 for k,x in enumerate(rows,1):
  assert (x['kind'],x['phase'],x['index'],x['warmup'])==('sample',p,k,k<=w)
  assert 0<x['host_ms'] and ((x['cuda_ms'] is None) if p not in ('COLD','NET-HOT') else 0<x['cuda_ms'])
  for m in ('allocated','reserved'):
   assert x['peak_'+m]-x['base_'+m]==x['added_'+m]>=0
  assert 0<=x['base_allocated']<=x['base_reserved']<=x['peak_reserved'] and x['peak_allocated']<=x['peak_reserved']
 u=w+n if p in ('TRAIN-STEP','ADAMW-FIRST') else 0
 assert e['updates']==t['optimizer_updates']==u and t['input_state']==state and (t['final_state']!=state)==bool(u)
 if p in ('F+B','TRAIN-STEP','ADAMW-FIRST'):
  assert t['optimizer_slots_before']==(slots if p=='TRAIN-STEP' else 0) and t['optimizer_slots_after']==(slots if u else 0)
 out.append([ix,e['sha256'],e['log_sha256'],w,n,u])
emit(out)
"""

METRICS = """from collections import defaultdict
ledger=[json.loads(x) for x in (r/'units.jsonl').read_bytes().splitlines()]
groups=defaultdict(list);sessions=defaultdict(list);cold=[];tele=defaultdict(list);params=set()
for e in ledger:
 f,a,ph,c,s=e['job'];p=ph[0]
 if (f,a)!=(F,A):continue
 file=r/e['evidence']
 assert sha(file)==e['sha256']
 b,*rows,z,t=map(json.loads,file.read_bytes().splitlines())
 params.add((t['parameters'],t['trainable']))
 tele[p].extend([b['device']['used_mib'],z['device']['used_mib']])
 for x in rows:
  if x['warmup']:continue
  groups[p].append(x)
  if s:sessions[p,s].append(x['cuda_ms'] if p=='NET-HOT' else x['host_ms'])
  if p=='COLD':cold.append(dict(case=c,total_ms=e['process_launch_to_first_forward_ms'],**{k:x[k] for k in ('import_setup_ms','construction_ms','verified_load_ms','placement_and_input_ms','presample_overhead_ms','host_ms','cuda_ms')}))
def stats(v):
 z=sorted(v)
 def quant(q):
  i=(len(z)-1)*q;j=int(i)
  return z[j]+(z[min(j+1,len(z)-1)]-z[j])*(i-j)
 return dict(p50=quant(.5),p95=quant(.95))
def summary(p,rows):
 mem={k:max(x[k] for x in rows) for k in ('base_allocated','base_reserved','peak_allocated','peak_reserved','added_allocated','added_reserved')}
 out=dict(count=len(rows),host_ms=stats([x['host_ms'] for x in rows]),memory_bytes_max=mem,nvml_boundary_used_mib=max(map(int,tele[p])))
 if rows[0]['cuda_ms'] is not None:out['cuda_ms']=stats([x['cuda_ms'] for x in rows])
 if p in ('NET-HOT','E2E-WARM'):
  v=[stats(sessions[p,s])['p50'] for s in (1,2)]
  out.update(session_p50_ms=v,session_drift=abs(v[0]-v[1])/(sum(v)/2))
 if 'active_grad_parameters' in rows[0]:out['active_gradient_parameters']=sorted({x['active_grad_parameters'] for x in rows})
 return out
assert len(params)==1
emit(dict(phases={p:summary(p,x) for p,x in groups.items()},cold=cold,parameters=list(params)[0]))
"""


def main():
    qpath = HERE/REQUEST
    require(digest(qpath)==REQUEST_SHA, "local request")
    q = json.loads(qpath.read_bytes())
    m = q["measurement"]
    device = m["measurement_device"]
    launch = TRANSPORT/f"{STEM}_single_execution_started_v2.json"
    install = TRANSPORT/f"{STEM}_install_readonly_audit_v2.json"
    require(digest(launch)=="4b68074381b3ea73c6cc28fda649940e730d918a91ec442a55760cf8169eeb29"
            and digest(install)=="ab2716e4527e55753398fc049b2be25b87f91a718bba31441ebdbfdf4031b12b","local audit chain")
    pid = json.loads(launch.read_bytes())["observation"]["pid"]
    probe = runpy.run_path(str(HERE.parent/"p0_cuda_preparation_v1/readonly_probe.py"))["run_remote"]
    def remote(source, **extra):
        values = dict(HOST=device["host"],ROOT=ROOT,**extra)
        return probe("".join(f"{key}={value!r}\n" for key,value in values.items())+COMMON+source,timeout=40)
    inv = remote(INVENTORY,DONE=COMPLETION_SHA,Q=REQUEST_SHA,PID=pid)
    require(inv["gpu"]==[device["uuid"],device["driver"]] and inv["files"]==291
            and inv["production_updates"]==0 and inv["terminal_rehashes"]==8, "completion scope")
    jobs = []
    for fold in m["fold_order"]:
        for job in planned_jobs(m,fold):
            ck = m["folds"][fold]["checkpoints"][job[1]]
            jobs.append((len(jobs),job,*unit_counts(m,job),ck["optimizer_slots"],ck.get("state_sha256",ck.get("model_state_sha256"))))
    units = []
    counts = Counter()
    for i in range(0,len(jobs),8):
        batch = jobs[i:i+8]
        checked = remote(VERIFY,EXPECT=json.loads(json.dumps(batch)),GPU=device["uuid"])
        require(len(checked)==len(batch),"batch coverage")
        for verified,(idx,job,w,n,*_) in zip(checked,batch,strict=True):
            j,ev,log,warm,timed,steps = verified
            require((j,warm,timed)==(idx,w,n),"unit identity")
            phase = job[2][0]
            counts[phase,"warm"] += warm
            counts[phase,"timed"] += timed
            counts["updates"] += steps
            units.append(dict(index=j,job=job,measurement_sha256=ev,log_sha256=log,warm=warm,timed=timed,updates=steps))
    require(len(units)==144 and counts["updates"]==208 and all(counts[p,k]==n for p,x in m["call_budget_total"].items()
            for k,n in x.items()),"independent totals")
    stats = {}
    for fold in m["fold_order"]:
        for arm in m["scope"]["arms"]:
            result = remote(METRICS,F=fold,A=arm)
            require({p:x["count"] for p,x in result["phases"].items()}==
                    {p:x["timed"] for p,x in m["timing_modes"].items()}, "arm phase totals")
            stats[f"{arm}_{fold}"] = result
    out = TRANSPORT/f"{STEM}_formal_measurement_readonly_audit_v2.json"
    receipt = dict(status="P4_V2_FORMAL_MEASUREMENT_READONLY_AUDIT_PASS",request_sha256=REQUEST_SHA,
                   launch_sha256=digest(launch),install_audit_sha256=digest(install),inventory=inv,
                   units=units,counts=m["call_budget_total"],isolated_optimizer_updates=208,
                   statistics=stats,server_writes=0,
                   memory_definition="Max over official sample rows; NVML used is sampled at phase boundaries.")
    write_exclusive(out,receipt)
    require(json.loads(out.read_bytes())==json.loads(json.dumps(receipt)),"audit readback")
    print(out,digest(out))
    for arm, row in stats.items():
        print(arm,[(p,[round(x.get("cuda_ms" if p=="NET-HOT" else "host_ms")[k],3) for k in ("p50","p95")],
                    round(x["memory_bytes_max"]["peak_allocated"]/2**30,3),
                    round(x["memory_bytes_max"]["peak_reserved"]/2**30,3),
                    round(x.get("session_drift",0)*100,2)) for p,x in row["phases"].items()],
              [round(x["total_ms"],1) for x in row["cold"]])


if __name__ == "__main__":
    main()
