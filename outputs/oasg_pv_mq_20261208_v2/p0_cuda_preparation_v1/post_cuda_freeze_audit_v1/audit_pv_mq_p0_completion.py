"""Independently evaluate the frozen zero-update run from its available evidence."""
import hashlib
import json
import math
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
TRANSPORT = STAGE / "transport_way2lg_v1"
ROOT = HERE.parents[3]
GIB = 2**30


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def unambiguous(pairs):
    result = dict(pairs)
    need(len(result) == len(pairs), "duplicate JSON key")
    return result


def load(path, expected):
    raw = path.read_bytes()
    need(sha(raw) == expected, f"identity: {path.name}")
    return json.loads(raw, object_pairs_hook=unambiguous)


def hex64(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def main():
    remote_sha = "6d4a482935e76aad98802c0fbf469c5505d64fca6c9ba6325806384b5c60804f"
    remote_bytes = 59621
    request_sha = "1699c454a3d1dc33128a1cc1f5ff496933365bc9ef249c37ce2dcd1096180562"
    launch_sha = "f2892926fa246865ef8c4d42224a6c4b811ae78f3245b84b3dffaf95a75c1bb6"
    audit_sha = "65c19666c840ad32c2baa8dc23d19ebd19908d5831555f280476ff9840975c6f"
    q = load(STAGE / "PV_MQ_P0_CUDA_request_v1.json", request_sha)
    launch = load(TRANSPORT / "PV_MQ_P0_CUDA_single_launch_receipt_v1.json", launch_sha)
    install = load(TRANSPORT / "PV_MQ_P0_CUDA_independent_post_install_audit_v1.json", audit_sha)
    auth = load(TRANSPORT / "PV_MQ_P0_CUDA_authorization_binding_v1.json", launch["authorization_binding_sha256"])
    final = load(HERE / "completion.json", remote_sha)
    need((HERE / "completion.json").stat().st_size == remote_bytes
         and launch["remote_completion"] == dict(path=q["output"] + "/completion.json",
                                                  bytes=remote_bytes, sha256=remote_sha), "completion size/path")
    need(auth["request_sha256"] == install["request_sha256"] == launch["request_sha256"]
         == final["request_sha256"] == request_sha and launch["post_install_audit_sha256"] == audit_sha
         and q["hostname"] == launch["hostname"] == install["hostname"] == auth["hostname"],
         "authorization, installation, worker identity")
    need(final["status"] == launch["status"] == "COMPLETE_PENDING_READONLY_AUDIT"
         and launch["remote_exit_code"] == 0 and launch["attempts_started"] == 1
         and "error" not in final and not q["automatic_retry"], "one successful recorded attempt")
    counts = dict(forward=2, loss=2, backward=2, optimizer_step=0)
    need(auth["counts"] == q["counts"] == final["counts"] == launch["counts_reported"] == counts, "counts")
    need(set(final["arms"]) == set(q["arms"]) == {"M8", "T8"}, "arms")
    rows = q["batch"]["cases"]
    cases = [r["case_id"] for r in rows]
    need(len(set(cases)) == 8 and final["ordered_cases"] == cases
         and not set(q["batch"]["sealed_cases"]).intersection(cases)
         and not set(q["batch"]["sealed_sources"]).intersection(f"train:{s.split('__')[1]}" for s in cases),
         "fixed-case order, identity and exclusion")

    j0 = load(STAGE.parent / "j0_readonly_v1/PV_MQ_J0_asset_manifest_v1.json",
              "b84600f4c1488b9a67dc60e0f4e9b38e99ab57c35e5f43f47f40f966a8a219b9")
    initializer = Path(j0["oasg_head_initializer"]["path"]).read_bytes()
    build = final["construction"]
    need(build["run_identity"] == dict(variant="A", fold="D", seed=q["main_seed"])
         and build["artificial_fixture"] is False
         and build["initializer_sha256"] == sha(initializer) == j0["oasg_head_initializer"]["sha256"]
         and hex64(build["shared_initial_state_SHA256"]) and hex64(build["historical_B_initial_state_SHA256"]),
         "native initial construction")
    common = final["common_initial_state"]
    prefixes = [f"base_model.encoder.blocks.blocks.{i}.attn.mixer." for i in range(6)]
    prefixes += [f"base_model.decoder.blocks.{i}.{kind}." for i in range(8) for kind in ("self_ssm", "cond_ssm")]
    need(len(prefixes) == len(set(prefixes)) == 22 and len(common) == 218, "common-state coverage")
    for name, tensor in common.items():
        width = {"torch.float32": 4, "torch.int64": 8}.get(tensor["dtype"])
        need(width is not None and all(type(d) is int and d > 0 for d in tensor["shape"])
             and tensor["bytes"] == width * math.prod(tensor["shape"]) and hex64(tensor["sha256"])
             and not any(name.startswith(p) for p in prefixes), f"common state entry: {name}")
    need(all("increase_dim.1." + name in common for name in ("running_mean", "running_var", "num_batches_tracked")),
         "BatchNorm state coverage")
    cursor = 0
    for i in (0, 2, 4):
        for kind in ("weight", "bias"):
            tensor = common[f"base_model.coarse_pred.{i}.{kind}"]
            end = cursor + tensor["bytes"]
            need(sha(initializer[cursor:end]) == tensor["sha256"], "OASG head initial bytes")
            cursor = end
    need(cursor == len(initializer), "initializer exhaustive consumption")
    common_digest = sha(json.dumps(common, sort_keys=True, separators=(",", ":")).encode())

    readiness, limits = final["readiness"], q["limits"]
    gpu = readiness["gpu"]
    need({k: v for k, v in gpu.items() if k != "free_mib"} == q["device"]
         and gpu["uuid"] == launch["gpu_uuid"] == auth["gpu_uuid"]
         and launch["start_gpu_free_mib"] == gpu["free_mib"] >= limits["min_gpu_free_mib"]
         and readiness["host_available_bytes"] >= limits["min_host_available_bytes"]
         and readiness["asset_count"] == launch["startup_reuse_binding_count"] == 63, "startup resource identity")
    need(0 < final["wall_seconds"] == launch["worker_wall_seconds"] <= limits["wall_s"]
         and 0 <= final["output_bytes_before_completion"] + remote_bytes <= limits["max_output_bytes"], "wall/output")
    need(final["rng"] == {"rng_restored": True}, "outer RNG restoration")
    backend = final["backend"]
    need(backend["versions"] == ["2.4.1+cu118", "2.2.6", "1.0.27", "11.8"]
         and backend["mamba_version"] == "2.3.1" and backend["cuda_initialized"] is False
         and backend["chamfer"] == "original directional Chamfer on CUDA via torch.cdist", "backend import identity")

    core_gradients = {"base_model.grouper.layer1.0.weight", "base_model.coarse_pred.4.weight",
                      "decode_head.layer.fc2.weight"}
    arms = {}
    for arm, projection, event, backward in (
        ("M8", "in_proj.weight", "MambaInnerFn", "MambaInnerFnBackward"),
        ("T8", "qkv.weight", "aten::_scaled_dot_product_efficient_attention",
         "aten::_scaled_dot_product_efficient_attention_backward"),
    ):
        row = final["arms"][arm]
        r_old = launch["arms_reported"][arm]
        gradients, memory, restoration = row["gradients"], row["resources"], row["restoration"]
        l2 = gradients["key_l2"]
        need(set(l2) == core_gradients | {p + projection for p in prefixes}
             and all(math.isfinite(v) and v > 0 for v in l2.values())
             and 25 <= gradients["non_none"] <= gradients["active_parameters"] <= build["total_parameters"],
             f"critical gradients: {arm}")
        need(row["grads_cleared"] is r_old["grads_cleared"] is True
             and row["rng"] == {"rng_restored": True}
             and restoration["bn_modules"] == 1
             and restoration["flags_restored"] is restoration["bn_tracking_restored"] is True
             and hex64(restoration["state_before"]) and restoration["state_before"] == restoration["state_after"],
             f"persistent state, BN and RNG: {arm}")
        need({event, backward, "aten::cdist"} <= set(row["dispatch"])
             and r_old["dispatch"] == event and row["loss"] == r_old["loss"] and math.isfinite(row["loss"])
             and row["loss"] > 0, f"training dispatch and original loss: {arm}")
        allocated, reserved = memory["peak_allocated_bytes"], memory["peak_reserved_bytes"]
        need(0 < memory["baseline_allocated_bytes"] <= allocated <= reserved <= limits["peak_reserved_bytes"]
             and memory["peak_host_rss_bytes"] <= limits["max_rss_bytes"]
             and allocated == r_old["peak_allocated_bytes"] and reserved == r_old["peak_reserved_bytes"],
             f"resources: {arm}")
        arms[arm] = dict(loss=row["loss"], checked_key_gradients=len(l2), min_key_l2=min(l2.values()),
                         max_key_l2=max(l2.values()), non_none=gradients["non_none"],
                         active_parameters=gradients["active_parameters"], persistent_state_sha256=restoration["state_after"],
                         capture=memory, baseline_allocated_gib=memory["baseline_allocated_bytes"]/GIB,
                         peak_allocated_gib=allocated/GIB, peak_reserved_gib=reserved/GIB,
                         peak_host_rss_gib=memory["peak_host_rss_bytes"]/GIB, observed_dispatch=event)

    history = ROOT / "outputs/oasg_pv_scale_20261205_v2/s0_8k_regression_preparation_v1/formal_freeze_audit_v1/S0_formal_readonly_audit_receipt_v1.json"
    h = load(history, q["historical_8k_audit"])
    need(h["audit_status"] == "PASS" and "train__004__bilateral" in h["traces"], "historical trace chain")
    result = dict(status="P0_CUDA_ZERO_UPDATE_EXECUTED_SCOPE_AUDIT_PASS",
                  request_sha256=request_sha, launch_sha256=launch_sha, install_audit_sha256=audit_sha,
                  completion=dict(remote_path=q["output"] + "/completion.json", bytes=remote_bytes,
                                  independent_remote_sha256=remote_sha, local_sha256=remote_sha,
                                  remote_inventory_files=["completion.json"], observed_launch_pid_absent=True),
                  counts=counts, ordered_cases=cases, startup_preflight=readiness, arms=arms,
                  wall_seconds=final["wall_seconds"], common_keys=len(common), common_ledger_sha256=common_digest,
                  independently_recomputed_oasg_init_tensors=6, historical_8k_audit_sha256=q["historical_8k_audit"],
                  evidence_limits=["L2 summaries and finite-check outcome are recorded; raw gradient vectors are absent",
                                   "Per-arm state identities are recorded digests; no raw trained state was written",
                                   "Dispatch was collected in training mode; fresh inference dispatch and new/old M8 weight replay were not covered by this request",
                                   "AdamW step and state allocation require a separately authorized run"],
                  new_forwards=0, new_backward=0, new_optimizer_steps=0, server_writes=0)
    target = HERE / "PV_MQ_P0_CUDA_formal_freeze_audit_v1.json"
    with target.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, sort_keys=True, allow_nan=False)
        f.write("\n")
    print(result["status"], sha(target.read_bytes()))
    print(json.dumps({"common": common_digest, "arms": arms}, ensure_ascii=False))


if __name__ == "__main__":
    main()
