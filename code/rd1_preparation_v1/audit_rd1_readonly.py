"""Independent, read-only terminal audit of the four RD-1 passes."""
import ast
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "oasg_pv_ssm_a3_20261213_v2" / "p0b_preparation_v1"
sys.path.insert(0, str(BASE))
from freeze_p0b_request import remote


def read(n):
    data = (HERE / n).read_bytes()
    return json.loads(data), hashlib.sha256(data).hexdigest()


def audit():
    q, h = read("SSM_A3_RD1_vpnyvv_execution_request_v1.json")
    receipt, lh = read("RD1_single_cuda_launch_receipt_v1.json")
    term, th = read("RD1_cuda_terminal_status_v1.json")
    assert h == receipt["request"] == "d5300cd7b288eb2041a7288c9529290dfade089d4a0d2c93f63395e8b4e973ec"
    assert term["exit"].strip() == "0"
    assert q["order"] == ["A1","A2","B1","B2"]
    core = f"""import hashlib,json,os,socket,stat
assert socket.gethostname()=={q['host']!r} and os.getuid()==1000 and os.stat('/home/jovyan').st_dev=={q['mount_device']}
o={q['output']!r}
def pin(p):
 assert os.path.realpath(p)==p
 with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW),'rb') as f:
  s=os.fstat(f.fileno());assert stat.S_ISREG(s.st_mode)
  g=hashlib.sha256()
  for b in iter(lambda:f.read(4194304),b''):g.update(b)
  t=os.fstat(f.fileno())
  assert (s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns)
 return dict(bytes=s.st_size,sha256=g.hexdigest())
def j(p):
 with open(p) as f:return json.load(f)
"""
    control = remote(core+f"""n=['start.json','completion.json','A_initial.json','B_initial.json','A.log','B.log']
e={receipt['exit']!r}
print('P0B '+json.dumps(dict(exit=open(e).read(),exit_pin=pin(e),launch_log=pin({receipt['log']!r}),pins={{k:pin(o+'/'+k) for k in n}},contents={{k:j(o+'/'+k) for k in n[:4]}},request=pin({q['remote_request_path']!r}),entry=pin({q['entry']['path']!r}),entries=sorted(os.listdir(o)))))
""")
    assert control["exit"].strip() == "0"
    assert control["request"]["sha256"] == h
    assert control["entry"] == {k:q["entry"][k] for k in ("bytes","sha256")}
    assert hashlib.sha256((HERE/"run_rd1_once.py").read_bytes()).hexdigest() == q["entry"]["sha256"]
    tree = ast.parse((HERE/"run_rd1_once.py").read_bytes())
    assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=="step" for n in ast.walk(tree))
    assert 'exact_tree(opt.state_dict(), cp["optimizer"]' in (HERE/"run_rd1_once.py").read_text(encoding="utf-8")
    assert control["contents"]["completion.json"] == dict(status="PASS_COLLECTION",order=q["order"],forward=4,backward=4,updates=0)
    start=control["contents"]["start.json"]
    assert start["request_sha256"]==h and start["gpu"]==q["gpu"] and start["env"]["CUDA_VISIBLE_DEVICES"]==q["gpu"][0]
    assert "CUBLAS_WORKSPACE_CONFIG" not in start["env"]
    assert all(control["contents"][k+"_initial.json"]==q["expected_init"] for k in "AB")
    phases={}
    for name in q["order"]:
        run=remote(core+f"""p=o+'/{name}'
n=['attempt.json','attempt.ready','before.json','forward.json','objective.json','backward.json','observations.json','done.json','raw_gradients.pt']
assert sorted(os.listdir(p))==sorted(n)
print('P0B '+json.dumps(dict(pins={{k:pin(p+'/'+k) for k in n}},contents={{k:j(p+'/'+k) for k in n if k.endswith('.json')}})))
""")
        state=run["contents"]
        obs=state["observations.json"]; grad=obs["gradients"]
        assert all(state["attempt.json"][k]==v for k,v in q["step3"].items())
        assert state["before.json"]==obs["before"]==q["expected_step2"]
        assert state["forward.json"]==state["backward.json"]=={"attempted":1}
        assert state["done.json"]==dict(forward=1,backward=1,updates=0)
        assert state["objective.json"]["finite"] and len(state["objective.json"]["totals"])==5
        assert obs["native_counts"]==dict(chamfer_forward=2,chamfer_backward=2,mst_forward=2,mst_backward=2)
        assert not grad["missing"] and not grad["nonfinite"]
        assert run["pins"]["raw_gradients.pt"]=={k:grad[k] for k in ("bytes","sha256")}
        assert obs["free"]>=2*(1<<30)
        assert obs["after"]["parameters"]==obs["before"]["parameters"] and obs["after"]["grid"]==obs["before"]["grid"]
        phases[name]=run
        print("evidence",name,grad["bytes"],flush=True)
    ns=[phases[n]["contents"]["attempt.json"]["started_monotonic_ns"] for n in q["order"]]
    assert all(x<y for x,y in zip(ns,ns[1:]))
    assert set(control["entries"])==set(q["order"]+["A.log","B.log","A_initial.json","B_initial.json","scratch","start.json","completion.json"])
    comparisons={}
    for one,two in (("A1","A2"),("B1","B2"),("A1","B1"),("A2","B2")):
        comparisons[one+"-"+two]=compare(q,one,two)
        observed=comparisons[one+"-"+two]
        assert observed["tensors"]==1402 and observed["elements"]==103636115
        print("gradients",one,two,observed["different_keys"],observed["max_abs"],observed["global_rel_l2"],flush=True)
    result=dict(status="PASS_READONLY_AUDIT",at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
                request_sha256=h,launch_receipt_sha256=lh,terminal_status_sha256=th,
                control=control,phases=phases,comparisons=comparisons,
                counts=dict(forward=4,backward=4,updates=0,chamfer_forward=8,chamfer_backward=8,
                            mst_forward=8,mst_backward=8,case_exposures=32),
                evidence_scope="new GPU zero-update repeats, FP64 CPU recount of saved raw gradients")
    with (HERE/"RD1_formal_readonly_post_cuda_audit_v1.json").open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


def compare(q, one, two):
    python=q["interpreter"]["path"]
    code=f"""import sys,json,math
sys.path.insert(0,'/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages')
import torch
assert not torch.cuda.is_initialized()
torch.set_num_threads(2)
o={q['output']!r}
a,b=[torch.load(o+'/'+n+'/raw_gradients.pt',map_location='cpu',weights_only=True,mmap=True) for n in ({one!r},{two!r})]
assert a.keys()==b.keys()
d2=r2=0.; different=elems=changed=flips=0
top=[];targets={{}}
for k,x in a.items():
 y=b[k]
 assert x is not None and y is not None and x.shape==y.shape and x.dtype==y.dtype and x.dtype==torch.float32
 assert bool(torch.isfinite(x).all() and torch.isfinite(y).all())
 x,y=x.double(),y.double()
 dx=y-x
 absmax,idx=dx.abs().reshape(-1).max(0)
 n=float(dx.square().sum()); den=float(x.square().sum())
 d2+=n;r2+=den
 z=int((dx!=0).sum());sgn=int(((x*y)<0).sum())
 elems+=x.numel();changed+=z;flips+=sgn;different+=int(z!=0)
 row=dict(key=k,max_abs=float(absmax),rel_l2=math.sqrt(n)/max(math.sqrt(den),1e-8),diff_l2=math.sqrt(n),ref_l2=math.sqrt(den),changed=z,sign_flips=sgn,index=int(idx),first=float(x.reshape(-1)[idx]),second=float(y.reshape(-1)[idx]))
 if z:top.append(row)
 if k.startswith('@') or k in ('base_model.grouper.layer4.1.bias','base_model.input_proj.0.bias'):targets[k]=row
assert len(targets)==4 and not torch.cuda.is_initialized()
print(json.dumps(dict(tensors=len(a),elements=elems,different_keys=different,changed_elements=changed,sign_flips=flips,max_abs=max([r['max_abs'] for r in top],default=0),global_abs_l2=math.sqrt(d2),global_rel_l2=math.sqrt(d2)/max(math.sqrt(r2),1e-8),top_absolute=sorted(top,key=lambda r:(-r['max_abs'],r['key']))[:5],top_relative=sorted(top,key=lambda r:(-r['rel_l2'],r['key']))[:5],targets=targets),allow_nan=False))
"""
    return remote(f"""import subprocess,json,os,socket
assert socket.gethostname()=={q['host']!r}
code={code!r}
env=dict(os.environ,CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='2')
result=subprocess.check_output([{python!r},'-I','-S','-B','-c',code],env=env,text=True,timeout=35)
print('P0B '+json.dumps(json.loads(result)))
""")


if __name__=="__main__":
    audit()
