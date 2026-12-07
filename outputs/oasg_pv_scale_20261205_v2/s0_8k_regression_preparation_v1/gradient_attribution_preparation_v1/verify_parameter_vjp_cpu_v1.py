"""Run the frozen entry's VJP against a closed-form two-output CPU fixture."""
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np
import torch

root = Path(__file__).resolve().parent / "parameter_vjp_transport_v1"
path = root / "run_parameter_vjp_once_v1.py"
scope = runpy.run_path(str(path))
request = (root / "parameter_vjp_request_v1.json").read_bytes()
q = json.loads(request)
assert q["counts"] == scope["COUNTS"]
assert q["output"] == scope["OUT"].as_posix()
assert q["stage"] == scope["STAGE"].as_posix()
assert q["coordinate_evidence"] == scope["EVIDENCE"].as_posix()
assert len(q["parameter_names"]) == 4 and len(q["training_case_order"]) == 8
for name, digest in q["payload"].items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest() == digest
params = tuple(torch.tensor(float(i), requires_grad=True) for i in (1, 2, 3, 4))
a,b,c,d = params
outputs = (torch.stack((a+b,c+d)), torch.stack((2*a+c, b+3*d)))
variants = ("old", "fixed_old_index", "candidate")
q_weights = ((2,3),(2,4),(3,4))
p_weights = ((4,5),(4,5),(4,6))
fixture, expected, calls = {}, [], []
for k,(x,y),(z,w) in zip(variants,q_weights,p_weights):
    fixture["Q_pred_"+k+"_gradient"] = np.array([x,y],dtype=np.float32)
    fixture["P_pred_"+k+"_gradient"] = np.array([z,w],dtype=np.float32)
    expected.append((x+2*z,x+w,y+z,y+3*w))
got = scope["replay_vjp"](torch, outputs, params, fixture, lambda: calls.append(1))
assert tuple(tuple(g.item() for g in row) for row in got) == tuple(expected)
assert len(calls)==3 and all(p.grad is None for p in params)
metrics=scope["summarize"](np,*(np.asarray(x) for x in expected))
assert metrics["residual_l2"]==0 and not metrics["fixed_index_pass"]
broken = dict(fixture, Q_pred_old_gradient=np.array([float("nan"),0],dtype=np.float32))
try:
    scope["replay_vjp"](torch, outputs, params, broken, lambda: None)
except ValueError as err:
    assert "cotangent identity" in str(err)
else:
    raise AssertionError("nonfinite saved evidence accepted")
with (root/"cpu_contract_receipt_v1.json").open("x",encoding="utf-8") as f:
    json.dump(dict(status="PASS",torch_version=torch.__version__,device="cpu",vjp_calls=len(calls),
                   analytic_vectors=[list(v) for v in expected],decomposition=metrics,
                   nonfinite_rejected=True,request_sha256=hashlib.sha256(request).hexdigest()),f,indent=2)
print("CPU_VJP_CONTRACT_PASS", hashlib.sha256(request).hexdigest())
