"""Three bounded inference forwards for the PV-MQ P0 entry contract."""
import argparse
import gc
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import time

CALLS = ["historical_M8_004", "current_M8_004", "current_T8_training_case"]
COUNTS = {"inference_forward": 3, "loss": 0, "backward": 0, "optimizer_step": 0}


def need(condition, why):
    if not condition:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify_request(path, digest):
    need(path == Path(__file__).resolve().parent / "PV_MQ_P0_INFERENCE_request_v1.json"
         and path.resolve(strict=True) == path and path.stat().st_size < 128 * 1024
         and re.fullmatch("[0-9a-f]{64}", digest), "request path/hash syntax")
    raw = path.read_bytes()
    need(sha(raw) == digest, "request hash")
    q = json.loads(raw)
    need(q["schema"] == "PV_MQ_P0_INFERENCE_ONCE_V1" and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION"
         and q["stage"] == str(path.parent) and q["counts"] == COUNTS and q["call_order"] == CALLS
         and q["automatic_retry"] is False and q["limits"]["wall_s"] == 600
         and set(q["payload"]) == {Path(__file__).name, "launch_pv_mq_inference_once.sh", "s0_native_observer_v1.py"},
         "request scope")
    return q


def verify_assets(q):
    import importlib.util

    record = q["p0_worker"]
    path = Path(record["path"])
    raw = path.read_bytes()
    need(path.resolve(strict=True) == path and len(raw) == record["bytes"] and sha(raw) == record["sha256"],
         "P0 worker source")
    spec = importlib.util.spec_from_file_location("pv_mq_p0_reused", path)
    p0 = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), "exec", dont_inherit=True), vars(p0))
    for name, row in q["payload"].items():
        need(Path(name).name == name and row["path"] == q["stage"] + "/" + name, "payload mapping")
        p0.exact(row)
    old = json.loads(p0.exact(q["p0_request"]).read_bytes())
    need(old["device"] == q["device"] and old["hostname"] == q["hostname"] and old["uid"] == q["uid"]
         and old["python"] == q["python"] and old["payload"]["pv_mq_p0_once.py"] == record
         and old["batch"]["cases"][0]["case_id"] == q["training_input"]["case_id"]
         and {k: old["batch"]["cases"][0][k] for k in ("path", "bytes", "sha256", "partial_sha256")}
         == {k: q["training_input"][k] for k in ("path", "bytes", "sha256", "partial_sha256")},
         "P0 training-side input inheritance")
    p0.exact(old["payload"]["attention_8k.py"])
    need(p0.exact(q["python"]) == Path(sys.executable).resolve() and sys.flags.isolated
         and sys.flags.no_site and sys.dont_write_bytecode and socket.gethostname() == q["hostname"],
         "isolated runtime identity")
    output = Path(q["output"])
    stage = Path(q["stage"])
    need(stage.resolve(strict=True) == stage and output.parent.resolve(strict=True) == output.parent
         and not os.path.lexists(output), "fresh output")
    need({str(p): p.stat().st_dev for p in (stage.parent, output.parent)} == q["parent_devices"],
         "mount identity")
    need(all(shutil.disk_usage(p).free >= q["limits"]["min_disk_bytes"] for p in (stage.parent, output.parent)),
         "disk headroom")
    gpu = p0.device(q)
    mem = Path("/sys/fs/cgroup/memory")
    host = int((mem / "memory.limit_in_bytes").read_text()) - int((mem / "memory.usage_in_bytes").read_text())
    need(host >= q["limits"]["min_host_available_bytes"], "host headroom")
    native, assets = p0.collect_native_assets(old)
    for row in [*assets, q["checkpoint"], q["historical_input"], q["training_input"]]:
        p0.exact(row)
    return p0, old, native, output, dict(gpu=gpu, host_available_bytes=host, verified_asset_rows=len(assets) + 3)


def read_partial(np, torch, row):
    with np.load(row["path"], allow_pickle=False) as data:
        partial = np.ascontiguousarray(data["partial"])
    need(partial.shape == (8192, 3) and partial.dtype == np.float32 and np.isfinite(partial).all()
         and sha(partial.tobytes()) == row["partial_sha256"], "frozen D8 partial identity")
    return torch.from_numpy(partial).unsqueeze(0)


def compare(torch, historical, rebound, tolerance):
    need(historical.keys() == rebound.keys(), "trace field names")
    rows = {}
    for key, a in historical.items():
        b = rebound[key]
        need(a.shape == b.shape and a.dtype == b.dtype and torch.isfinite(a).all() and torch.isfinite(b).all(),
             f"trace schema: {key}")
        same_bits = a.contiguous().numpy().tobytes() == b.contiguous().numpy().tobytes()
        error = float((a.double() - b.double()).abs().max()) if a.is_floating_point() else None
        rows[key] = dict(bitwise=same_bits, max_abs_normalized=error,
                         passed=same_bits if error is None else error <= tolerance)
    return rows


def backend_events(profile, arm):
    tokens = ("scaled_dot_product", "flash_attention", "efficient_attention", "mamba", "selective_scan")
    rows = sorted({e.key for e in profile.key_averages() if any(k in e.key.lower() for k in tokens)})
    if arm == "M":
        need(any("selective_scan" in event.lower() or "mamba" in event.lower() for event in rows), "M8 dispatch absent")
    else:
        need(any("_scaled_dot_product_" in event for event in rows), "T8 dispatch absent")
    return rows


def run(q, digest, p0, old, native, output, readiness):
    import resource

    output.mkdir(mode=0o700)
    receipt = {"status": "FAILED", "request_sha256": digest, "readiness": readiness,
               "calls": [], "counts": dict.fromkeys(COUNTS, 0), "phases": {}}
    start = time.monotonic()

    def deadline(_signal, _frame):
        raise TimeoutError("inference launcher wall limit")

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
        permitted = {Path(q[k]["path"]) for k in ("checkpoint", "historical_input", "training_input")}

        def boundary(event, args):
            if event == "open" and not isinstance(args[0], int):
                path = Path(os.fsdecode(args[0])).absolute()
                real = path.resolve()
                if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC):
                    need(output in real.parents, f"write outside output: {path}")
                if path.suffix.lower() in {".npz", ".npy", ".pth", ".pt", ".ckpt", ".nrrd", ".nii", ".stl", ".ply"} or path.name.endswith(".nii.gz"):
                    need(path == real and (path in permitted or output in real.parents), f"array outside scope: {path}")

        sys.addaudithook(boundary)
        bind = p0.bind_seed
        p0.bind_seed = lambda module, _role: module
        try:
            torch, np, helper, modules, builder, attention, backend = p0.prepare_modules(native, Path(q["stage"]), old)
        finally:
            p0.bind_seed = bind
        receipt["backend"] = backend
        observer = p0.source("pv_mq_historical_observer", q["payload"]["s0_native_observer_v1.py"])
        need(torch.cuda.is_available() and torch.cuda.device_count() == 1, "single CUDA GPU")
        torch.cuda.set_device(0)
        helper.configure_numeric(torch)
        x_old = read_partial(np, torch, q["historical_input"]).cuda()
        x_train = read_partial(np, torch, q["training_input"]).cuda()

        def construct(seed):
            result = modules["oasg_entry"].construct(dict(variant="A", fold="D", seed=seed), builder,
                native["initialization"], np=np, prime=modules["prime_entry"],
                seeded=modules["prime_seeded_parent"], lqi=modules["lqi_factory"], scq=modules["scq_factory"])
            helper.validate_model(result[0])
            return result

        def forward(model, x, name, arm):
            need(CALLS[len(receipt["calls"])] == name, "call order exceeded")
            model.eval().cuda()
            state = helper.state_sha(model)
            need(all(p.grad is None for p in model.parameters()), "pre-existing gradient")
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
            receipt["calls"].append(name)
            receipt["counts"]["inference_forward"] += 1
            phase = receipt["phases"].setdefault(name, {})
            with helper.rng_preserved(torch, np, cuda=True, evidence=phase.setdefault("rng", {})):
                with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU]) as profile:
                    values = observer.observe_8k(model, x)
                    torch.cuda.synchronize()
            phase["dispatch"] = backend_events(profile, arm)
            phase["persistent_state_before"] = state
            phase["persistent_state_after"] = helper.state_sha(model)
            phase["gradients_absent"] = all(p.grad is None for p in model.parameters())
            phase["reserved_bytes"] = torch.cuda.max_memory_reserved()
            phase["peak_host_rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
            phase["trace_sha256"] = {k: helper.tensor_sha(v) for k, v in values.items()}
            need(phase["persistent_state_after"] == state and phase["gradients_absent"]
                 and phase["reserved_bytes"] <= q["limits"]["peak_reserved_bytes"]
                 and phase["peak_host_rss_bytes"] <= q["limits"]["max_rss_bytes"], "inference state/resource gate")
            model.cpu()
            gc.collect()
            torch.cuda.empty_cache()
            return values

        with helper.rng_preserved(torch, np, cuda=True, evidence=receipt.setdefault("rng", {})):
            historical, proof = construct(q["historical_seed"])
            need(proof == q["historical_construction"], "historical constructor differs from frozen PV-SCALE")
            observer.load_final_state(historical, q["checkpoint"]["path"])
            need(helper.state_sha(historical) == q["historical_checkpoint_model_state_sha256"], "historical state pin")
            observed = forward(historical, x_old, CALLS[0], "M")
            del historical
            for role in ("prime_entry", "prime_seeded_parent", "oasg_entry"):
                bind(modules[role], role)
            rebound, proof = construct(p0.SEED)
            need(proof == q["current_construction"], "current constructor differs from frozen P0")
            blank = {k: t.clone() for k, t in rebound.state_dict().items()}
            observer.load_final_state(rebound, q["checkpoint"]["path"])
            need(helper.state_sha(rebound) == q["historical_checkpoint_model_state_sha256"], "identical loaded weight")
            replay = forward(rebound, x_old, CALLS[1], "M")
            comparison = compare(torch, observed, replay, q["same_card_tolerance"])
            receipt["same_card_comparison"] = comparison
            receipt["frozen_position_trace_match"] = {
                k: receipt["phases"][CALLS[1]]["trace_sha256"][k] == v
                for k, v in q["historical_trace_field_sha256"].items()}
            need(all(v["passed"] for v in comparison.values()), "historical/current same-card geometry drift")
            del observed, replay
            rebound.load_state_dict(blank, strict=True)
            del blank
            before = p0.complementary(p0.state(rebound, helper.tensor_sha))
            replaced = [rebound.get_submodule(path) for path in p0.PREFIXES]
            attention.attention_arm(rebound)
            need(before == p0.complementary(p0.state(rebound, helper.tensor_sha))
                 and all(old is not rebound.get_submodule(path) for old, path in zip(replaced, p0.PREFIXES)),
                 "T8 installation preserves common state and replaces 22 mixers")
            del replaced
            forward(rebound, x_train, CALLS[2], "T")
        need(receipt["counts"] == COUNTS and receipt["calls"] == CALLS, "final counts")
        output_bytes = sum(p.stat().st_size for p in output.rglob("*") if p.is_file())
        receipt["output_bytes_before_completion"] = output_bytes
        need(output_bytes + 1024 * 1024 <= q["limits"]["max_output_bytes"], "output budget")
        receipt["status"] = "COMPLETE_PENDING_READONLY_AUDIT"
    except BaseException as exc:
        receipt["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        receipt["wall_seconds"] = time.monotonic() - start
        pending = output / "completion.partial"
        with pending.open("x", encoding="utf-8") as stream:
            json.dump(receipt, stream, sort_keys=True, indent=2, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pending, output / "completion.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("request", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    q = verify_request(args.request, args.sha256)
    bound = verify_assets(q)
    if args.preflight_only:
        print(json.dumps(bound[-1], sort_keys=True))
    else:
        run(q, args.sha256, *bound)
