"""Audit frozen AdamW step records without importing the model or optimizer."""
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE = HERE.parent
TRANSPORT = PHASE / "transport_way2lg_v1"
MIB = 2**20


def need(ok, context):
    if not ok:
        raise ValueError(context)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    result = dict(pairs)
    need(len(result) == len(pairs), "duplicate keys")
    return result


def load(path, pin):
    raw = path.read_bytes()
    need(sha(raw) == pin, f"SHA256: {path.name}")
    return json.loads(raw, object_pairs_hook=unique)


def main():
    request_sha = "904d758d2124028a5a17a37956ad6ca103c5ba9efc28feff7de31e6a69c49406"
    remote_sha = "cb9226157a497f4d135881600b6adac46fdd7188611bea36f1c359c4b2ab882c"
    launch_sha = "08748239c30d414a1af2a14f5175abc736c2468cc8631f2b93986c10dc2b484f"
    install_sha = "6708b27161d26b78f2e41e8a4882c717697f7e93236d3a0f54c0760b90f53d33"
    request = load(PHASE / "PV_MQ_P0_ADAMW_request_v1.json", request_sha)
    launch = load(TRANSPORT / "PV_MQ_P0_ADAMW_single_launch_receipt_v1.json", launch_sha)
    install = load(TRANSPORT / "PV_MQ_P0_ADAMW_independent_post_install_audit_v1.json", install_sha)
    before = PHASE.parent / "p0_cuda_preparation_v1/post_cuda_freeze_audit_v1"
    cuda = load(before / "PV_MQ_P0_CUDA_formal_freeze_audit_v1.json", request["cuda_audit_sha256"])
    final_path = HERE / "completion.json"
    final = load(final_path, remote_sha)
    need(final_path.stat().st_size == 17336 and launch["remote_completion"] ==
         dict(path=request["output"] + "/completion.json", bytes=17336, sha256=remote_sha), "completion identity")
    need(final["request_sha256"] == launch["request_sha256"] == install["request_sha256"] == request_sha
         and launch["installation_audit_sha256"] == install_sha and launch["hostname"] == request["hostname"]
         and launch["remote_exit_code"] == 0 and launch["attempts_started"] == 1
         and final["status"] == launch["status"] == "COMPLETE_PENDING_READONLY_AUDIT"
         and "error" not in final and not launch["automatic_retry"], "one successful attempt")
    installed_entry = request["payload"]["pv_mq_p0_adamw_once.py"]["sha256"]
    need(sha((PHASE / "pv_mq_p0_adamw_once.py").read_bytes()) == installed_entry ==
         "c91b051b18d7b8422f9658c180967882cb0d7c8d893f69dd2a06b78766a0f25c", "remote worker identity")
    cases = [row["case_id"] for row in request["batch"]["cases"]]
    need(final["case_order"] == cases == cuda["ordered_cases"] and len(set(cases)) == 8
         and not set(cases).intersection(request["batch"]["sealed_cases"])
         and not {f"train:{case.split('__')[1]}" for case in cases}.intersection(request["batch"]["sealed_sources"]),
         "fixed authorized batch")
    need(final["rng"] == {"rng_restored": True}, "outer RNG")
    limits, ready = request["limits"], final["readiness"]
    gpu = ready["gpu"]
    need({k: v for k, v in gpu.items() if k != "free_mib"} == request["device"]
         and gpu["uuid"] == launch["gpu_uuid"] and gpu["free_mib"] >= limits["min_gpu_free_mib"]
         and ready["host_available_bytes"] >= limits["min_host_available_bytes"]
         and ready["asset_count"] == launch["startup_preflight"]["asset_count"] == 63,
         "execution time readiness")
    need(0 < final["batch_load_seconds"] <= final["wall_seconds"] == launch["worker_wall_seconds"] <= limits["wall_s"]
         and final["output_bytes_before_completion"] == 0 and 17336 <= limits["max_output_bytes"], "resources")
    need(set(final["arms"]) == set(launch["arms_reported"]) == set(request["arms"]) == {"M8", "T8"}, "arms")
    counts = dict.fromkeys(("forward", "loss", "backward", "clip", "optimizer_step"), 5)
    card_bytes = gpu["total_mib"] * MIB
    limit_bytes = (gpu["total_mib"] * 9 // 10) * MIB
    need(limit_bytes == limits["peak_reserved_bytes"], "frozen physical capacity rule")
    cuda_totals = {s["card_bytes"] for row in final["arms"].values() for s in row["steps"]}
    need(len(cuda_totals) == 1 and 0 < min(cuda_totals) <= card_bytes, "consistent CUDA-reported capacity")
    cuda_card_bytes = min(cuda_totals)
    summaries = {}
    for arm in request["arms"]:
        row, reported = final["arms"][arm], launch["arms_reported"][arm]
        steps = row["steps"]
        need([s["step"] for s in steps] == [1, 2, 3, 4, 5] and row["batch_norm_updates"] == 5
             and row["committed_steps"] == reported["committed_steps"] == 5
             and row["attempted"] == reported["counts"] == request["call_limits_per_arm"] == counts, f"{arm} counts")
        need(row["initial_state_sha256"] == request["initial_state_sha256"][arm] ==
             cuda["arms"][arm]["persistent_state_sha256"] != row["disposable_final_state_sha256"]
             and row["common_ledger_sha256"] == request["common_ledger_sha256"] == cuda["common_ledger_sha256"]
             and row["rng"] == {"rng_restored": True}, f"{arm} state")
        defaults = row["optimizer_defaults"]
        need([defaults[k] for k in ("lr", "betas", "eps", "amsgrad", "foreach", "fused")] ==
             [1e-4, [.9, .999], 1e-8, False, None, None], f"{arm} AdamW defaults")
        active = cuda["arms"][arm]["active_parameters"]
        tensors = cuda["arms"][arm]["non_none"]
        # AdamW creates two FP32 moments per active parameter and one FP32 CPU step scalar per tensor.
        empty = dict(parameter_states=0, scalar_tensors=0, tensor_bytes_by_device={})
        allocated = dict(parameter_states=tensors, scalar_tensors=tensors,
                         tensor_bytes_by_device={"cuda": 8 * active, "cpu": 4 * tensors})
        for i, step in enumerate(steps):
            need(step["optimizer_state_before"] == (empty if i == 0 else allocated)
                 and step["optimizer_state_after"] == allocated, f"{arm} step {i+1} AdamW state")
            need(all(math.isfinite(step[k]) and step[k] > 0 for k in
                     ("wall_seconds", "cuda_event_milliseconds", "reconstruction", "loss", "clip_norm"))
                 and step["denoise"] == 0 and step["loss"] == step["reconstruction"], f"{arm} step {i+1} scalars")
            peak_a, peak_r = step["peak_allocated_bytes"], step["peak_reserved_bytes"]
            base_a, base_r = step["baseline_allocated_bytes"], step["baseline_reserved_bytes"]
            outside = step["non_allocator_bytes_at_step_start"]
            need(0 <= base_a <= base_r <= peak_r and base_a <= peak_a <= peak_r
                 and step["peak_allocated_delta_bytes"] == peak_a - base_a
                 and step["peak_reserved_delta_bytes"] == peak_r - base_r
                 and 0 < step["before_adamw_allocated_bytes"] <= peak_a
                 and 0 < step["after_adamw_allocated_bytes"] <= peak_a
                 and 0 < step["host_peak_rss_bytes"] <= limits["max_rss_bytes"], f"{arm} step {i+1} allocator")
            need(0 <= outside <= cuda_card_bytes
                 and step["estimated_device_peak_bytes"] == peak_r + outside <= limit_bytes,
                 f"{arm} step {i+1} physical headroom")
        max_device = max(s["estimated_device_peak_bytes"] for s in steps)
        steady = max(s["wall_seconds"] for s in steps[1:])
        compute = steady * request["formal_fold_D_steps"] * request["guard_multiplier"]
        need(request["formal_fold_D_steps"] == 3900 and request["guard_multiplier"] == 1.30 and
             compute == row["fold_3900_step_compute_only_seconds"] and steady == row["steady_step_max_seconds"] ==
             reported["max_later_step_seconds"] and steps[0]["wall_seconds"] == reported["first_step_seconds"]
             and max_device == reported["max_estimated_device_peak_bytes"]
             and allocated["tensor_bytes_by_device"]["cuda"] == reported["first_optimizer_state_cuda_bytes"]
             and all(max(s[k] for s in steps) == reported[k] for k in ("peak_allocated_bytes", "peak_reserved_bytes")),
             f"{arm} recomputed summary")
        summaries[arm] = dict(committed_steps=5, call_counts=counts, first_state=allocated,
                              first_step_seconds=steps[0]["wall_seconds"], slowest_later_step_seconds=steady,
                              compute_only_seconds=compute, estimated_device_peak_bytes=max_device,
                              estimated_device_headroom_fraction=(card_bytes-max_device)/card_bytes,
                              cuda_capacity_headroom_fraction=(cuda_card_bytes-max_device)/cuda_card_bytes,
                              peak_reserved_bytes=reported["peak_reserved_bytes"])
    total = sum(s["compute_only_seconds"] for s in summaries.values())
    need(total == final["pair_compute_only_seconds"] == launch["pair_compute_only_seconds_reported"], "paired extrapolation")
    result = dict(status="P0_ADAMW_READONLY_FREEZE_AUDIT_PASS", request_sha256=request_sha,
                  launch_sha256=launch_sha, install_audit_sha256=install_sha,
                  completion=dict(path=launch["remote_completion"]["path"], bytes=17336,
                                  remote_independent_sha256=remote_sha, local_sha256=remote_sha),
                  server_inventory=dict(files=["completion.json"], directories=["cache","hf","mpl","tmp","triton"]),
                  gpu_uuid=gpu["uuid"], ordered_cases=cases, arms=summaries, wall_seconds=final["wall_seconds"],
                  physical_headroom_gate_pass=True, estimated_peak_limit_bytes=limit_bytes,
                  nvidia_smi_capacity_bytes=card_bytes, cuda_mem_get_info_capacity_bytes=cuda_card_bytes,
                  conservative_cuda_capacity_headroom_gate_pass=all(
                      r["cuda_capacity_headroom_fraction"] >= .10 for r in summaries.values()),
                  pair_compute_only_seconds=total, pair_compute_only_minutes=total/60,
                  fold_D_training_budget_seconds=4*3600, remaining_inside_training_budget_before_overheads_seconds=4*3600-total,
                  budget_scope="Repeated fixed-batch compute with input transfer, excluding full-fold loading, checkpoint I/O, prediction and slot availability",
                  headroom_scope="Allocator reserved peak plus step-start non-allocator usage, not a directly sampled device-wide peak",
                  count_scope="Ordered completed-step records and aggregate attempted counters, not a separate function-call trace",
                  formal_training_authorized=False, new_cuda_calls=0, remote_writes=0)
    out = HERE / "PV_MQ_P0_ADAMW_formal_freeze_audit_v1.json"
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(result["status"], sha(out.read_bytes()))
    print(json.dumps(summaries))


if __name__ == "__main__":
    main()
