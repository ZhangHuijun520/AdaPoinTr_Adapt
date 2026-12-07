"""A fresh, hash-authorized one-batch attribution on the frozen S0 constructor."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

STAGE = Path("/tmp/pv_scale_s0_grad_attr_v8ot2r_v2")
HOST = "shu-common-25721452-notebook-v8ot2r-0"
GPU = "GPU-34a1b996-2bd7-88e6-9dca-164b718caea6"
OUT = Path("/home/jovyan/pv_scale_s0_param_vjp_v1")
EVIDENCE = Path("/home/jovyan/pv_scale_s0_grad_attr_v2/coordinate_evidence.npz")
EVIDENCE_SHA = "f3fa13b131c33311f77892fd5f9435c94ca73d2ced25e358e9097cd190a106c4"
PREV = Path("/tmp/pv_scale_s0_8k_nv0dr7_v1")
COMPLETION = Path("/home/jovyan/pv_scale_s0_8k_v1/completion.json")
PREV_SHA = "11e2519da1a8ca353b2694b76b18bc47ddc382879ef35dfa209f69284c66c8ce"
COMPLETION_SHA = "e59bc67dc1c7559052db275e264e790381af0e980aba9d0e04e3745db84c73e9"
ENTRY_SHA = "02da9fe38a901b184020bb646dd066c65e7430a7d3374b808cd3b8dce34a6a0c"
COUNTS = {'training_forward': 1, 'parameter_vjp': 3, 'optimizer_step': 0}
LIMITS = {"wall_s": 900, "start_gpu_free_mib": 20480, "peak_reserved_mib": 17408,
          "min_disk_bytes": 8 * 2**30, "max_output_bytes": 32 * 2**20, "tile": 256}


def exact_hash(path, digest):
    h = hashlib.sha256()
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"invalid pinned path: {path}")
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    if h.hexdigest() != digest:
        raise ValueError(f"pinned hash mismatch: {path}")
    return path


def current_gpu_free():
    raw = subprocess.check_output(
        ["/usr/bin/nvidia-smi", "--query-gpu=uuid,driver_version,memory.free", "--format=csv,noheader,nounits"],
        timeout=10, text=True)
    gpu, driver, free = (item.strip() for item in raw.strip().split(","))
    if (gpu, driver) != (GPU, "570.190"):
        raise ValueError("rebound GPU UUID or driver differs")
    return int(free)


def prepare(path, digest):
    import json

    def need(condition):
        if not condition:
            raise ValueError("request scope or readiness differs")
    need(path == STAGE / "parameter_vjp_request_v1.json" and len(digest) == 64)
    q = json.loads(exact_hash(path, digest).read_bytes())
    need(q["schema"] == "PV_SCALE_S0_PARAM_VJP_ONCE_V1" and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION"
         and q["stage"] == str(STAGE) and q["output"] == str(OUT) and q["counts"] == COUNTS
         and q["limits"] == LIMITS and q["previous_request_sha256"] == PREV_SHA
         and q["previous_completion_sha256"] == COMPLETION_SHA and q["automatic_retry"] is False
         and set(q["payload"]) == {Path(__file__).name, "launch_parameter_vjp_v1.sh"})
    for name, sha in q["payload"].items():
        exact_hash(STAGE / name, sha)
    sys.path[:0] = [str(STAGE), str(PREV)]
    entry = exact_hash(PREV / "s0_regression_once_v1.py", ENTRY_SHA)
    from s0_regression_once_v1 import PYTHON, OLD, OLD_SHA, TRAIN, exact, load
    import s0_regression_once_v1 as legacy
    need(Path(legacy.__file__) == entry and q["hostname"] == HOST and q["gpu_uuid"] == GPU)
    need(socket.gethostname() == HOST and os.getuid() == 1000
         and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
         and str(Path(sys.executable).resolve()) == PYTHON and not os.path.lexists(OUT)
         and STAGE.resolve() == STAGE and STAGE.stat().st_dev == PREV.stat().st_dev == 165 and OUT.parent.stat().st_dev == 149
         and current_gpu_free() >= LIMITS["start_gpu_free_mib"] and shutil.disk_usage(OUT.parent).free >= LIMITS["min_disk_bytes"])
    prev = load(exact_hash(PREV / "request.json", PREV_SHA))
    history = load(exact_hash(COMPLETION, COMPLETION_SHA))
    need(history["status"] == "COMPLETE_GATE_NOT_MET" and list(prev["training"]) == TRAIN)
    old = load(exact_hash(OLD, OLD_SHA))
    exact_hash(Path(PYTHON), prev["python_sha256"])
    for name in ("s0_chamfer_v1.py", "s0_native_observer_v1.py"):
        exact_hash(PREV / name, prev["payload"][name])
    for r in prev["training"].values():
        exact(r["path"], r["sha256"])
    for r in [old[k] for k in ("worker", "p2_support", "parent_scope", "static_config", "initialization")]:
        exact(r["path"], r["sha256"])
    for name in ("checkpoints", "training_receipts"):
        r = old[name]["A"]
        exact(r["path"], r["sha256"])
    exact(Path(old["model_root"]) / "extensions/chamfer_dist/__init__.py", prev["original_chamfer_source_sha256"])
    exact_hash(EVIDENCE, EVIDENCE_SHA)
    need(q["coordinate_evidence_sha256"] == EVIDENCE_SHA
         and q["parameter_names"] == history["parameter_names"] == prev["gradient_parameters"]
         and q["training_case_order"] == list(prev["training"]))
    legacy.OUT = OUT
    return q, prev, history, old, legacy


def run(q, prev, history, old, legacy, digest):
    OUT.mkdir(mode=0o700)
    state = {"request_sha256": digest, "status": "INCOMPLETE", "calls": dict.fromkeys(COUNTS, 0), "error": None}
    start = time.monotonic()

    def count(name):
        state["calls"][name] += 1
        legacy.need(state["calls"][name] <= COUNTS[name], "attribution call budget")

    try:
        for name in ("cache", "tmp", "mplconfig", "triton", "hf"):
            (OUT / name).mkdir()
        os.environ.update(CUDA_VISIBLE_DEVICES=q["gpu_uuid"], CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1", TMPDIR=str(OUT / "tmp"), XDG_CACHE_HOME=str(OUT / "cache"),
                          MPLCONFIGDIR=str(OUT / "mplconfig"), TRITON_CACHE_DIR=str(OUT / "triton"),
                          HF_HOME=str(OUT / "hf"), MPLBACKEND="Agg", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                          OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2")
        allowed = {Path(r["path"]) for r in prev["training"].values()} | {Path(old["checkpoints"]["A"]["path"])}
        legacy.enforce_file_scope(allowed | {EVIDENCE})
        sys.path.insert(0, old["site_packages"])
        support = legacy.load_module("attr_historical_support", old["p2_support"]["path"])
        native = legacy.load_module("attr_historical_native", old["worker"]["path"])
        torch, np, helper, build = native.prepare_models(old, support)
        from s0_native_observer_v1 import load_final_state
        model, construction = build("A")
        legacy.need(construction == history["construction"], "D2 A constructor changed")
        helper.validate_model(model)
        model = load_final_state(model, old["checkpoints"]["A"]["path"]).eval().cuda()
        initial = helper.state_sha(model)
        legacy.need(initial == history["state_before"], "D2 A persistent state changed")

        def arrays(row):
            vals = {}
            with np.load(row["path"], allow_pickle=False) as f:
                for key, digest_key in (("partial", "partial_sha256"), ("implant", "target_sha256")):
                    v = np.ascontiguousarray(f[key])
                    legacy.need(v.shape == (8192, 3) and v.dtype == np.float32 and np.isfinite(v).all()
                                and hashlib.sha256(v.tobytes()).hexdigest() == row[digest_key], "batch byte identity")
                    vals[key] = v
            return vals["partial"], vals["implant"]

        def resources():
            torch.cuda.synchronize()
            peak = torch.cuda.max_memory_reserved() / 2**20
            size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
            elapsed = time.monotonic() - start
            state["resources"] = {"elapsed_s": elapsed, "reserved_gpu_mib": peak, "output_bytes": size}
            legacy.need(elapsed < LIMITS["wall_s"] and peak <= LIMITS["peak_reserved_mib"]
                        and size <= LIMITS["max_output_bytes"], "runtime resource gate")

        batch = [arrays(r) for r in prev["training"].values()]
        x, y = [torch.from_numpy(np.stack(column)).cuda() for column in zip(*batch)]
        torch.cuda.reset_peak_memory_stats()
        state["rng"], state["zero_update"], state["groups"] = {}, {}, {}
        names = q["parameter_names"]
        named = dict(model.named_parameters())
        params = tuple(named[name] for name in names)
        with helper.rng_preserved(torch, np, cuda=True, evidence=state["rng"]):
            with helper.no_update(torch, model, state["zero_update"]):
                count("training_forward")
                ret = model(x, epoch=0)
                outputs = (ret[0], ret[3])
                with np.load(EVIDENCE, allow_pickle=False) as frozen:
                    for name, tensor in zip(("Q", "P", "G"), (*outputs, y)):
                        actual = tensor.detach().cpu().numpy()
                        expected = frozen[name]
                        legacy.need(actual.shape == expected.shape and actual.dtype == expected.dtype
                                    and actual.tobytes() == expected.tobytes(), "coordinate replay differs: " + name)
                    state["coordinate_replay_bitwise"] = True
                    vectors = replay_vjp(torch, outputs, params, frozen, lambda: count("parameter_vjp"))
        results = {}
        for i, name in enumerate(names):
            old_vec, fixed, candidate = (row[i].numpy() for row in vectors)
            metrics = summarize(np, old_vec, fixed, candidate)
            previous = history["loss"]["gradients"][name]
            metrics["prior_relative_l2"] = previous["relative_l2"]
            metrics["prior_directional_gate_reproduced"] = (
                metrics["candidate_relative_l2"] > .001 and metrics["candidate_max_abs"] <= 1e-4)
            state["groups"][name] = metrics
            results.update({f"p{i}_{k}": v for k, v in
                            (("historical", old_vec), ("fixed_old_index", fixed), ("candidate", candidate))})
        artifact = OUT / "parameter_gradients.npz"
        with artifact.open("xb") as handle:
            np.savez_compressed(handle, **results)
        state["artifact_sha256"] = legacy.sha(artifact)
        state["state_before"], state["state_after"] = initial, helper.state_sha(model)
        legacy.need(initial == state["state_after"] and state["rng"]["rng_restored"]
                    and state["calls"] == COUNTS and all(p.grad is None for p in model.parameters()),
                    "status restoration or call ledger")
        resources()
        state["status"] = "COMPLETE_PENDING_READONLY_PARAMETER_ATTRIBUTION"
    except BaseException as exc:
        state["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        legacy.save(OUT / "completion.json", state)


def replay_vjp(torch, outputs, params, frozen, count):
    variants = ("old", "fixed_old_index", "candidate")
    result = []
    for i, variant in enumerate(variants):
        weights = tuple(torch.from_numpy(frozen[f"{label}_pred_{variant}_gradient"]).to(output.device)
                        for label, output in zip(("Q", "P"), outputs))
        if any(g.shape != x.shape or g.dtype != x.dtype or not torch.isfinite(g).all()
               for g, x in zip(weights, outputs)):
            raise ValueError("frozen coordinate cotangent identity")
        count()
        row = torch.autograd.grad(outputs, params, grad_outputs=weights, retain_graph=i < 2)
        if any(not torch.isfinite(g).all() for g in row):
            raise ValueError("nonfinite parameter VJP")
        result.append(tuple(g.detach().cpu() for g in row))
    return result


def summarize(np, historical, fixed, candidate):
    a, b, c = (x.astype(np.float64) for x in (historical, fixed, candidate))
    numeric, matching, total = b-a, c-b, c-a
    norm = lambda v: float(np.linalg.norm(v.ravel()))
    baseline = norm(a)
    if baseline == 0:
        raise ValueError("undefined relative parameter gradient")
    return dict(historical_l2=baseline, numeric_relative_l2=norm(numeric)/baseline,
                matching_relative_l2=norm(matching)/baseline, candidate_relative_l2=norm(total)/baseline,
                candidate_max_abs=float(np.max(np.abs(total))), numeric_max_abs=float(np.max(np.abs(numeric))),
                fixed_index_pass=norm(numeric)/baseline <= .001 and float(np.max(np.abs(numeric))) <= 1e-4,
                residual_l2=norm(total-numeric-matching), dot=float(np.vdot(numeric,matching)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("request", type=Path)
    cli.add_argument("sha256")
    cli.add_argument("--preflight-only", action="store_true")
    args = cli.parse_args()
    prepared = prepare(args.request, args.sha256)
    if args.preflight_only:
        print("S0_PARAMETER_VJP_PREFLIGHT_PASS")
    else:
        run(*prepared, args.sha256)
