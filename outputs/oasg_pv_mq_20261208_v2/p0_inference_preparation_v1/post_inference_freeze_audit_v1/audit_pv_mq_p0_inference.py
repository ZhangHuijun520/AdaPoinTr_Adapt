"""Validate the three saved inference receipts against the original 004 arrays."""
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np

HERE = Path(__file__).resolve().parent
PHASE = HERE.parent
ROOT = HERE.parents[3]
TRANSPORT = PHASE / "transport_way2lg_v1"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    obj = dict(pairs)
    need(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def load(path, pin):
    raw = path.read_bytes()
    need(sha(raw) == pin, f"frozen identity: {path.name}")
    return json.loads(raw, object_pairs_hook=unique)


def digest_string(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def main():
    run_sha = "9c3d7fe8e6600db348bc1d8f7bbacade092a9df2f8acae7d1cab9749a2b43ccc"
    remote_sha = "d15a24c244389b72d4d07eaf937e2f2403e1e88dc180c4b2f83551a6934728f1"
    launch_sha = "7a8b71f187ce006e7c955dd7e604c641e6837596eecf057e920ae516de625ca5"
    install_sha = "702efd6d132acd2498ec98f04769f219331b338652411bb63d1151a82ad2384f"
    q = load(PHASE / "PV_MQ_P0_INFERENCE_request_v1.json", run_sha)
    launch = load(TRANSPORT / "PV_MQ_P0_INFERENCE_single_launch_receipt_v1.json", launch_sha)
    installed = load(TRANSPORT / "PV_MQ_P0_INFERENCE_independent_post_install_audit_v1.json", install_sha)
    completion_path = HERE / "completion.json"
    r = load(completion_path, remote_sha)
    need(completion_path.stat().st_size == 9345
         and launch["remote_completion"] == dict(path=q["output"] + "/completion.json", bytes=9345, sha256=remote_sha)
         and launch["request_sha256"] == installed["request_sha256"] == r["request_sha256"] == run_sha
         and launch["installation_audit_sha256"] == install_sha and launch["hostname"] == q["hostname"],
         "execution chain and remotely measured completion")
    counts = dict(inference_forward=3, loss=0, backward=0, optimizer_step=0)
    order = ["historical_M8_004", "current_M8_004", "current_T8_training_case"]
    need(launch["attempts_started"] == 1 and launch["remote_exit_code"] == 0
         and not launch["automatic_retry"] and not q["automatic_retry"]
         and r["status"] == launch["status"] == "COMPLETE_PENDING_READONLY_AUDIT" and "error" not in r
         and q["counts"] == r["counts"] == launch["counts_reported"] == counts
         and r["calls"] == q["call_order"] == launch["call_order_reported"] == order
         and set(r["phases"]) == set(order), "single attempt, call order and counters")
    limits = q["limits"]
    readiness = r["readiness"]
    gpu = readiness["gpu"]
    need({k:v for k,v in gpu.items() if k != "free_mib"} == q["device"]
         and gpu["uuid"] == launch["gpu_uuid"] == installed["actual_preflight"]["gpu"]["uuid"]
         and gpu["free_mib"] >= limits["min_gpu_free_mib"]
         and readiness["host_available_bytes"] >= limits["min_host_available_bytes"]
         and readiness["verified_asset_rows"] == 55, "device and resource identity")
    need(0 < r["wall_seconds"] == launch["worker_wall_seconds"] <= limits["wall_s"]
         and r["output_bytes_before_completion"] == 0 and completion_path.stat().st_size <= limits["max_output_bytes"],
         "wall and output budget")
    need(r["rng"] == {"rng_restored": True}, "outer RNG restoration")

    p0 = PHASE.parent / "p0_cuda_preparation_v1/post_cuda_freeze_audit_v1"
    train_audit = load(p0 / "PV_MQ_P0_CUDA_formal_freeze_audit_v1.json", q["p0_formal_audit_sha256"])
    t8_state = train_audit["arms"]["T8"]["persistent_state_sha256"]
    historical = ROOT / "outputs/oasg_pv_scale_20261205_v2/s0_8k_regression_preparation_v1/formal_freeze_audit_v1"
    s0 = load(historical / "S0_formal_readonly_audit_receipt_v1.json", q["historical_8k_audit"])
    old_run = load(historical / "completion.json", s0["completion_sha256"])
    case = q["historical_input"]["case_id"]
    source = historical / f"{case}_trace.npz"
    need(sha(source.read_bytes()) == s0["traces"][case]["sha256"] == q["historical_trace_sha256"]
         and q["historical_checkpoint_model_state_sha256"] == old_run["state_before"], "historical trace chain")
    with np.load(source, allow_pickle=False) as trace:
        rows = {k: np.ascontiguousarray(trace[k]) for k in trace.files}
    need(len(rows) == 16 and all(np.isfinite(x).all() for x in rows.values()), "16 finite archived fields")
    need(np.array_equal(rows["anchors"] + rows["delta"], rows["coarse"])
         and np.array_equal((rows["coarse"][:, :, None] + rows["relative"]).reshape(1, 8192, 3), rows["dense"])
         and np.array_equal(np.take_along_axis(rows["query_order"], rows["inverse_query_order"], axis=1),
                            np.arange(256)[None, :]), "archived geometry and row ordering")
    replayed = {k: sha(x.tobytes()) for k, x in rows.items()}
    a, b, t = (r["phases"][k] for k in order)
    need(replayed == q["historical_trace_field_sha256"] == a["trace_sha256"] == b["trace_sha256"],
         "independent historical/old/new 16-field match")
    need(set(t["trace_sha256"]) == set(replayed) and all(digest_string(v) for v in t["trace_sha256"].values()), "T8 trace ledger")
    computed_matches = {k: b["trace_sha256"][k] == value for k, value in replayed.items()}
    need(computed_matches == r["frozen_position_trace_match"] and all(computed_matches.values()),
         "historical match receipt")
    comparison = r["same_card_comparison"]
    need(set(comparison) == set(rows), "same-card comparison fields")
    for k, row in comparison.items():
        need(row["passed"] is True and row["bitwise"] is True
             and row["max_abs_normalized"] == (0.0 if np.issubdtype(rows[k].dtype, np.floating) else None),
             f"same-card comparison: {k}")
    need(launch["same_card_trace_reported"] == dict(fields=16, bitwise=16, passed=16, max_abs_normalized=0.0),
         "launch summary comparison")
    phase_results = {}
    for name, phase, expected in zip(order, (a,b,t), (old_run["state_before"], old_run["state_before"], t8_state)):
        event = ("aten::_scaled_dot_product_efficient_attention" if name == order[2] else "MambaInnerFn")
        need(phase["persistent_state_before"] == phase["persistent_state_after"] == expected
             and phase["rng"] == {"rng_restored": True} and phase["gradients_absent"] is True,
             f"state, gradient and RNG: {name}")
        need(event in phase["dispatch"] and all("backward" not in item.lower() for item in phase["dispatch"]),
             f"inference dispatch: {name}")
        need(0 < phase["reserved_bytes"] <= limits["peak_reserved_bytes"]
             and 0 < phase["peak_host_rss_bytes"] <= limits["max_rss_bytes"], f"peak budgets: {name}")
        phase_results[name] = dict(persistent_state_sha256=expected, rng_restored=True, gradients_absent=True,
                                   dispatch=phase["dispatch"],reserved_mib=phase["reserved_bytes"]/2**20,
                                   host_rss_gib=phase["peak_host_rss_bytes"]/2**30,trace_fields=16)
    audit = dict(status="P0_INFERENCE_READONLY_FREEZE_AUDIT_PASS", request_sha256=run_sha,
                 launch_receipt_sha256=launch_sha, post_install_audit_sha256=install_sha,
                 output_inventory={"files":["completion.json"],"scratch_directories":["cache","hf","mpl","tmp","triton"]},
                 completion=dict(independent_remote_sha256=remote_sha,local_sha256=remote_sha,bytes=9345),
                 counts=counts, call_order=order, historical_trace_sha256=q["historical_trace_sha256"],
                 recomputed_trace_hashes=replayed, both_m8_match_historical=16, same_card_max_abs=0.0,
                 phase_results=phase_results, outer_rng_restored=True, wall_seconds=r["wall_seconds"],
                 evidence_limits=["T8 has separate case and weights; digest schema and recorded internal checks are auditable but its raw tensors were not retained",
                                  "RNG restoration uses recorded checks; raw RNG states were not retained",
                                  "Single profiled inference per phase does not establish head-to-head resource value or AdamW requirements"],
                 new_forward_calls=0, server_writes=0)
    target = HERE / "PV_MQ_P0_INFERENCE_formal_freeze_audit_v1.json"
    with target.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(audit,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")
    print(audit["status"], sha(target.read_bytes()))


if __name__ == "__main__":
    main()
