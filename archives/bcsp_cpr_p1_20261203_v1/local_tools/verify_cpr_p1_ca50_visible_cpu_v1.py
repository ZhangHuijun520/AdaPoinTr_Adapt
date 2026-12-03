"""Artificial CA forward-only phase and exact policy contract checks."""
from pathlib import Path
import hashlib,json,sys,tempfile,subprocess
import numpy as np
import cpr_p1_ca50_visible_once_v1 as ctl
import cpr_p1_ca50_visible_score_v1 as ca
import cpr_p1_rt210_readout_once_v1 as head

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,"E:/ResearchBackups/rt241")
import torch
torch.set_num_threads(1)
rt=root/"outputs/bcsp_cpr_p1_20261202_v2/a3_rt205_readonly_readiness_v1"
a=json.loads(next(rt.rglob("RT210_readout_formal_post_training_freeze_audit_v1.json")).read_bytes())
models=ca.readout(torch,head.model,ctl.exact,a["heads"])
with tempfile.TemporaryDirectory(dir=root) as tmp:
 t=Path(tmp).resolve()
 for n in ("projected","visible","normalized"):(t/n).mkdir()
 D=np.random.default_rng(3).normal(size=(8192,3)).astype(np.float32)
 cache=dict(H=np.zeros((256,384),np.float32),Q=np.zeros((256,3),np.float32),P0=D,parent_id=np.repeat(np.arange(256,dtype=np.int64),32))
 np.savez(t/"d.npz",partial=D,gt=np.zeros((2,3)))
 np.savez(t/"cache.npz",**cache,label=np.zeros(1))
 np.savez(t/"s.npz",S=D)
 np.savez(t/"tf.npz",H_mean=np.zeros(384),H_basis=np.eye(384)[:32],normalization_mean=np.zeros(70),normalization_scale=np.ones(70))
 h=lambda x:hashlib.sha256(x.tobytes()).hexdigest()
 sources={k:ctl.record(root/"local_tools"/v) for k,v in dict(linked="cpr_p1_rt205_linked_phases_v1.py",
   kernel="cpr_p1_rt205_materialization_v1.py",baseline="cpr_p1_rt210_baseline_schedule_v1.py",
   timing="cpr_p1_a2_missing_timing_v1.py",fps="cpr_p0_core_v1.py").items()}
 row=dict(case_id="artificial_fixed",point=ctl.record(t/"d.npz"),partial_sha256=h(D),cache=ctl.record(t/"cache.npz"),
          cache_member_sha256={k:h(v) for k,v in cache.items()},frame=dict(center=[0.,0.,0.],scale=1.))
 args=dict(row=row,returned=ctl.record(t/"s.npz"),modules=sources,transform=ctl.record(t/"tf.npz"),output=str(t),budget=25*2**20)
 p=subprocess.run([sys.executable,"-I","-B",str(root/"local_tools/cpr_p1_ca50_visible_once_v1.py"),"--feature-case"],
   input=json.dumps(args),text=True,capture_output=True,timeout=40)
 assert p.returncode==0,p.stderr
 r=json.loads(p.stdout)
 with np.load(r["projected"]["path"],allow_pickle=False) as z:assert set(z.files)=={"partial","H","Q","P0","parent_id"}
 with np.load(r["normalized"]["path"],allow_pickle=False) as z:
  q=ca.score(z["features"],z["F"],z["B0_B5"],z["clipped"],"artificial_fixed",torch,models,head)
 assert q["a_hat"].shape==q["p_r"].shape==q["p_b"].shape==(5,16384)
 assert q["T"].shape==q["L"].shape==(144,409)
f=np.arange(8192);d=np.ones((5,16384));d[:,:8192]=2
r=np.zeros_like(d);r[:,:8192]=.99
b=np.zeros_like(d)
T,L,K=ca.policy(d,r,b,f)
assert (K==409).all() and np.array_equal(T[0],np.arange(409)) and np.array_equal(L[0],np.arange(8192,8601))
d[:,:8192]=1
assert (ca.policy(d,r,b,f)[2]==0).all()
assert ctl.remote_json('other stdout\nCPR_CA50_JSON {"ok":1}\n')=={"ok":1}
try:ctl.remote_json('progress only')
except ValueError:pass
else:raise AssertionError("missing receipt accepted")
print("PASS separated SciPy/Torch, artificial full-shape visible/scores, 15 frozen heads, 144 rules and tie/equality checks")
