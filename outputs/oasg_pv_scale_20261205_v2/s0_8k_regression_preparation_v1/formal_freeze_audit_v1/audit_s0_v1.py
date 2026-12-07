"""Offline audit of saved S0 results, without running the model or importing torch."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REQUEST_SHA = "11e2519da1a8ca353b2694b76b18bc47ddc382879ef35dfa209f69284c66c8ce"
COMPLETION_SHA = "e59bc67dc1c7559052db275e264e790381af0e980aba9d0e04e3745db84c73e9"
TRACE_REMOTE_SHA = {
    "train__004__bilateral": "43a90094cfd460f960b719b959203802756dab78bcfd947dbb5309dba914c231",
    "train__000__bilateral": "26e36b3609379db01d1c4f566850299ab2c190eb11ddac316d2c678b81d2bff8",
    "train__001__bilateral": "445c4a5b0b62b2b4ddc17ef7a17b6c6d59216710aae6d12392f5f1d6f4ed8cd1",
}
REMOTE_LOG_SHA = "f1792a448fea5d31ae9092200eb471db670752966e99c5209474fd9b946aa295"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path, expected=None):
    data = path.read_bytes()
    assert expected is None or sha(data) == expected, path
    return json.loads(data)


def audit_knn(q, pts, ids):
    assert ids.shape == (256, 8) and ids.dtype.kind == "i"
    assert np.all((0 <= ids) & (ids < len(pts))) and (np.diff(np.sort(ids, axis=1), axis=1) > 0).all()
    squared = ((q.astype(np.float64)[:, None] - pts.astype(np.float64)[None]) ** 2).sum(axis=-1)
    selected = np.take_along_axis(squared, ids, axis=1)
    exact = np.partition(squared, 7, axis=1)[:, :8]
    excess = float(np.max(np.abs(np.sort(selected, axis=1) - np.sort(exact, axis=1))))
    assert excess <= 1e-6
    return {"max_sorted_squared_distance_error_vs_float64": excess, "unique_neighbours_per_query": 8}


def audit_trace(p, xyz):
    float_shapes = {"memory": (1, 256, 384), "anchors": (1, 256, 3), "coarse": (1, 256, 3),
                    "delta": (1, 256, 3), "decoder": (1, 256, 384), "fc_input": (1, 256, 384),
                    "relative": (1, 256, 32, 3), "dense": (1, 8192, 3)}
    ints = ("fps512", "fps256", "fps256_input_rows", "query_order", "inverse_query_order",
            "memory_order", "self_knn", "cross_knn")
    assert set(p) == set(float_shapes) | set(ints)
    assert all(p[k].shape == shape and p[k].dtype == np.float32 and np.isfinite(p[k]).all()
               for k, shape in float_shapes.items())
    assert all(p[k].dtype.kind == "i" and p[k].shape[0] == 1 for k in ints)
    for key, n, limit in (("fps512", 512, 8192), ("fps256", 256, 512), ("fps256_input_rows", 256, 8192)):
        idx = p[key][0]
        assert idx.shape == (n,) and len(np.unique(idx)) == n and np.all((0 <= idx) & (idx < limit))
    composed = p["fps512"][0, p["fps256"][0]]
    assert np.array_equal(composed, p["fps256_input_rows"][0])
    anchors, coarse = p["anchors"][0], p["coarse"][0]
    assert np.array_equal(xyz[composed], anchors) and np.array_equal(anchors + p["delta"][0], coarse)
    for name, coordinate in (("query_order", coarse), ("memory_order", anchors)):
        lex = np.lexsort((coordinate[:, 2], coordinate[:, 1], coordinate[:, 0]))
        assert np.array_equal(lex, p[name][0])
    assert np.array_equal(np.argsort(p["query_order"][0]), p["inverse_query_order"][0])
    child = (coarse[:, None, :] + p["relative"][0]).reshape(8192, 3)
    assert np.array_equal(child, p["dense"][0])
    return {"fields": len(p), "two_fps_index_composition_pass": True, "pos_lexicographic_order_pass": True,
            "oasg_and_fc_identity_pass": True, "self_knn": audit_knn(coarse, coarse, p["self_knn"][0]),
            "cross_knn": audit_knn(coarse, anchors, p["cross_knn"][0])}


def main():
    request = load(ROOT / "pending_execution_v1/request.json", REQUEST_SHA)
    completion = load(HERE / "completion.json", COMPLETION_SHA)
    scope = load(ROOT.parent / "g0_s0_preparation_v1/PV_SCALE_S0_no_HO_batch_freeze_v1.json")
    rows = {row["case_id"]: row for row in scope["historical_8K_replay"]}
    assert completion["request_sha256"] == REQUEST_SHA and completion["error"] is None
    assert request["call_budget"] == completion["calls"] and list(completion["replay"]) == list(rows)
    assert completion["parameter_names"] == request["gradient_parameters"]
    before = completion["state_before"]
    assert before == completion["state_after"] == completion["zero_update"]["state_before"] == completion["zero_update"]["state_after"]
    assert completion["zero_update"]["flags_restored"] and completion["zero_update"]["bn_tracking_restored"]
    assert completion["rng"]["rng_restored"]
    resources = completion["resources"]
    assert resources["peak_reserved_mib"] <= request["limits"]["peak_torch_reserved_mib"]
    assert resources["elapsed_s"] <= request["limits"]["wall_s"]
    traces = {}
    for cid, case in completion["replay"].items():
        data = (HERE / (cid + "_trace.npz")).read_bytes()
        assert sha(data) == case["trace_sha256"] == TRACE_REMOTE_SHA[cid]
        local = rows[cid]["frozen_8K"]
        assert sha(Path(local["path"]).read_bytes()) == local["sha256"] == request["replay"][cid]["sha256"]
        with np.load(local["path"], allow_pickle=False) as f:
            xyz = f["partial"]
        assert sha(xyz.tobytes()) == request["replay"][cid]["partial_sha256"]
        with np.load(HERE / (cid + "_trace.npz"), allow_pickle=False) as f:
            p = {name: f[name] for name in f.files}
        traces[cid] = {"sha256": sha(data), **audit_trace(p, xyz)}
        if cid == "train__004__bilateral":
            history = ROOT / "pending_execution_v1/s0_004_native_A.npz"
            assert sha(history.read_bytes()) == request["payload"][history.name]
            mapping = dict(S="anchors", delta="delta", coarse="coarse", prediction="dense")
            with np.load(history, allow_pickle=False) as old:
                for key, field in mapping.items():
                    assert old[key].tobytes() == p[field][0].tobytes()
            assert case["geometry_bitwise"] and case["passed_coordinates"]
            traces[cid]["historical_saved_geometry_bitwise"] = True
        else:
            assert case["same_device_unobserved_coarse_dense_bitwise"]
            traces[cid]["uninstrumented_comparison_online_receipt_only"] = True
    loss = completion["loss"]
    absolute = abs(loss["old"] - loss["candidate"])
    relative = absolute / abs(loss["old"])
    assert absolute == loss["absolute"] and math.isclose(relative, loss["relative"], rel_tol=1e-14)
    assert absolute <= 2e-5 and relative <= 1e-4
    gradients = {}
    for name, item in loss["gradients"].items():
        assert math.isfinite(item["max_abs"]) and math.isfinite(item["relative_l2"])
        gradients[name] = {**item, "absolute_pass": item["max_abs"] <= 1e-4,
                           "relative_l2_pass": item["relative_l2"] <= 1e-3}
    assert list(gradients) == request["gradient_parameters"]
    assert all(x["absolute_pass"] and not x["relative_l2_pass"] for x in gradients.values())
    assert not loss["pass"] and completion["status"] == "COMPLETE_GATE_NOT_MET"
    result = dict(audit_status="PASS", scientific_status=completion["status"], request_sha256=REQUEST_SHA,
                  completion_sha256=COMPLETION_SHA, launch_log_remote_sha256=REMOTE_LOG_SHA,
                  calls=completion["calls"], traces=traces, resources=resources,
                  loss_scalar_recomputed=dict(old=loss["old"], candidate=loss["candidate"],
                                              absolute=absolute, relative=relative),
                  gradients_gate_recomputed=gradients, model_state_digest=before, rng_restored_reported=True,
                  parameter_gradient_vectors_saved=False, training_forward_predictions_saved=False,
                  nearest_neighbour_evidence_saved=False, gradient_root_cause="UNRESOLVED")
    with (HERE / "S0_formal_readonly_audit_receipt_v1.json").open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
