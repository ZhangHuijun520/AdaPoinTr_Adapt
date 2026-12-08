"""PV-MQ bounded full-step resource measurement on disposable models."""
import argparse
import gc
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import re
import signal
import sys
import time

ARMS = ["M8", "T8"]
STEPS = 5
LIMITS = dict(forward=STEPS, loss=STEPS, backward=STEPS, clip=STEPS, optimizer_step=STEPS)
SEED = 2026120801


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_request(path, digest):
    need(path == Path(__file__).resolve().parent / "PV_MQ_P0_ADAMW_request_v1.json"
         and path.resolve(strict=True) == path and path.stat().st_size <= 128 * 1024
         and re.fullmatch("[0-9a-f]{64}", digest), "request path or digest syntax")
    raw = path.read_bytes()
    need(sha(raw) == digest, "request SHA256")
    q = json.loads(raw)
    need(q["schema"] == "PV_MQ_P0_ADAMW_RESOURCE_ONCE_V1" and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION"
         and q["stage"] == str(path.parent) and q["arms"] == ARMS and q["max_steps_per_arm"] == STEPS
         and q["call_limits_per_arm"] == LIMITS and q["policy"] == "DISPOSABLE_NO_CHECKPOINT_NO_RETRY"
         and q["formal_fold_D_steps"] == 3900 and q["guard_multiplier"] == 1.30
         and q["epoch"] == 0 and q["seed"] == SEED and q["limits"]["wall_s"] == 900
         and set(q["payload"]) == {Path(__file__).name, "launch_pv_mq_p0_adamw_once.sh"}, "request scope")
    peak_limit = math.floor(q["device"]["total_mib"] * 0.9) * 2**20
    need(q["limits"]["peak_reserved_bytes"] == peak_limit, "10% physical capacity reserve")
    return q


def preflight(q):
    pin = q["p0_worker"]
    path = Path(pin["path"])
    raw = path.read_bytes()
    need(path.resolve(strict=True) == path and len(raw) == pin["bytes"] and sha(raw) == pin["sha256"], "P0 worker")
    spec = importlib.util.spec_from_file_location("pv_mq_frozen_p0_worker", path)
    p0 = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), "exec", dont_inherit=True), vars(p0))
    old = json.loads(p0.exact(q["p0_request"]).read_bytes())
    pinned_keys = ("device", "hostname", "uid", "python", "parent_devices", "batch", "historical_train_request")
    need(all(q[k] == old[k] for k in pinned_keys) and old["payload"]["pv_mq_p0_once.py"] == pin,
         "P0 inherited device/geometry")
    p0.exact(old["payload"]["attention_8k.py"])
    native, output, readiness = p0.inspect_request(q, Path(q["stage"]))
    return p0, old, native, output, readiness


def state_budget(optimizer):
    device_bytes = {}
    scalars = 0
    for state in optimizer.state.values():
        for item in state.values():
            if hasattr(item, "numel"):
                device = item.device.type
                device_bytes[device] = device_bytes.get(device, 0) + item.numel() * item.element_size()
                scalars += int(item.ndim == 0)
    return dict(parameter_states=len(optimizer.state), tensor_bytes_by_device=device_bytes,
                scalar_tensors=scalars)


def complete_step(torch, model, optimizer, partial, target, counts, sample_allocation):
    def claim(operation):
        need(counts[operation] < LIMITS[operation], f"operation budget: {operation}")
        counts[operation] += 1

    optimizer.zero_grad(set_to_none=True)
    claim("forward")
    ret = model(partial)
    claim("loss")
    denoise, reconstruction = model.get_loss(ret, target, 0, partial=partial)
    loss = denoise + reconstruction
    need(loss.numel() == 1 and torch.isfinite(loss).all().item(), "finite scalar loss")
    claim("backward")
    loss.backward()
    claim("clip")
    norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 10, error_if_nonfinite=True)
    pre_adamw = sample_allocation()
    claim("optimizer_step")
    optimizer.step()
    return loss.detach(), denoise.detach(), reconstruction.detach(), norm.detach(), pre_adamw


def file_boundary(output, batch):
    allowed = {Path(r["path"]) for r in batch["cases"]}

    def guard(event, args):
        if event != "open" or isinstance(args[0], int):
            return
        p = Path(os.fsdecode(args[0])).absolute()
        real = p.resolve()
        if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC):
            need(output in real.parents, f"write outside disposable output: {p}")
            need(real.name != "checkpoint" and real.suffix.lower() not in {".pth", ".pt", ".ckpt", ".safetensors"},
                 "checkpoint writes forbidden")
        if p.suffix.lower() in {".npz", ".npy", ".pt", ".pth", ".ckpt", ".safetensors", ".nrrd", ".nii", ".stl", ".ply"} or p.name.endswith(".nii.gz"):
            need(p == real and p in allowed, f"array outside the fixed training batch: {p}")
    return guard


def run(q, request_sha, p0, old, native, output, readiness):
    import resource

    output.mkdir(mode=0o700)
    receipt = dict(status="FAILED", request_sha256=request_sha, readiness=readiness, arms={})
    start = time.monotonic()

    def deadline(_signum, _frame):
        raise TimeoutError("AdamW resource launcher wall limit")

    signal.signal(signal.SIGTERM, deadline)
    try:
        for name in ("tmp", "cache", "triton", "mpl", "hf"):
            (output / name).mkdir(mode=0o700)
        os.environ.update(CUDA_VISIBLE_DEVICES=q["device"]["uuid"], CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", MPLBACKEND="Agg",
                          OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2",
                          TMPDIR=str(output / "tmp"), XDG_CACHE_HOME=str(output / "cache"),
                          TRITON_CACHE_DIR=str(output / "triton"), MPLCONFIGDIR=str(output / "mpl"),
                          HF_HOME=str(output / "hf"))
        sys.addaudithook(file_boundary(output, q["batch"]))
        torch, np, helper, modules, builder, attention, backend = p0.prepare_modules(native, Path(q["stage"]), old)
        receipt["backend"] = backend
        need(torch.cuda.is_available() and torch.cuda.device_count() == 1, "single GPU")
        torch.cuda.set_device(0)
        helper.configure_numeric(torch)
        runtime = modules["training_runtime"]
        receipt["case_order"] = [r["case_id"] for r in q["batch"]["cases"]]
        begin_batch = time.monotonic()
        x_cpu, y_cpu = p0.load_batch(q, np, runtime)
        receipt["batch_load_seconds"] = time.monotonic() - begin_batch
        paired = {}
        with helper.rng_preserved(torch, np, cuda=True, evidence=receipt.setdefault("rng", {})):
            for arm in ARMS:
                record = receipt["arms"].setdefault(arm, {"attempted": dict.fromkeys(LIMITS, 0), "committed_steps": 0,
                                                         "steps": []})
                model, proof = modules["oasg_entry"].construct(dict(variant="A", fold="D", seed=SEED), builder,
                    native["initialization"], np=np, prime=modules["prime_entry"], seeded=modules["prime_seeded_parent"],
                    lqi=modules["lqi_factory"], scq=modules["scq_factory"])
                need(proof == q["construction"], f"{arm} checksumed construction")
                helper.validate_model(model)
                if arm == "T8":
                    attention.attention_arm(model)
                common = p0.complementary(p0.state(model, helper.tensor_sha))
                common_sha = sha(json.dumps(common, sort_keys=True, separators=(",", ":")).encode())
                initial = helper.state_sha(model)
                need(common_sha == q["common_ledger_sha256"] and initial == q["initial_state_sha256"][arm],
                     f"initial state proof: {arm}")
                record.update(initial_state_sha256=initial, common_ledger_sha256=common_sha)
                model.cuda().train()
                momentum = runtime.set_bn_momentum(model, 0)
                bns = [m for m in model.modules() if isinstance(m, torch.nn.modules.batchnorm._BatchNorm)]
                bn_initial = [int(m.num_batches_tracked) for m in bns]
                need(len(bns) == 1 and momentum == .9, "historical epoch 0 BN")
                groups = {row["name"]: row for row in runtime.optimizer_groups(model)[1]}
                shared = p0.complementary(groups)
                if arm == "M8":
                    paired = shared
                need(shared == paired, "common optimizer membership")
                optimizer = runtime.make_optimizer(model)
                # The epoch-0 scheduler starts at the base LR. No epoch boundary is crossed.
                defaults = optimizer.defaults
                need((defaults["lr"], defaults["betas"], defaults["eps"], defaults["amsgrad"],
                      defaults["foreach"], defaults["fused"]) == (1e-4, (.9,.999), 1e-8, False, None, None)
                     and sorted(g["weight_decay"] for g in optimizer.param_groups) == [0., .0005],
                     "historical AdamW configuration")
                record["optimizer_defaults"] = defaults
                record["optimizer_group_sha256"] = sha(json.dumps(groups, sort_keys=True).encode())
                need(state_budget(optimizer)["parameter_states"] == 0, "fresh AdamW state")
                with helper.rng_preserved(torch, np, cuda=True, evidence=record.setdefault("rng", {})):
                    random.seed(SEED)
                    np.random.seed(SEED)
                    torch.manual_seed(SEED)
                    for step in range(1, STEPS + 1):
                        helper.assert_numeric(torch)
                        before = state_budget(optimizer)
                        torch.cuda.synchronize()
                        torch.cuda.reset_peak_memory_stats()
                        base_allocated = torch.cuda.memory_allocated()
                        base_reserved = torch.cuda.memory_reserved()
                        free_bytes, card_bytes = torch.cuda.mem_get_info(0)
                        non_allocator_bytes = max(0, card_bytes - free_bytes - base_reserved)
                        start_event, end_event = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
                        wall = time.perf_counter()
                        start_event.record()
                        x, y = x_cpu.to("cuda:0"), y_cpu.to("cuda:0")
                        loss, denoise, recon, grad_norm, pre_adamw = complete_step(
                            torch, model, optimizer, x, y, record["attempted"], torch.cuda.memory_allocated)
                        record["committed_steps"] += 1
                        end_event.record()
                        torch.cuda.synchronize()
                        elapsed = time.perf_counter() - wall
                        post_adamw = torch.cuda.memory_allocated()
                        peak_allocated = torch.cuda.max_memory_allocated()
                        peak_reserved = torch.cuda.max_memory_reserved()
                        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
                        after = state_budget(optimizer)
                        values = dict(step=step, wall_seconds=elapsed, cuda_event_milliseconds=start_event.elapsed_time(end_event),
                                      loss=float(loss), denoise=float(denoise), reconstruction=float(recon), clip_norm=float(grad_norm),
                                      baseline_allocated_bytes=base_allocated, baseline_reserved_bytes=base_reserved,
                                      before_adamw_allocated_bytes=pre_adamw, after_adamw_allocated_bytes=post_adamw,
                                      peak_allocated_bytes=peak_allocated, peak_reserved_bytes=peak_reserved,
                                      peak_allocated_delta_bytes=peak_allocated-base_allocated,
                                      peak_reserved_delta_bytes=peak_reserved-base_reserved,
                                      card_bytes=card_bytes, non_allocator_bytes_at_step_start=non_allocator_bytes,
                                      estimated_device_peak_bytes=peak_reserved+non_allocator_bytes,
                                      optimizer_state_before=before, optimizer_state_after=after, host_peak_rss_bytes=rss)
                        record["steps"].append(values)
                        need(after["parameter_states"] > 0 and after["tensor_bytes_by_device"].get("cuda", 0) > 0
                             and (before["parameter_states"] == 0 if step == 1 else after == before),
                             "first AdamW state allocation and later stable tensor budget")
                        need(values["denoise"] == 0. and values["loss"] > 0. and values["clip_norm"] > 0
                             and all(math.isfinite(values[k]) for k in ("loss", "reconstruction", "clip_norm")),
                             "valid optimization measurements")
                        need(0 < elapsed and peak_allocated <= peak_reserved
                             and values["estimated_device_peak_bytes"] <= q["limits"]["peak_reserved_bytes"]
                             and rss <= q["limits"]["max_rss_bytes"]
                             and time.monotonic() - start < q["limits"]["wall_s"], "stop at resource gate")
                        del x, y, loss, denoise, recon, grad_norm
                need(record["attempted"] == LIMITS and record["committed_steps"] == STEPS
                     and [int(m.num_batches_tracked) - n for m, n in zip(bns, bn_initial)] == [STEPS],
                     "full step and BN exposure counts")
                after_state = helper.state_sha(model)
                need(initial != after_state, "disposable model state did not change")
                record["disposable_final_state_sha256"] = after_state
                record["batch_norm_updates"] = STEPS
                record["steady_step_max_seconds"] = max(s["wall_seconds"] for s in record["steps"][1:])
                record["fold_3900_step_compute_only_seconds"] = record["steady_step_max_seconds"] * 3900 * 1.30
                model.zero_grad(set_to_none=True)
                del optimizer, bns, model
                gc.collect()
                torch.cuda.empty_cache()
        receipt["pair_compute_only_seconds"] = sum(v["fold_3900_step_compute_only_seconds"] for v in receipt["arms"].values())
        files = [p for p in output.rglob("*") if p.is_file()]
        receipt["output_bytes_before_completion"] = sum(p.stat().st_size for p in files)
        need(receipt["output_bytes_before_completion"] + 2**20 <= q["limits"]["max_output_bytes"], "output budget")
        receipt["status"] = "COMPLETE_PENDING_READONLY_AUDIT"
    except BaseException as exc:
        receipt["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        receipt["wall_seconds"] = time.monotonic() - start
        temp = output / "completion.partial"
        with temp.open("x", encoding="utf-8") as f:
            json.dump(receipt, f, sort_keys=True, indent=2, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, output / "completion.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("request", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    q = read_request(args.request, args.sha256)
    bound = preflight(q)
    if args.preflight_only:
        print(json.dumps(bound[-1], sort_keys=True))
    else:
        run(q, args.sha256, *bound)
