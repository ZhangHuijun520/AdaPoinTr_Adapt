"""Bounded paired terminal-checkpoint resource measurements for PV-MQ."""

import argparse
from collections import Counter
from contextlib import ExitStack
import gc
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import time
from unittest.mock import patch

STAGE = "/tmp/pv_mq_resource_c_way2lg_v1"
OUTPUT = "/home/jovyan/pv_mq_resource_c_way2lg_v1"
ENTRY = "pv_mq_resource_c_once.py"
LAUNCH = "launch_pv_mq_resource_c_once.sh"
REQUEST = "PV_MQ_MT_C_resource_request_v1.json"
SEED = 2026120801
ARMS = ("M8", "T8")
CASES = ("train__000__bilateral", "train__006__bilateral", "train__018__bilateral")
PHASES = {"NET-HOT": (30, 100), "E2E-WARM": (10, 30), "F+B": (5, 20), "TRAIN-STEP": (5, 20)}
PER_ARM = {"NET-HOT": 780, "E2E-WARM": 240, "COLD": 3, "F+B": 25, "TRAIN-STEP": 25, "DISPATCH": 1}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def exact(pin):
    path = Path(pin["path"])
    need(path.resolve(strict=True) == path and path.is_file()
         and path.stat().st_size == pin["bytes"], f"path or size: {path}")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    need(h.hexdigest() == pin["sha256"], f"asset SHA256: {path}")
    return path


def source(name, pin):
    path = exact(pin)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    exec(compile(path.read_bytes(), str(path), "exec"), vars(mod))
    return mod


def read_request(path, digest, stage=STAGE, output=OUTPUT):
    need(path == Path(stage) / REQUEST and path.resolve(strict=True) == path and path.stat().st_size < 65536
         and re.fullmatch("[0-9a-f]{64}", digest), "frozen request path/hash syntax")
    raw = path.read_bytes()
    need(sha(raw) == digest, "authorized request SHA256")
    q = json.loads(raw)
    need(q["schema"] == "PV_MQ_MT_C_RESOURCE_ONCE_V1" and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION"
         and q["stage"] == stage and q["output"] == output and q["fold"] == "C" and q["seed"] == SEED
         and q["arms"] == list(ARMS) and q["cases"] == list(CASES)
         and q["per_arm_calls"] == PER_ARM and q["updates_per_arm"] == 25
         and q["schedule"] == expected_schedule() and q["automatic_retry"] is False
         and q["limits"]["wall_s"] == 3300 and
         q["input_scope_sha256"] == "e3f039207823730d2f86ccba0dcc613078abaee24f4c05578a3bfd4b3b96a692" and
         q["readiness_sha256"] == "ed110a19b7394262299a6ad403118c5849474e691884580eb88a533cd15986e8" and set(q["payload"]) == {ENTRY, LAUNCH}, "frozen measurement scope")
    return q


def expected_schedule():
    return [[case, index, list(order)] for case in CASES for index, order in enumerate((ARMS, ARMS[::-1]), 1)]


def available_host():
    memory = Path("/sys/fs/cgroup/memory")
    return int((memory / "memory.limit_in_bytes").read_text()) - int((memory / "memory.usage_in_bytes").read_text())


def preflight(q, *, fresh=True):
    p0 = source("pv_mq_resource_p0", q["p0_worker"])
    old = json.loads(exact(q["p0_request"]).read_bytes())
    need(all(old[k] == q[k] for k in ("device", "hostname", "uid", "python"))
         and old["payload"]["pv_mq_p0_once.py"] == q["p0_worker"], "P0 binding")
    for name, asset in q["payload"].items():
        need(asset["path"] == q["stage"] + "/" + name, "payload mapping")
        exact(asset)
    need(exact(q["python"]) == Path(sys.executable).resolve()
         and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, "isolated interpreter")
    out = Path(q["output"])
    parents = (Path(q["stage"]).parent, out.parent)
    need((not os.path.lexists(out) if fresh else out.is_dir() and out.resolve(strict=True) == out)
         and Path(q["stage"]).resolve(strict=True) == Path(q["stage"])
         and all(p.resolve(strict=True) == p and shutil.disk_usage(p).free >= q["limits"]["min_disk_bytes"] for p in parents)
         and {str(p): p.stat().st_dev for p in parents} == q["parent_devices"], "targets and disk")
    gpu = p0.device(q)
    mem = available_host()
    need(mem >= q["limits"]["min_host_available_bytes"], "host headroom")
    native, assets = p0.collect_native_assets(q)
    need(native["run"]["fold"] == "C" and native["implementation"]["oasg_entry"] == q["foldc_constructor"]
         and all(native[k] == q["batch"][k] for k in ("data_root", "order", "point_manifest")), "Fold C historical training source")
    exact(q["foldc_adapter"])
    pins = [*assets, old["payload"]["attention_8k.py"], q["historical_train_request"], q["batch"]["order"],
            q["batch"]["point_manifest"], *q["batch"]["cases"], *q["checkpoints"].values(), *q["inputs"]]
    for pin in pins:
        exact(pin)
    return p0, old, native, dict(gpu=gpu, host_available_bytes=mem, reused_assets=len({p["path"] for p in pins}) + 3)


def emit(path, value):
    temp = path.with_suffix(path.suffix + ".partial")
    with temp.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(value, stream, sort_keys=True, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    temp.rename(path)


def install_guard(q):
    out = Path(q["output"])
    allowed = {Path(p["path"]) for p in q["inputs"] + q["batch"]["cases"] + list(q["checkpoints"].values())}
    protected = {".npz", ".npy", ".pth", ".pt", ".ckpt", ".nrrd", ".nii", ".stl", ".ply", ".safetensors"}

    def boundary(event, args):
        if event != "open" or isinstance(args[0], int):
            return
        path = Path(os.fsdecode(args[0])).absolute()
        resolved = path.resolve()
        if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC):
            need(out in resolved.parents and path.suffix.lower() not in protected, "write outside disposable measurement output")
        if path.suffix.lower() in protected or path.name.endswith(".nii.gz"):
            need(path == resolved and path in allowed, "read outside approved point and checkpoint files")

    sys.addaudithook(boundary)


def prepare(q, p0, old, native):
    torch, np, helper, mods, builder, attention, backend = source("pv_mq_resource_foldc_adapter", q["foldc_adapter"]).prepare_modules(p0, native, Path(q["stage"]), old)
    need(torch.cuda.is_available() and torch.cuda.device_count() == 1, "one CUDA card")
    torch.cuda.set_device(0)
    helper.configure_numeric(torch)
    return torch, np, helper, mods, builder, attention, backend


def build(q, env, native, arm):
    torch, np, helper, mods, builder, attention, _ = env
    runtime = mods["training_runtime"]
    model, proof = mods["oasg_entry"].construct(dict(variant="A", fold="C", seed=SEED), builder,
        native["initialization"], np=np, prime=mods["prime_entry"], seeded=mods["prime_seeded_parent"],
        lqi=mods["lqi_factory"], scq=mods["scq_factory"])
    need(proof == q["construction"], "frozen constructor")
    helper.validate_model(model)
    if arm == "T8":
        attention.attention_arm(model)
    return model, runtime


def load_terminal(torch, helper, q, model, arm, *, optimizer=None):
    with open(q["checkpoints"][arm]["path"], "rb") as f:
        done = torch.load(f, map_location="cpu", weights_only=True)
    need(done["epoch"] == 99 and done["updates"] == 3900
         and done["scq_prime_run_identity"] == dict(variant=arm, fold="C", seed=SEED)
         and done["stage"] == "BCSP_INPUT_DENSITY_V1", "frozen terminal identity")
    model.load_state_dict(done["base_model"], strict=True)
    need(helper.state_sha(model) == q["checkpoints"][arm]["state_sha256"], "terminal model state")
    return done["optimizer"] if optimizer else None


def load_points(np, pin):
    with np.load(pin["path"], allow_pickle=False) as f:
        v = np.ascontiguousarray(f["partial"])
    need(v.shape == (8192, 3) and v.dtype == np.float32 and np.isfinite(v).all()
         and sha(v.tobytes()) == pin["partial_sha256"], "frozen D8")
    center = np.asarray(pin["normalization"]["center"], dtype=np.float64)
    scale = pin["normalization"]["scale"]
    world = v.astype(np.float64) * scale + center
    need(np.array_equal(v, normalize(np, world, center, scale)), "CPU transform replay")
    return v, world, center, scale


def normalize(np, world, center, scale):
    return np.ascontiguousarray((world - center) / scale, dtype=np.float32)


def measure(torch, operation, *, event_only=False):
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    base_a, base_r = torch.cuda.memory_allocated(), torch.cuda.memory_reserved()
    if event_only:
        start, stop = (torch.cuda.Event(enable_timing=True) for _ in range(2))
    t0 = time.perf_counter()
    if event_only:
        start.record()
    value = operation()
    if event_only:
        stop.record()
    torch.cuda.synchronize()
    elapsed = (time.perf_counter() - t0) * 1000
    peak_a, peak_r = torch.cuda.max_memory_allocated(), torch.cuda.max_memory_reserved()
    return value, dict(host_ms=elapsed, cuda_ms=start.elapsed_time(stop) if event_only else None,
                       base_allocated=base_a, base_reserved=base_r, peak_allocated=peak_a, peak_reserved=peak_r,
                       added_allocated=peak_a - base_a, added_reserved=peak_r - base_r)


def check_prediction(torch, values):
    need([tuple(v.shape) for v in values] == [(1, 256, 3), (1, 8192, 3)]
         and all(v.dtype == torch.float32 and bool(torch.isfinite(v).all()) for v in values), "finite Native output")


def mixer_dispatch(torch, model, x, arm, p0, attention):
    modules = [model.get_submodule(name) for name in p0.PREFIXES]
    shapes = []
    sdpa_calls = []

    def tap(index, args):
        value = args[0]
        shapes.append(dict(location=p0.PREFIXES[index], shape=list(value.shape), stride=list(value.stride()),
                           dtype=str(value.dtype), causal=getattr(modules[index], "causal", None)))

    original_sdpa = attention.scaled_dot_product_attention

    def sdpa(query, key, value, **kwargs):
        sdpa_calls.append(dict(q_shape=list(query.shape), q_stride=list(query.stride()),
                               k_stride=list(key.stride()), v_stride=list(value.stride()),
                               dtype=str(query.dtype), causal=kwargs["is_causal"]))
        return original_sdpa(query, key, value, **kwargs)

    with ExitStack() as hooks, torch.inference_mode():
        for i, module in enumerate(modules):
            hooks.callback(module.register_forward_pre_hook(lambda _m, a, i=i: tap(i, a)).remove)
        if arm == "T8":
            hooks.enter_context(patch.object(attention, "scaled_dot_product_attention", sdpa))
        with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU]) as profile:
            output = model(x)
            torch.cuda.synchronize()
    check_prediction(torch, output)
    events = sorted(e.key for e in profile.key_averages() if any(t in e.key.lower() for t in
                    ("mamba", "selective_scan", "scaled_dot_product", "flash_attention", "efficient_attention")))
    need(len(shapes) == (36 if arm == "M8" else 22) and any(
        ("selective_scan" in e.lower() or "mamba" in e.lower()) if arm == "M8" else "_scaled_dot_product_" in e
        for e in events), "actual mixer dispatch")
    need(len(sdpa_calls) == (22 if arm == "T8" else 0), "recorded SDPA calls")
    return dict(events=events, calls=shapes, sdpa_calls=sdpa_calls)


def infer_session(q, env, native, journal, phase, case, session, arm, pin):
    torch, np, helper, *_ = env
    model, _ = build(q, env, native, arm)
    load_terminal(torch, helper, q, model, arm)
    model.cuda().eval()
    partial, world, center, scale = load_points(np, pin)
    resident = torch.from_numpy(partial).unsqueeze(0).cuda() if phase == "NET-HOT" else None
    warm, official = PHASES[phase]

    def net():
        return model(resident)

    def e2e():
        x = torch.from_numpy(normalize(np, world, center, scale)).unsqueeze(0).cuda()
        return tuple(y.cpu() for y in model(x))

    with helper.rng_preserved(torch, np, cuda=True), torch.inference_mode():
        for i in range(warm + official):
            journal.claim(phase, arm)
            result, speed = measure(torch, net if resident is not None else e2e, event_only=resident is not None)
            journal.row(dict(phase=phase, arm=arm, case_id=case, session=session, index=i + 1,
                             warmup=i < warm, **speed))
            check_prediction(torch, result)
            del result
    need(helper.state_sha(model) == q["checkpoints"][arm]["state_sha256"]
         and all(p.grad is None for p in model.parameters()), "eval state remained fixed")


def train_phase(q, env, native, journal, phase, arm, batch):
    torch, np, helper, *_ = env
    model, runtime = build(q, env, native, arm)
    train_step = phase == "TRAIN-STEP"
    opt_state = load_terminal(torch, helper, q, model, arm, optimizer=train_step)
    model.cuda().train()
    runtime.set_bn_momentum(model, 99)
    optimizer = runtime.make_optimizer(model) if train_step else None
    if train_step:
        optimizer.load_state_dict(opt_state)
        need(len(optimizer.state) == q["optimizer_slots"][arm]
             and all(int(s["step"]) == 3900 and s["exp_avg"].is_cuda and s["exp_avg_sq"].is_cuda
                     for s in optimizer.state.values()), "restored AdamW slots")
    del opt_state
    bn = [m for m in model.modules() if isinstance(m, torch.nn.modules.batchnorm._BatchNorm)]
    need(len(bn) == 1 and int(bn[0].num_batches_tracked) == 3900, "terminal BN")
    saved_bn = {k: v.detach().clone() for k, v in bn[0].named_buffers()} if not train_step else None
    x, y = (v.cuda() for v in batch)
    warm, official = PHASES[phase]

    def operation():
        if train_step:
            optimizer.zero_grad(set_to_none=True)
        ret = model(x)
        denoise, recon = model.get_loss(ret, y, 0, partial=x)
        loss = denoise + recon
        need(torch.isfinite(loss).all().item(), "finite loss")
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 10, error_if_nonfinite=True) if train_step else None
        if train_step:
            optimizer.step()
        return loss.detach(), denoise.detach(), norm

    with helper.rng_preserved(torch, np, cuda=True):
        random.seed(SEED)
        np.random.seed(SEED)
        torch.manual_seed(SEED)
        for i in range(warm + official):
            if not train_step:
                model.zero_grad(set_to_none=True)
            journal.claim(phase, arm)
            result, speed = measure(torch, operation)
            loss, denoise, norm = result
            need(denoise.item() == 0 and loss.item() > 0 and
                 (norm is None or math.isfinite(norm.item())), "original Chamfer and finite gradient")
            journal.row(dict(phase=phase, arm=arm, index=i + 1, warmup=i < warm,
                             loss=loss.item(), clip_norm=None if norm is None else norm.item(),
                             updated_disposable_copy=train_step, **speed))
        model.zero_grad(set_to_none=True)
    need(int(bn[0].num_batches_tracked) == 3925, "25 training-mode BN uses")
    if saved_bn is not None:
        with torch.no_grad():
            for key, value in saved_bn.items():
                getattr(bn[0], key).copy_(value)
    after = helper.state_sha(model)
    need(int(bn[0].num_batches_tracked) == (3925 if train_step else 3900)
         and (after != q["checkpoints"][arm]["state_sha256"] if train_step else
              after == q["checkpoints"][arm]["state_sha256"]), "terminal-state isolation")
    if train_step:
        need(all(int(s["step"]) == 3925 for s in optimizer.state.values()), "25 disposable optimizer updates")
    return dict(final_copy_state=after, restored_optimizer_slots=len(optimizer.state) if train_step else 0,
                optimizer_first_allocation="preloaded terminal AdamW state" if train_step else "not used")


class Journal:
    def __init__(self, stream, q, resource, start):
        self.stream, self.q, self.resource, self.start = stream, q, resource, start
        self.counts = Counter()

    def claim(self, phase, arm):
        need(time.monotonic() - self.start < self.q["limits"]["wall_s"] - 30, "wall budget")
        need(self.counts[phase, arm] < PER_ARM[phase], "call budget")
        self.counts[phase, arm] += 1

    def row(self, row):
        q = self.q
        need(self.resource.getrusage(self.resource.RUSAGE_SELF).ru_maxrss * 1024 <= q["limits"]["max_rss_bytes"],
             "host RSS bound")
        if "peak_reserved" in row:
            need(0 < row["host_ms"] and row["peak_allocated"] <= row["peak_reserved"]
                 <= q["limits"]["peak_reserved_bytes"], "CUDA resource bound")
        self.stream.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
        self.stream.flush()

def cold(q, prebound, arm, case):
    """New process, warm OS file cache, first model forward."""
    p0, old, native, _ = prebound
    install_guard(q)
    boot_start = time.perf_counter()
    env = prepare(q, p0, old, native)
    torch, np, helper, *_ = env
    prepared = time.perf_counter()
    model, _ = build(q, env, native, arm)
    built = time.perf_counter()
    load_terminal(torch, helper, q, model, arm)
    loaded = time.perf_counter()
    pin = q["inputs"][CASES.index(case)]
    partial, *_ = load_points(np, pin)
    model.cuda().eval()
    x = torch.from_numpy(partial).unsqueeze(0).cuda()
    torch.cuda.synchronize()
    ready = time.perf_counter()
    with helper.rng_preserved(torch, np, cuda=True), torch.inference_mode():
        output, speed = measure(torch, lambda: model(x), event_only=True)
        check_prediction(torch, output)
    need(helper.state_sha(model) == q["checkpoints"][arm]["state_sha256"], "cold terminal state")
    return dict(phase="COLD", arm=arm, case_id=case, cold_policy="new process after streaming hash; warm OS page cache",
                runtime_setup_ms=1000 * (prepared - boot_start), construction_ms=1000 * (built - prepared),
                checkpoint_read_load_verify_ms=1000 * (loaded - built), input_and_model_h2d_ms=1000 * (ready - loaded),
                **speed)


def run(q, digest, prebound, request_path):
    import resource
    import signal

    p0, old, native, readiness = prebound
    out = Path(q["output"])
    out.mkdir(mode=0o700)
    start = time.monotonic()
    receipt = dict(status="FAILED", request_sha256=digest, readiness=readiness, training_copies={}, dispatch={})

    def terminate(_signal, _frame):
        raise TimeoutError("resource launcher hard wall budget")

    signal.signal(signal.SIGTERM, terminate)
    journal = None
    try:
        for leaf in ("tmp", "cache", "triton", "mpl", "hf"):
            (out / leaf).mkdir(mode=0o700)
        os.environ.update(CUDA_VISIBLE_DEVICES=q["device"]["uuid"], CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", MPLBACKEND="Agg",
                          OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2",
                          TMPDIR=str(out / "tmp"), XDG_CACHE_HOME=str(out / "cache"), TRITON_CACHE_DIR=str(out / "triton"),
                          MPLCONFIGDIR=str(out / "mpl"), HF_HOME=str(out / "hf"))
        install_guard(q)
        emit(out / "attempt.json", dict(request_sha256=digest, automatic_retry=False, owner_pid=os.getpid()))
        with (out / "measurements.jsonl").open("x", encoding="utf8", newline="\n") as stream:
            journal = Journal(stream, q, resource, start)
            for case, session, order in q["schedule"]:
                if session != 1:
                    continue
                # Balance the cold arm order across the three predetermined cases.
                for arm in (order if CASES.index(case) % 2 == 0 else order[::-1]):
                    budget = q["limits"]["wall_s"] - (time.monotonic() - start) - 20
                    journal.claim("COLD", arm)
                    wall = time.perf_counter()
                    call = [sys.executable, "-I", "-S", "-B", "-u", __file__, str(request_path), digest, "--cold", arm, case]
                    proc = subprocess.run(call, capture_output=True, text=True, timeout=min(180, budget))
                    if proc.returncode != 0:
                        raise RuntimeError(f"cold subprocess {arm} {case}: {proc.stderr[-3000:]}")
                    record = json.loads(proc.stdout.splitlines()[-1])
                    record["parent_subprocess_wall_ms"] = (time.perf_counter() - wall) * 1000
                    need(record["arm"] == arm and record["case_id"] == case, "cold process identity")
                    journal.row(record)
            env = prepare(q, p0, old, native)
            torch, np, helper, mods, _, attention, backend = env
            receipt["backend"] = backend
            pins = {pin["case_id"]: pin for pin in q["inputs"]}

            def clean():
                gc.collect()
                torch.cuda.empty_cache()

            with helper.rng_preserved(torch, np, cuda=True, evidence=receipt.setdefault("rng", {})):
                for case, session, order in q["schedule"]:
                    for phase in ("NET-HOT", "E2E-WARM"):
                        for arm in order:
                            infer_session(q, env, native, journal, phase, case, session, arm, pins[case])
                            clean()
                x, y = p0.load_batch(q, np, mods["training_runtime"])
                for value, key in ((x, "d8_stack_sha256"), (y, "g8_stack_sha256")):
                    need(sha(value.numpy().tobytes(order="C")) == q["batch"][key], "Fold C stacked batch bytes")
                for phase in ("F+B", "TRAIN-STEP"):
                    for arm in ARMS:
                        receipt["training_copies"][f"{phase}:{arm}"] = train_phase(q, env, native, journal, phase, arm, (x, y))
                        clean()
                for arm in ARMS:
                    model, _ = build(q, env, native, arm)
                    load_terminal(torch, helper, q, model, arm)
                    model.cuda().eval()
                    partial, *_ = load_points(np, pins[CASES[0]])
                    journal.claim("DISPATCH", arm)
                    with helper.rng_preserved(torch, np, cuda=True):
                        receipt["dispatch"][arm] = mixer_dispatch(
                            torch, model, torch.from_numpy(partial).unsqueeze(0).cuda(), arm, p0, attention)
                    need(helper.state_sha(model) == q["checkpoints"][arm]["state_sha256"], "dispatch state")
                    del model
                    clean()
            need(all(journal.counts[phase, arm] == n for phase, n in PER_ARM.items() for arm in ARMS),
                 "complete measurement call counts")
        for pin in q["checkpoints"].values():
            exact(pin)
        receipt["saved_train_wall_seconds"] = q["saved_train_wall_seconds"]
        receipt["measurements_sha256"] = sha((out / "measurements.jsonl").read_bytes())
        receipt["status"] = "COMPLETE_PENDING_READONLY_AUDIT"
    except BaseException as err:
        receipt["error"] = f"{type(err).__name__}: {err}"
        raise
    finally:
        receipt["wall_seconds"] = time.monotonic() - start
        receipt["calls_by_arm"] = {arm: {phase: journal.counts[phase, arm] if journal else 0 for phase in PER_ARM}
                                   for arm in ARMS}
        emit(out / "completion.json", receipt)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("request", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--cold", nargs=2)
    args = parser.parse_args()
    q = read_request(args.request, args.sha256)
    if args.cold:
        arm, case = args.cold
        owner = json.loads((Path(q["output"]) / "attempt.json").read_bytes())
        need(arm in ARMS and case in CASES and owner["request_sha256"] == args.sha256
             and owner["owner_pid"] == os.getppid() and not args.preflight_only, "cold child control")
        # Parent has checked all hashes. Fresh process intentionally includes its own native import and loader.
        p0 = source("pv_mq_resource_p0", q["p0_worker"])
        old = json.loads(exact(q["p0_request"]).read_bytes())
        native, _ = p0.collect_native_assets(q)
        print(json.dumps(cold(q, (p0, old, native, None), arm, case), allow_nan=False))
    else:
        prebound = preflight(q)
        if args.preflight_only:
            print(json.dumps(prebound[-1]))
        else:
            run(q, args.sha256, prebound, args.request)


if __name__ == "__main__":
    main()
