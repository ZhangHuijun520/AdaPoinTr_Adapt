"""A3-R construction and effective state check. No input tensors or forward calls."""
import argparse
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import random
import shutil
import socket
import subprocess
import sys
import time
from unittest.mock import patch


STAGE = Path("/home/jovyan/pv_ssm_a3_r_construct_inputs_v2")
OUT = Path("/home/jovyan/pv_ssm_a3_r_construct_results_v2")
REQUEST = "SSM_A3_R_construct_1l68oj_request_v2.json"
ARMS = ("M8", "T8", "Ada8-DN", "S8")
JOBS = tuple((fold, arm) for fold in ("D", "C") for arm in ARMS)
LIMITS = dict(unit_seconds=180, wall_seconds=1500, disk_bytes=1 << 30, ram_bytes=8 << 30)
COUNTS = dict(construct=8, checkpoint_load=6, forward=0, post_fps=0, backward=0, optimizer_step=0)
MARK = "A3R_CONSTRUCT="


def need(ok, label):
    if not ok:
        raise ValueError(label)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(4 << 20), b""):
            h.update(block)
    return h.hexdigest()


def exact(pin):
    path = Path(pin["path"])
    need(path.is_file() and path.resolve() == path and path.stat().st_size == pin["bytes"]
         and sha(path) == pin["sha256"], f"asset identity: {path}")
    return path


def source(name, pin):
    spec = importlib.util.spec_from_file_location(name, exact(pin))
    module = importlib.util.module_from_spec(spec)
    need(name not in sys.modules, f"namespace occupied: {name}")
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def origin(module, pin):
    path = exact(pin)
    need(Path(module.__file__).resolve() == path, f"runtime origin: {module.__name__}")
    return str(path)


def validate(q):
    need(q["schema"] == "SSM_A3_R_CONSTRUCT_V2" and q["stage"] == str(STAGE)
         and q["output"] == str(OUT) and q["counts"] == COUNTS and q["limits"] == LIMITS,
         "scope and fixed budgets")
    need(q["jobs"] == [list(job) for job in JOBS] and not q["automatic_retry"]
         and q["execution_authorized"] is False, "single attempt")
    need(q["host"] == socket.gethostname() and q["mount_dev"] == STAGE.parent.stat().st_dev
         and os.getuid() == 1000 and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
         "site and isolated interpreter")
    need(Path(sys.executable).resolve() == exact(q["python"]) and exact(q["entry"]) == Path(__file__),
         "interpreter and entry")


def mt_construct(q, fold, arm):
    c = q["mt"]
    legacy = source("a3r_mt_constructor", c["entry"])
    spec = c["folds"][fold]
    p0 = legacy.source("a3r_mt_p0", c["helpers"]["p0_worker"])
    old = json.loads(exact(c["helpers"]["historical_request"]).read_bytes())
    amended = legacy.rebound(old, c["attention_pin_change"])
    native = json.loads(exact(spec["native_request"]).read_bytes())
    sys.path[:0] = [spec["provider_root"], native["site_packages"]]
    import torch

    torch.set_num_threads(2)
    with patch("torch.utils.cpp_extension.load", side_effect=RuntimeError("JIT prohibited")):
        if fold == "D":
            env = p0.prepare_modules(native, legacy.HERE, amended)
        else:
            adapter = legacy.source("a3r_mt_c_adapter", c["helpers"]["foldc_adapter"])
            env = adapter.prepare_modules(p0, native, legacy.HERE, amended)
    backend = env[-1]
    need(backend["native_paths"] == spec["native_binary_paths"] and not backend["cuda_initialized"],
         "M8/T8 native backend")
    proof = legacy.construct_arm(fold, arm, q, spec, env, native)
    need(proof["non_mixer_preload_sha256"] == spec["preload"][arm], "shared preload")
    return dict(proof=proof, backend=backend, geometry=dict(coarse=256, dense=8192, observed=False))


def ada_construct(q, fold):
    b = q["ada"]
    sys.path[:0] = [b["model_root"], b["provider_root"], b["site_packages"]]
    import torch

    torch.set_num_threads(2)
    torch.manual_seed(q["seed"])
    native = source("a3r_ada_native", b["native_entry"])
    with patch("torch.utils.cpp_extension.load", side_effect=RuntimeError("JIT prohibited")):
        cb = importlib.import_module("cb_adapter")
        chamfer = importlib.import_module("extensions.chamfer_dist")
        need(chamfer.chamfer is None, "Ada historical Chamfer construction path")
        model = cb.construct("Ada8-DN").eval()
        loaded = {name: origin(importlib.import_module(name), pin)
                  for name, pin in b["imports"].items()}
    pin = b["checkpoints"][fold]
    native.load_weights(torch, model, pin, fold, "Ada8-DN")
    need(model.num_query == 256 and model.num_query * model.factor == 8192, "Ada output configuration")
    return dict(proof=dict(strict_load=True, state_sha256=native.state_sha(model),
                           checkpoint_sha256=pin["sha256"]),
                backend=loaded, geometry=dict(coarse=256, dense=8192, observed=False))


def tensor_digest(pairs):
    h = hashlib.sha256()
    for name, tensor in pairs:
        h.update(json.dumps([name, str(tensor.dtype), list(tensor.shape)]).encode())
        h.update(tensor.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def s8_construct(q, fold):
    s = q["s8"]
    sys.path.insert(0, str(exact(s["contract"]).parent))
    worker = source("a3r_s8_p0b", s["entry"])
    origin(sys.modules["p0b_contract"], s["contract"])
    build, modules, _ = worker.construct(s["native"])
    import numpy as np
    import torch

    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    torch.cuda.reset_peak_memory_stats()
    seed = q["seed"]
    saved = random.getstate(), np.random.get_state(), torch.get_rng_state(), torch.cuda.get_rng_state()
    try:
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        model = build()
        proof = dict(parameters=tensor_digest(model.named_parameters()),
                     buffers=tensor_digest(model.named_buffers()),
                     grid=tensor_digest([("grid", model.upsample_net.folding_seed)]))
        need(all(proof[k] == s["expected"][fold][k] for k in proof), "S8 frozen initial state")
        model.eval().requires_grad_(False)
        need(model.fold_step == 8 and not model.include_input, "S8 native dense configuration")
        torch.cuda.synchronize()
        free, total = torch.cuda.mem_get_info()
        need(free >= max(2 << 30, (total + 9) // 10), "S8 GPU headroom")
        peak = torch.cuda.max_memory_reserved()
    finally:
        random.setstate(saved[0])
        np.random.set_state(saved[1])
        torch.set_rng_state(saved[2])
        torch.cuda.set_rng_state(saved[3])
    need(random.getstate() == saved[0] and repr(np.random.get_state()) == repr(saved[1])
         and torch.equal(torch.get_rng_state(), saved[2])
         and torch.equal(torch.cuda.get_rng_state(), saved[3]), "S8 RNG restoration")
    backend = {name: origin(module, s["native"]["modules"][name]) for name, module in modules.items()}
    return dict(proof=proof, backend=backend, rng_restored=True, peak_reserved=peak,
                geometry=dict(native_coarse=512, retained_coarse=128, native_dense=16384, dense=8192,
                              post_fps=True, observed=False))


def preflight(q):
    need(not os.path.lexists(OUT), "attempt path already exists")
    gpu = subprocess.check_output(
        ["/usr/bin/nvidia-smi", "--query-gpu=uuid,compute_cap,driver_version,memory.free,memory.total",
         "--format=csv,noheader,nounits"], text=True, timeout=10).strip().split(", ")
    apps = subprocess.check_output(
        ["/usr/bin/nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader,nounits"],
        text=True, timeout=10).strip()
    need(gpu[:3] == q["gpu"] and not apps and int(gpu[3]) >= 20480, "GPU identity and availability")
    cg = Path("/sys/fs/cgroup/memory")
    ram = int((cg / "memory.limit_in_bytes").read_text()) - int((cg / "memory.usage_in_bytes").read_text())
    need(ram >= LIMITS["ram_bytes"] and shutil.disk_usage(OUT.parent).free >= LIMITS["disk_bytes"],
         "host resources")
    for pin in q["assets"]:
        exact(pin)


def write(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def run(q, digest):
    preflight(q)
    os.umask(0o077)
    OUT.mkdir(mode=0o700)
    write(OUT / "attempt.json", dict(request_sha256=digest, automatic_retry=False))
    start = time.monotonic()
    rows = []
    try:
        for index, (fold, arm) in enumerate(JOBS):
            scratch = OUT / f"{index:02d}_scratch"
            scratch.mkdir()
            env = dict(q["child_env"], A3R_PARENT=str(os.getpid()), HOME=str(scratch),
                       TMPDIR=str(scratch), XDG_CACHE_HOME=str(scratch), MPLCONFIGDIR=str(scratch))
            remain = LIMITS["wall_seconds"] - (time.monotonic() - start)
            need(remain > 0, "overall wall budget")
            write(OUT / f"{index:02d}_attempt.json", dict(fold=fold, arm=arm))
            with (OUT / f"{index:02d}.stdout").open("xb") as out, (OUT / f"{index:02d}.stderr").open("xb") as err:
                result = subprocess.run([sys.executable, "-I", "-S", "-B", __file__, digest, "--worker", str(index)],
                                        env=env, stdout=out, stderr=err,
                                        timeout=min(remain, LIMITS["unit_seconds"]))
            need(result.returncode == 0, f"{fold}/{arm} child exit {result.returncode}")
            rows_raw = [line[len(MARK):] for line in (OUT / f"{index:02d}.stdout").read_text(
                encoding="utf-8", errors="replace").splitlines() if line.startswith(MARK)]
            need(len(rows_raw) == 1, "unique child record")
            row = json.loads(rows_raw[0])
            need((row["fold"], row["arm"]) == (fold, arm), "worker assignment")
            write(OUT / f"{index:02d}_result.json", row)
            rows.append(row)
        total = {key: sum(row["counts"][key] for row in rows) for key in COUNTS}
        need(total == COUNTS, "final counts")
        write(OUT / "completion.json", dict(status="COMPLETE_PENDING_READONLY_AUDIT",
              request_sha256=digest, counts=total, elapsed=time.monotonic() - start, rows=rows))
    except Exception as exc:
        write(OUT / "failure.json", dict(request_sha256=digest, completed=len(rows), error=str(exc)))
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sha256")
    parser.add_argument("--worker", type=int, choices=range(len(JOBS)))
    args = parser.parse_args()
    path = STAGE / REQUEST
    raw = path.read_bytes()
    need(path.resolve() == path and hashlib.sha256(raw).hexdigest() == args.sha256, "request identity")
    q = json.loads(raw)
    validate(q)
    if args.worker is None:
        run(q, args.sha256)
        return
    need(os.environ.pop("A3R_PARENT", None) == str(os.getppid()), "worker parent")
    import resource

    fold, arm = JOBS[args.worker]
    if arm in ("M8", "T8"):
        row = mt_construct(q, fold, arm)
    elif arm == "Ada8-DN":
        row = ada_construct(q, fold)
    else:
        row = s8_construct(q, fold)
    counts = dict.fromkeys(COUNTS, 0)
    counts.update(construct=1, checkpoint_load=int(arm != "S8"))
    print(MARK + json.dumps(dict(fold=fold, arm=arm, counts=counts,
          host_peak_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024, **row),
          allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
