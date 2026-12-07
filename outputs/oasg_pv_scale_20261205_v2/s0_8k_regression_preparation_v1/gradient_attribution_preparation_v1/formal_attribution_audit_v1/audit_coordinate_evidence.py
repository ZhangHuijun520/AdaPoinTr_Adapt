"""Offline independent audit of the saved coordinate attribution."""
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
req = ROOT.parent / "transport_v8ot2r_v3/request_v3.json"
cpath = ROOT / "completion.json"
apath = ROOT / "coordinate_evidence.npz"
q = json.loads(req.read_bytes())
c = json.loads(cpath.read_bytes())
remote = json.loads((ROOT / "remote_sha256.json").read_bytes())
assert sha(req) == remote["request"] == c["request_sha256"]
assert sha(cpath) == remote["completion"]
assert sha(apath) == remote["coordinates"] == c["artifact_sha256"]
assert c["calls"] == q["counts"] and c["case_order"] == q["training_case_order"]
assert c["status"] == "COMPLETE_PENDING_READONLY_ATTRIBUTION" and c["error"] is None
assert c["state_before"] == c["state_after"] == c["zero_update"]["state_before"] == c["zero_update"]["state_after"]
assert c["zero_update"]["flags_restored"] and c["zero_update"]["bn_tracking_restored"] and c["rng"]["rng_restored"]
assert c["resources"]["elapsed_s"] < q["limits"]["wall_s"]
assert c["resources"]["reserved_gpu_mib"] <= q["limits"]["peak_reserved_mib"]
assert c["resources"]["output_bytes"] == apath.stat().st_size <= q["limits"]["max_output_bytes"]
summary = {}
with np.load(apath, allow_pickle=False) as f:
    assert len(f.files) == 47 and len(set(f.files)) == 47
    for label,n in (("Q",256),("P",8192)):
        pred,gt = f[label],f["G"]
        assert pred.shape == (8,n,3) and gt.shape == (8,8192,3)
        assert pred.dtype == gt.dtype == np.float32
        assert np.isfinite(pred).all() and np.isfinite(gt).all()
        matches,gradients = {},{}
        for direction,x,y in (("pred_to_gt",pred,gt),("gt_to_pred",gt,pred)):
            key=f"{label}_{direction}"
            old,new=(f[f"{key}_{k}_index"] for k in ("old","candidate"))
            assert all(i.shape == x.shape[:2] and i.dtype == np.int64 and ((0<=i)&(i<y.shape[1])).all() for i in (old,new))
            changed=old!=new
            result={"changed":int(changed.sum()),"rows":changed.size,"changed_by_case":changed.sum(1).tolist()}
            direct_error=0.
            for name in ("old","candidate"):
                fst,snd,saved=(f[f"{key}_{name}_{k}"] for k in ("d1","d2","gap"))
                assert all(z.shape == old.shape and z.dtype == np.float64 and np.isfinite(z).all() for z in (fst,snd,saved))
                gap=snd-fst
                np.testing.assert_array_equal(saved,gap)
                assert (fst>=0).all() and (gap>=0).all()
                z=gap[changed]
                for suffix,val in (("exact_ties",int((z==0).sum())),("p50",float(np.median(z)) if z.size else None),
                                   ("max",float(z.max()) if z.size else None)):
                    result[f"changed_{name}_gap_{suffix}"]=val
                if name=="candidate":
                    tree=np.stack([cKDTree(b).query(a,k=2)[0] for a,b in zip(x,y)])
                    selected=np.linalg.norm(x.astype(np.float64)-y[np.arange(8)[:,None],new].astype(np.float64),axis=-1)
                    direct_error=float(max(np.abs(tree-np.stack([fst,snd],axis=-1)).max(),np.abs(selected-fst).max()))
                    assert direct_error<=1e-7
            result["candidate_fp64_distance_check_max_abs"]=direct_error
            for k,v in c["diagnostics"][label]["matches"][direction].items():
                assert result[k] == v
            matches[direction]=result
        for endpoint,count in (("pred",n),("gt",8192)):
            a,b,d=(f[f"{label}_{endpoint}_{k}_gradient"] for k in ("old","fixed_old_index","candidate"))
            assert all(x.shape==(8,count,3) and x.dtype==np.float32 and np.isfinite(x).all() for x in (a,b,d))
            a,b,d=(x.astype(np.float64) for x in (a,b,d))
            numeric,matching,total=b-a,d-b,d-a
            norm=lambda x:float(np.sqrt(np.sum(x*x)))
            result=dict(historical_l2=norm(a),same_match_numeric_l2=norm(numeric),match_change_l2=norm(matching),
                        total_delta_l2=norm(total),recombination_residual_l2=norm(total-numeric-matching),
                        dot_numeric_match=float(np.sum(numeric*matching)))
            for k,v in result.items():
                np.testing.assert_allclose(v,c["diagnostics"][label]["gradient_terms"][endpoint][k],rtol=1e-11,atol=1e-20)
            result["matching_over_numeric_l2"]=result["match_change_l2"]/result["same_match_numeric_l2"]
            gradients[endpoint]=result
        summary[label]=dict(matches=matches,gradient_terms=gradients)
prior=json.loads((ROOT.parent.parent/"formal_freeze_audit_v1/completion.json").read_bytes())
totals={k:float(np.float32(c["terms"]["Q"][k])+np.float32(c["terms"]["P"][k])) for k in c["replayed_totals"]}
assert totals==c["replayed_totals"]
assert all(totals[k]==prior["loss"][k] and c["replayed_loss_bitwise_equal_to_prior"][k] for k in ("old","candidate"))
with (ROOT/"formal_audit_receipt_v1.json").open("x",encoding="utf-8") as o:
    json.dump(dict(status="PASS_COORDINATE_ATTRIBUTION",hashes=remote,counts=c["calls"],resources=c["resources"],
                   case_order=c["case_order"],diagnostics=summary,replayed_totals=totals,
                   historical_gap_evidence="recomputed from saved historical nearest/runner-up distances",
                   candidate_gap_evidence="recomputed from saved distances and checked independently against FP64 KD-tree",
                   parameter_gradient_gate="prior failure retained; no parameter VJP attributed",
                   model_state_sha256=c["state_before"],rng_restored_reported=True),o,indent=2,allow_nan=False)
    o.write("\n")
print(json.dumps(summary))
