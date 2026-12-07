"""Independently verify the frozen VJP outputs with CPU NumPy."""
import hashlib
import json
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parent
base = root.parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
load = lambda p: json.loads(p.read_bytes())
remote = load(root / "remote_sha256.json")
request = base / "parameter_vjp_transport_v1/parameter_vjp_request_v1.json"
completion_file = root / "completion.json"
arrays = root / "parameter_gradients.npz"
coordinates = base / "formal_attribution_audit_v1/coordinate_evidence.npz"
prior = base.parent / "formal_freeze_audit_v1/completion.json"
q,c = load(request),load(completion_file)
assert sha(request)==c["request_sha256"]==remote["request"]
assert sha(completion_file)==remote["completion"]
assert sha(arrays)==c["artifact_sha256"]==remote["gradients"]
assert sha(coordinates)==q["coordinate_evidence_sha256"]==remote["coordinates"]
assert sha(prior)==q["previous_completion_sha256"]
original=load(prior)
assert c["error"] is None and c["status"]=="COMPLETE_PENDING_READONLY_PARAMETER_ATTRIBUTION"
assert c["calls"]==q["counts"]=={"training_forward":1,"parameter_vjp":3,"optimizer_step":0}
assert c["coordinate_replay_bitwise"] and c["rng"]["rng_restored"]
assert c["zero_update"]["flags_restored"] and c["zero_update"]["bn_tracking_restored"]
assert c["state_before"]==c["state_after"]==original["state_before"]==c["zero_update"]["state_before"]==c["zero_update"]["state_after"]
assert c["resources"]["output_bytes"]==arrays.stat().st_size<=q["limits"]["max_output_bytes"]
assert c["resources"]["elapsed_s"]<q["limits"]["wall_s"]
assert c["resources"]["reserved_gpu_mib"]<=q["limits"]["peak_reserved_mib"]
assert list(c["groups"])==q["parameter_names"]==original["parameter_names"]

result={}
variants=("historical","fixed_old_index","candidate")
expected_shapes=((32,16,1,1),(3,384),(1536,384),(96,512))
with np.load(arrays,allow_pickle=False) as f:
    assert set(f.files)=={f"p{i}_{v}" for i in range(4) for v in variants} and len(f.files)==12
    for i,name in enumerate(q["parameter_names"]):
        raw=[f[f"p{i}_{v}"] for v in variants]
        assert all(g.shape==expected_shapes[i] and g.dtype==np.float32 and np.isfinite(g).all() for g in raw), (name,[g.shape for g in raw])
        a,b,d=(g.astype(np.float64) for g in raw)
        calc=lambda g:float(np.sqrt(np.sum(g*g,dtype=np.float64)))
        baseline=calc(a)
        assert baseline>0
        numeric,matching,total=b-a,d-b,d-a
        maxabs=lambda g:float(np.max(np.abs(g)))
        r=dict(historical_l2=baseline,numeric_relative_l2=calc(numeric)/baseline,
               matching_relative_l2=calc(matching)/baseline,candidate_relative_l2=calc(total)/baseline,
               candidate_max_abs=maxabs(total),numeric_max_abs=maxabs(numeric),
               residual_l2=calc(total-numeric-matching),dot=float(np.sum(numeric*matching)))
        this=c["groups"][name]
        for key,val in r.items():
            np.testing.assert_allclose(val,this[key],rtol=1e-11,atol=1e-20)
        orig=original["loss"]["gradients"][name]
        fixed_pass=bool(r["numeric_relative_l2"]<=.001 and r["numeric_max_abs"]<=1e-4)
        candidate_pass=bool(r["candidate_relative_l2"]<=.001 and r["candidate_max_abs"]<=1e-4)
        assert fixed_pass==this["fixed_index_pass"]
        assert this["prior_relative_l2"]==orig["relative_l2"] and orig["relative_l2"]>.001
        assert ((not candidate_pass) and r["candidate_max_abs"]<=1e-4)==this["prior_directional_gate_reproduced"]
        r.update(shape=list(raw[0].shape),fixed_index_pass=fixed_pass,candidate_pass=candidate_pass,
                 prior_relative_l2=orig["relative_l2"],prior_difference=r["candidate_relative_l2"]-orig["relative_l2"],
                 matching_over_numeric_l2=calc(matching)/calc(numeric))
        result[name]=r
assert sum(g["fixed_index_pass"] for g in result.values())==2
assert not any(g["candidate_pass"] for g in result.values())
receipt=dict(status="PASS_INDEPENDENT_PARAMETER_VJP_AUDIT",hashes=remote,calls=c["calls"],
             state_sha256=c["state_after"],rng_restored_reported=True,
             coordinate_replay_bitwise_reported=True,resources=c["resources"],groups=result,
             prior_relative_gate=.001,prior_absolute_gate=1e-4,
             candidate_operator_status="NOT_ADMITTED",fixed_index_groups_passed=2)
with (root/"formal_audit_receipt_v1.json").open("x",encoding="utf-8") as o:
    json.dump(receipt,o,indent=2,allow_nan=False)
    o.write("\n")
print(json.dumps(result))
