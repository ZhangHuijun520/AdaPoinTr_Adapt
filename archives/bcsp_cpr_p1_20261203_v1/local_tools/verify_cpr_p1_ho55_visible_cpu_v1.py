"""Artificial CA forward-only phase and exact policy contract checks."""
from pathlib import Path
import hashlib,json,sys,tempfile,subprocess
import numpy as np
import cpr_p1_ho55_visible_once_v1 as ctl
import cpr_p1_ho55_visible_score_v1 as ca
import cpr_p1_ho55_visible_policy_v1 as ho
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
 p=subprocess.run([sys.executable,"-I","-B",str(root/"local_tools/cpr_p1_ho55_visible_once_v1.py"),"--feature-case"],
   input=json.dumps(args),text=True,capture_output=True,timeout=40)
 assert p.returncode==0,p.stderr
 r=json.loads(p.stdout)
 with np.load(r["projected"]["path"],allow_pickle=False) as z:assert set(z.files)=={"partial","H","Q","P0","parent_id"}
 with np.load(r["normalized"]["path"],allow_pickle=False) as z:
  q=ca.score(z["features"],z["F"],z["B0_B5"],z["clipped"],"artificial_fixed",torch,models,head)
 assert q["a_hat"].shape==q["p_r"].shape==q["p_b"].shape==(5,16384)
 locked=dict(config=51,arm="GD",tau_r=.70,tau_b=.20,tau_i=.05)
 per={"GD":dict(tau_r=.70,tau_b=.20,tau_i=.05)}
 actual=ho.proposals(q,locked,per,ca.policy)
 assert actual["controls_T"].shape==(13,409)
 assert q["a_hat"].shape==(5,16384) and "T" not in q
 ids=np.arange(16384);f=ids[:8192]
 A=np.ones((5,16384),np.float32);A[:,:8192]=2.
 R=np.zeros_like(A);R[:,:8192]=.90
 P=np.zeros_like(A);P[1,0]=.9
 score=dict(F=f,a_hat=A,p_r=R,p_b=P,y_rank=np.minimum(R,1-P),B0_B5=np.zeros((16384,6)))
 pos=ho.proposals(score,locked,per,ca.policy)
 assert int(pos["GD_k"])==409 and pos["GD_T"][0]==1
 assert pos["controls_T"][12,0]==0 and np.array_equal(pos["controls_L"][12],pos["GD_L"])
 assert np.array_equal(pos["controls_T"][0],np.arange(409))
 assert np.array_equal(pos["controls_L"][0],np.arange(8192,8601))
 A[:,:8192]=1.
 zero=ho.proposals(score,locked,per,ca.policy)
 assert int(zero["GD_k"])==0 and (zero["controls_T"]==-1).all() and (zero["controls_L"]==-1).all()
 assert ctl.remote_json('other stdout\nCPR_HO55_JSON {"ok":1}\n')=={"ok":1}
 print("PASS HO synthetic feature and 15 heads, matched 13 controls, no-support shared L, zero/409 endpoint and ties")
