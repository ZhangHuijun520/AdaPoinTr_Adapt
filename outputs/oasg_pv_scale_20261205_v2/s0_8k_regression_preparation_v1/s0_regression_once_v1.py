"""Run a single device-bound S0 8K replay using the historical Native constructor."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time


ROOT = Path("/home/jovyan/adapointr_work/PoinTr")
OLD_NAME = "OASG_seed2_BA_D_native_execution_request_v1.json"
OLD = ROOT / "third_party/bcsp_oasg_seed2_ba_d_native_20261125_v1" / OLD_NAME
OLD_SHA = "53a194dea2be360f457fd8ed4254aae453ecbd39fa133cddb0c4d2ce481b53b3"
STAGE = Path("/tmp/pv_scale_s0_8k_nv0dr7_v1")
OUT = Path("/home/jovyan/pv_scale_s0_8k_v1")
HOST = "shu-common-25721452-notebook-nv0dr7-0"
GPU = "GPU-8871928d-7504-c5fe-1c06-8c436f9e56d5"
PYTHON = "/opt/conda/envs/adapointr-mamba/bin/python3.10"
REPLAY = ["train__004__bilateral", "train__000__bilateral", "train__001__bilateral"]
TRAIN = ["train__047__parietotemporal", "train__028__parietotemporal", "train__089__frontoorbital",
         "train__034__bilateral", "train__099__frontoorbital", "train__006__random_1",
         "train__026__parietotemporal", "train__102__frontoorbital"]
COUNTS = {"inference_forward": 5, "training_forward": 1, "get_loss": 1,
          "candidate_loss": 1, "autograd_grad": 2, "backward": 0, "optimizer_step": 0}
GRADIENTS = ["base_model.grouper.layer1.0.weight", "base_model.coarse_pred.4.weight",
             "base_model.decoder.blocks.0.cond_ssm.in_proj.weight", "decode_head.layer.fc2.weight"]
LIMITS = {"wall_s": 1200, "start_gpu_free_mib": 20480, "disk_free_bytes": 8 * 2**30,
          "peak_torch_reserved_mib": 17408, "start_host_free_kib": 12 * 2**20,
          "record_limit_bytes": 128 * 2**20, "tile": 256}
FILES = ("s0_regression_once_v1.py", "s0_native_observer_v1.py", "s0_loss_probe_v1.py",
         "s0_chamfer_v1.py", "s0_004_native_A.npz", "launch_s0_once_v1.sh")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def exact(path, digest):
    path = Path(path)
    need(path.is_absolute() and path.resolve() == path and path.is_file() and sha(path) == digest,
         f"frozen path or file changed: {path}")
    return path


def load(path):
    return json.loads(Path(path).read_bytes())


def save(path, data):
    temp = path.with_suffix(".tmp")
    with temp.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.link(temp, path)
    temp.unlink()


def smi():
    raw = subprocess.check_output(
        ["/usr/bin/nvidia-smi", "--query-gpu=uuid,driver_version,memory.free", "--format=csv,noheader,nounits"],
        timeout=10, text=True)
    gpu, driver, free = (s.strip() for s in raw.strip().split(","))
    need((gpu, driver) == (GPU, "570.190"), "GPU UUID or driver differs")
    return int(free)


def preflight(path, digest):
    need(Path(path) == STAGE / "request.json", "unexpected request path")
    q = load(exact(path, digest))
    need(q["schema"] == "PV_SCALE_S0_8K_CUDA_ONCE_V1" and not q["automatic_retry"]
         and q["launch_status"] == "PENDING_EXPLICIT_AUTHORIZATION"
         and q["stage"] == str(STAGE) and q["output"] == str(OUT)
         and q["hostname"] == HOST and q["gpu_uuid"] == GPU and q["limits"] == LIMITS
         and q["call_budget"] == COUNTS and q["gradient_parameters"] == GRADIENTS
         and list(q["replay"]) == REPLAY and list(q["training"]) == TRAIN
         and set(q["payload"]) == set(FILES), "frozen scope differs")
    need(socket.gethostname() == HOST and os.getuid() == 1000 and sys.flags.isolated
         and sys.flags.no_site and sys.dont_write_bytecode
         and str(Path(sys.executable).resolve()) == PYTHON and STAGE.resolve() == STAGE
         and OUT.parent.resolve() == OUT.parent and not os.path.lexists(OUT)
         and STAGE.stat().st_dev == 210 and OUT.parent.stat().st_dev == 197,
         "host, interpreter, mount or output is different")
    mem_line = next(line for line in Path("/proc/meminfo").read_text().splitlines()
                    if line.startswith("MemAvailable:"))
    need(smi() >= LIMITS["start_gpu_free_mib"] and int(mem_line.split()[1]) >= LIMITS["start_host_free_kib"]
         and min(shutil.disk_usage(p).free for p in (OUT.parent, STAGE)) >= LIMITS["disk_free_bytes"],
         "runtime resource floor")
    exact(PYTHON, q["python_sha256"])
    for name, binding in q["payload"].items():
        exact(STAGE / name, binding)
    old = load(exact(OLD, OLD_SHA))
    need(old["worker"]["sha256"] == q["old_worker_sha256"], "historical worker identity")
    for row in (*q["replay"].values(), *q["training"].values()):
        exact(row["path"], row["sha256"])
    for binding in [old[k] for k in ("worker", "p2_support", "initialization", "parent_scope", "static_config")]:
        exact(binding["path"], binding["sha256"])
    for key in ("checkpoints", "training_receipts"):
        exact(old[key]["A"]["path"], old[key]["A"]["sha256"])
    exact(Path(old["model_root"]) / "extensions/chamfer_dist/__init__.py", q["original_chamfer_source_sha256"])
    return q, old


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    spec.loader.exec_module(obj)
    return obj


def enforce_file_scope(allowed):
    payload_extensions = {".npz", ".npy", ".pth", ".pt", ".ckpt", ".nrrd", ".nii", ".stl", ".ply"}

    def audit(event, args):
        if event != "open" or isinstance(args[0], int):
            return
        p = Path(os.fsdecode(args[0])).absolute()
        flags = args[2] or 0
        write = bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
        if write:
            need(OUT in p.resolve().parents, f"write outside owned output: {p}")
        if p.suffix.lower() in payload_extensions or p.name.endswith(".nii.gz"):
            need(p.resolve() == p and (p in allowed or OUT in p.parents),
                 f"read of unauthorized data payload: {p}")
    sys.addaudithook(audit)


def run(q, old, digest):
    OUT.mkdir(mode=0o700)
    start = time.monotonic()
    state = {"request_sha256": digest, "status": "INCOMPLETE", "calls": dict.fromkeys(COUNTS, 0),
             "replay": {}, "error": None}
    try:
        for name in ("cache", "tmp", "mplconfig", "triton", "hf"):
            (OUT / name).mkdir()
        os.environ.update(CUDA_VISIBLE_DEVICES=GPU, CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1", TMPDIR=str(OUT / "tmp"), XDG_CACHE_HOME=str(OUT / "cache"),
                          MPLCONFIGDIR=str(OUT / "mplconfig"), TRITON_CACHE_DIR=str(OUT / "triton"),
                          HF_HOME=str(OUT / "hf"), MPLBACKEND="Agg", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                          OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2")
        allowed = {Path(item["path"]) for item in (*q["replay"].values(), *q["training"].values())}
        allowed |= {Path(old["checkpoints"]["A"]["path"]), STAGE / "s0_004_native_A.npz"}
        enforce_file_scope(allowed)
        sys.path[:0] = [str(STAGE), old["site_packages"]]
        support = load_module("s0_historical_support", old["p2_support"]["path"])
        native = load_module("s0_historical_native", old["worker"]["path"])
        torch, np, helper, build = native.prepare_models(old, support)
        from s0_loss_probe_v1 import compare_loss
        from s0_native_observer_v1 import compare_saved_geometry, load_final_state, observe_8k

        model, construction = build("A")
        need(construction == load(old["training_receipts"]["A"]["path"])["model_construction"],
             "actual A construction differs from the historical receipt")
        helper.validate_model(model)
        model = load_final_state(model, old["checkpoints"]["A"]["path"]).eval().to("cuda:0")
        need(all(p.dtype == torch.float32 for p in model.parameters()), "model must be FP32")
        named = dict(model.named_parameters())
        need(all(name in named for name in GRADIENTS), "shared gradient parameter missing")
        state["parameter_names"] = GRADIENTS
        state["construction"] = construction
        state["state_before"] = helper.state_sha(model)
        torch.cuda.reset_peak_memory_stats()
        rng = {}

        def call(key):
            state["calls"][key] += 1
            need(state["calls"][key] <= COUNTS[key], f"call limit exceeded: {key}")

        def arrays(row, training=False):
            with np.load(row["path"], allow_pickle=False) as f:
                result = [np.ascontiguousarray(f["partial"])]
                if training:
                    result.append(np.ascontiguousarray(f["implant"]))
            for xyz, key in zip(result, ("partial_sha256", "target_sha256")):
                need(xyz.shape == (8192, 3) and xyz.dtype == np.float32 and np.isfinite(xyz).all()
                     and hashlib.sha256(xyz.tobytes()).hexdigest() == row[key], "input array identity")
            return result

        def resources():
            torch.cuda.synchronize()
            peak = torch.cuda.max_memory_reserved() / 2**20
            state["resources"] = dict(peak_reserved_mib=peak,
                                      peak_allocated_mib=torch.cuda.max_memory_allocated() / 2**20,
                                      elapsed_s=time.monotonic() - start)
            size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
            need(peak <= LIMITS["peak_torch_reserved_mib"] and size <= LIMITS["record_limit_bytes"]
                 and shutil.disk_usage(OUT).free >= LIMITS["disk_free_bytes"]
                 and state["resources"]["elapsed_s"] < LIMITS["wall_s"], "runtime resource limit")

        with helper.rng_preserved(torch, np, cuda=True, evidence=rng):
            for i, (cid, row) in enumerate(q["replay"].items()):
                x = torch.from_numpy(arrays(row)[0]).unsqueeze(0).cuda()
                reference = None
                if i:
                    call("inference_forward")
                    with torch.inference_mode():
                        reference = tuple(v.detach().cpu().clone() for v in model(x))
                call("inference_forward")
                trace = observe_8k(model, x)
                if reference is not None:
                    need(all(torch.equal(a, trace[k]) for a, k in zip(reference, ("coarse", "dense"))),
                         "native unobserved / observed geometry differs")
                    comparisons = {"same_device_unobserved_coarse_dense_bitwise": True}
                else:
                    with np.load(STAGE / "s0_004_native_A.npz", allow_pickle=False) as historical:
                        comparisons = compare_saved_geometry(trace, historical)
                        comparisons["geometry_bitwise"] = all(
                            np.array_equal(trace[k][0].numpy(), historical[h]) for k, h in
                            (("coarse", "coarse"), ("dense", "prediction")))
                    comparisons["millimetre_metrics_require_offline_replay"] = not comparisons["geometry_bitwise"]
                outpath = OUT / (cid + "_trace.npz")
                with outpath.open("xb") as f:
                    np.savez_compressed(f, **{k: v.numpy() for k, v in trace.items()})
                state["replay"][cid] = {"trace_sha256": sha(outpath), **comparisons}
                resources()

            batch = [arrays(row, True) for row in q["training"].values()]
            x, y = [torch.from_numpy(np.stack(column)).cuda() for column in zip(*batch)]
            train = {}
            with helper.no_update(torch, model, train):
                call("training_forward")
                ret = model(x, epoch=0)
                state["loss"] = compare_loss(model, ret, y, x, [(name, named[name]) for name in GRADIENTS],
                                             tile=LIMITS["tile"], on_call=call)
            state["zero_update"] = train
            resources()
        state["rng"] = rng
        state["state_after"] = helper.state_sha(model)
        need(state["state_after"] == state["state_before"] and rng["rng_restored"]
             and state["calls"] == COUNTS and all(p.grad is None for p in model.parameters()),
             "incomplete call ledger or persistent model change")
        gate = state["loss"]["pass"] and state["replay"][REPLAY[0]]["passed_coordinates"]
        state["status"] = "COMPLETE_PENDING_READONLY_AUDIT" if gate else "COMPLETE_GATE_NOT_MET"
    except BaseException as exc:
        state["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        save(OUT / "completion.json", state)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("request", type=Path)
    cli.add_argument("sha256")
    cli.add_argument("--preflight-only", action="store_true")
    args = cli.parse_args()
    q, old = preflight(args.request, args.sha256)
    if args.preflight_only:
        print("S0_READONLY_PREFLIGHT_PASS")
    else:
        run(q, old, args.sha256)
