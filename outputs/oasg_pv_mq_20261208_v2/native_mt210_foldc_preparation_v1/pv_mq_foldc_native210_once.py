"""Single-attempt Fold C Native inference using the frozen P0 construction."""

import argparse
from contextlib import ExitStack
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import re
import shutil
import signal
import sys
import tarfile
import time

STAGE = Path("/tmp/pv_mq_native210_c_way2lg_v1")
OUTPUT = Path("/home/jovyan/pv_mq_native210_c_way2lg_v1")
REQUEST = "PV_MQ_MT_C_native210_request_v1.json"
ARMS = ("M8", "T8")
SEED = 2026120801
COUNTS = dict(forward=210, loss=0, backward=0, optimizer_step=0, bncal=0, scoring=0, tta=0, warmup=0)
DIAGNOSTICS = {"train__001__bilateral", "train__003__bilateral"}
TYPES = ("bilateral", "frontoorbital", "parietotemporal", "random_1", "random_2")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def exact(row):
    path = Path(row["path"])
    need(path.resolve(strict=True) == path and path.is_file()
         and path.stat().st_size == row["bytes"] and file_hash(path) == row["sha256"], f"file identity: {path}")
    return path


def source(name, record):
    path = exact(record)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_request(path, sha, stage=STAGE, output=OUTPUT):
    need(path == stage / REQUEST and path.resolve(strict=True) == path
         and re.fullmatch("[0-9a-f]{64}", sha) and path.stat().st_size < 256 * 1024, "request path")
    raw = path.read_bytes()
    need(digest(raw) == sha, "authorized full SHA256")
    q = json.loads(raw)
    verify_contract(q, stage, output)
    return q


def verify_contract(q, stage, output):
    need(q["schema"] == "PV_MQ_MT_C_NATIVE210_ONCE_V1" and q["stage"] == str(stage)
         and q["output"] == str(output) and q["fold"] == "C" and q["seed"] == SEED
         and q["arms"] == list(ARMS) and q["counts"] == COUNTS
         and q["precision"] == "FP32" and q["batch_size"] == 1 and q["label_access"] is False
         and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION" and q["automatic_retry"] is False
         and set(q["payload"]) == {"pv_mq_foldc_native210_once.py", "launch_pv_mq_foldc_native210_once.sh",
                                   "PV_MQ_MT_C_native210_scope_v1.json"}
         and q["limits"]["wall_s"] == 3300 and q["limits"]["max_output_bytes"] == 512 * 2**20,
         "request scope")


def read_scope(scope, root):
    rows = scope["inputs"]
    need(len(rows) == 105 and len({r["case_id"] for r in rows}) == 105
         and len({r["source_id"] for r in rows}) == 21, "105 ordered cases in 21 sources")
    for position, r in enumerate(rows):
        need(set(r) == {"case_id", "source_id", "input", "partial_array_sha256", "normalization", "n_input"}
             and set(r["input"]) == {"path", "bytes", "sha256"}
             and re.fullmatch("train:[0-9]{3}", r["source_id"])
             and r["case_id"] == f"train__{r['source_id'][6:]}__{TYPES[position % 5]}"
             and r["input"]["path"] == str(root / (r["case_id"] + "_8192.npz"))
             and r["n_input"] == 8192, f"unexpected input row: {position}")
        need(all(z["source_id"] == r["source_id"] for z in rows[position // 5 * 5:position // 5 * 5 + 5]),
             "source grouping")
    need(scope["cases"] == [r["case_id"] for r in rows] and DIAGNOSTICS <= set(scope["cases"]),
         "scope order and predetermined diagnostics")
    return rows


def read_partial(np, row):
    with np.load(exact(row["input"]), allow_pickle=False) as data:
        partial = np.ascontiguousarray(data["partial"])
    center = np.asarray(row["normalization"]["center"], dtype=np.float64)
    scale = float(row["normalization"]["scale"])
    need(center.shape == (3,) and np.isfinite(center).all() and np.isfinite(scale) and scale > 0,
         "invalid manifest-bound D-only normalization")
    need(partial.shape == (8192, 3) and partial.dtype == np.float32 and np.isfinite(partial).all()
         and digest(partial.tobytes()) == row["partial_array_sha256"], "frozen D8 array identity")
    return partial, center, scale


def memory_available():
    available = int(next(l.split()[1] for l in Path("/proc/meminfo").read_text().splitlines()
                         if l.startswith("MemAvailable:"))) * 1024
    for root in (Path("/sys/fs/cgroup"), Path("/sys/fs/cgroup/memory")):
        limit, used = ((root / "memory.max", root / "memory.current") if (root / "memory.max").is_file()
                       else (root / "memory.limit_in_bytes", root / "memory.usage_in_bytes"))
        if limit.is_file() and used.is_file():
            cap = limit.read_text().strip()
            if cap != "max":
                available = min(available, int(cap) - int(used.read_text()))
    return available


def verify_assets(q):
    path = exact(q["p0_request"])
    old = json.loads(path.read_bytes())
    need(old["hostname"] == q["hostname"] and old["device"] == q["device"]
         and old["uid"] == q["uid"] and old["python"] == q["python"]
         and old["payload"]["pv_mq_p0_once.py"] == q["p0_worker"], "P0 device and worker identity")
    p0 = source("pv_mq_native210_p0", q["p0_worker"])
    need(exact(q["python"]) == Path(sys.executable).resolve()
         and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, "isolated interpreter")
    for name, row in q["payload"].items():
        need(Path(name).name == name and row["path"] == str(STAGE / name), "payload path")
        exact(row)
    scope = json.loads(exact(q["payload"]["PV_MQ_MT_C_native210_scope_v1.json"]).read_bytes())
    rows = read_scope(scope, Path(q["input_root"]))
    need(set(q["checkpoints"]) == set(ARMS) and not os.path.lexists(OUTPUT)
         and all(p.resolve(strict=True) == p for p in (STAGE, OUTPUT.parent))
         and {str(p): p.stat().st_dev for p in (STAGE.parent, OUTPUT.parent)} == q["parent_devices"],
         "checkpoint arms, fresh target and mount")
    native, assets = p0.collect_native_assets(q)
    need(native["run"]["fold"] == "C" and native["implementation"]["oasg_entry"] == q["foldc_constructor"],
         "Fold C historical constructor binding")
    adapter = source("pv_mq_native210_foldc_adapter", q["foldc_adapter"])
    need(adapter.CONSTRUCTION == q["construction"]["run_identity"], "Fold C seed binding")
    for row in [*assets, old["payload"]["attention_8k.py"], q["observer"], *q["checkpoints"].values(),
                *(r["input"] for r in rows)]:
        exact(row)
    gpu = p0.device(q)
    mem = memory_available()
    need(mem >= q["limits"]["min_host_available_bytes"]
         and all(shutil.disk_usage(p).free >= q["limits"]["min_disk_bytes"] for p in (STAGE.parent, OUTPUT.parent)),
         "starting resource headroom")
    return p0, old, native, rows, adapter, dict(gpu=gpu, host_available_bytes=mem, dependency_count=len(assets), input_count=len(rows))


class Budget:
    def __init__(self, case_ids):
        self.order = [(arm, cid) for arm in ARMS for cid in case_ids]
        self.started = 0

    def claim(self, arm, case_id):
        need(self.started < len(self.order) and self.order[self.started] == (arm, case_id), "forward order/budget")
        self.started += 1


def load_final(torch, model, helper, pin, arm):
    with exact(pin).open("rb") as stream:
        checkpoint = torch.load(stream, map_location="cpu", weights_only=True)
    need(checkpoint["scq_prime_run_identity"] == {"variant": arm, "fold": "C", "seed": SEED}
         and checkpoint["updates"] == 3900 and checkpoint["epoch"] == 99
         and checkpoint["stage"] == "BCSP_INPUT_DENSITY_V1", "terminal checkpoint identity")
    model.load_state_dict(checkpoint["base_model"], strict=True)
    need(helper.state_sha(model) == pin["state_sha256"], "loaded persistent weight identity")


def observe(observer, model, x, diagnostic):
    base = model.base_model
    summary, arrays = {}, {}

    def record(name, value):
        import numpy as np
        a = value.detach().cpu().contiguous().numpy()
        need(name not in summary and np.isfinite(a).all(), f"trace identity: {name}")
        summary[name] = dict(dtype=str(a.dtype), shape=list(a.shape), sha256=digest(a.tobytes()))
        if diagnostic:
            arrays[name] = a.copy()

    with ExitStack() as hooks:
        hooks.callback(base.coarse_pred.register_forward_pre_hook(lambda _m, a: record("Z", a[0])).remove)
        for i, block in enumerate(base.decoder.blocks):
            hooks.callback(block.cond_ssm.register_forward_pre_hook(
                lambda _m, a, i=i: record(f"L{i}_sorted", a[0][:, 0::2, :])).remove)
        values = observer.observe_8k(model, x)
    record("F", values["memory"])
    for name in ("decoder", "fc_input"):
        record(name, values[name])
    need(len(summary) == 12 and summary["Z"]["shape"] == [1, 1024]
         and all(summary[f"L{i}_sorted"]["shape"] == [1, 256, 384] for i in range(8)),
         "F/Z/L trace contract")
    geometry = {name: values[key][0].numpy() for name, key in {
        "S": "anchors", "delta": "delta", "coarse": "coarse", "prediction": "dense", "child_offset": "relative",
        "fps512_index": "fps512", "fps256_index": "fps256", "fps256_input_rows": "fps256_input_rows",
        "query_order": "query_order", "inverse_query_order": "inverse_query_order", "memory_order": "memory_order",
        "self_knn": "self_knn", "cross_knn": "cross_knn"}.items()}
    geometry["fps512_xyz"] = x.detach().cpu().numpy()[0][geometry["fps512_index"]]
    geometry["fps256_xyz"] = x.detach().cpu().numpy()[0][geometry["fps256_input_rows"]]
    return {**geometry, **arrays}, summary


def emit(path, value):
    pending = path.with_suffix(path.suffix + ".partial")
    with pending.open("x", encoding="utf8") as stream:
        json.dump(value, stream, sort_keys=True, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    pending.rename(path)


def publish_array(np, path, values):
    pending = path.with_suffix(".partial")
    with pending.open("xb") as stream:
        np.savez(stream, **values)
        stream.flush()
        os.fsync(stream.fileno())
    pending.rename(path)
    return dict(name=path.name, bytes=path.stat().st_size, sha256=file_hash(path))


def add_guard(output, rows, checkpoints, input_root):
    allowed = {Path(r["input"]["path"]) for r in rows} | {Path(r["path"]) for r in checkpoints.values()}
    suffixes = {".npz", ".npy", ".pth", ".pt", ".ckpt", ".nrrd", ".nii", ".stl", ".ply", ".safetensors"}

    def boundary(event, args):
        if event == "open" and not isinstance(args[0], int):
            path = Path(os.fsdecode(args[0])).absolute()
            real = path.resolve()
            if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC):
                need(output in real.parents, f"write outside output: {path}")
            if (input_root in real.parents or path.suffix.lower() in suffixes or path.name.endswith(".nii.gz")):
                need(path == real and (path in allowed or output in real.parents), f"array outside scope: {path}")

    sys.addaudithook(boundary)


def run(q, sha, p0, old, native, rows, adapter, readiness):
    import resource

    output = OUTPUT
    output.mkdir(mode=0o700)
    budget = Budget([r["case_id"] for r in rows])
    since = time.monotonic()
    evidence = dict(status="FAILED", request_sha256=sha, readiness=readiness, arms={}, committed=0)
    members, audit_rows = [], []

    def terminate(_sig, _frame):
        raise TimeoutError("Native run wall timeout")

    signal.signal(signal.SIGTERM, terminate)
    try:
        for name in ("tmp", "cache", "triton", "mpl", "hf", "predictions"):
            (output / name).mkdir(mode=0o700)
        os.environ.update(CUDA_VISIBLE_DEVICES=q["device"]["uuid"], CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", MPLBACKEND="Agg",
                          OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2",
                          TMPDIR=str(output / "tmp"), XDG_CACHE_HOME=str(output / "cache"),
                          TRITON_CACHE_DIR=str(output / "triton"), MPLCONFIGDIR=str(output / "mpl"),
                          HF_HOME=str(output / "hf"))
        add_guard(output, rows, q["checkpoints"], Path(q["input_root"]).parent)
        torch, np, helper, mods, builder, attention, backend = adapter.prepare_modules(p0, native, STAGE, old)
        observer = p0.source("pv_mq_native_observer", q["observer"])
        need(torch.cuda.is_available() and torch.cuda.device_count() == 1, "single GPU")
        torch.cuda.set_device(0)
        helper.configure_numeric(torch)
        evidence["backend"] = backend
        payload_bytes = 0

        def resources():
            reserved = torch.cuda.max_memory_reserved()
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
            need(time.monotonic() - since < q["limits"]["wall_s"] - 30
                 and reserved <= q["limits"]["peak_reserved_bytes"] and rss <= q["limits"]["max_rss_bytes"]
                 and 2 * payload_bytes < q["limits"]["max_output_bytes"], "runtime resource bound")
            return reserved, rss

        with helper.rng_preserved(torch, np, cuda=True, evidence=evidence):
            for arm in ARMS:
                with helper.rng_preserved(torch, np, cuda=True, evidence=evidence["arms"].setdefault(arm, {})):
                    random.seed(SEED)
                    np.random.seed(SEED)
                    torch.manual_seed(SEED)
                    model, proof = mods["oasg_entry"].construct(dict(variant="A", fold="C", seed=SEED), builder,
                        native["initialization"], np=np, prime=mods["prime_entry"], seeded=mods["prime_seeded_parent"],
                        lqi=mods["lqi_factory"], scq=mods["scq_factory"])
                    helper.validate_model(model)
                    need(proof == q["construction"], "frozen shell")
                    if arm == "T8":
                        prior = {k: model.get_submodule(k) for k in p0.PREFIXES}
                        attention.attention_arm(model)
                        need(len(prior) == 22 and all(prior[k] is not model.get_submodule(k)
                             and type(model.get_submodule(k)) is attention.SDPA
                             and model.get_submodule(k).causal == k.endswith(".cond_ssm") for k in prior),
                             "22 frozen T8 attention replacements")
                        del prior
                    load_final(torch, model, helper, q["checkpoints"][arm], arm)
                    model.eval().cuda()
                    state = helper.state_sha(model)
                    evidence["arms"][arm]["state_before"] = state
                    torch.cuda.reset_peak_memory_stats()
                    for r in rows:
                        partial, center, scale = read_partial(np, r)
                        x = torch.from_numpy(partial).unsqueeze(0).cuda()
                        record = dict(arm=arm, case_id=r["case_id"], source_id=r["source_id"],
                                      input_sha256=r["input"]["sha256"], partial_array_sha256=r["partial_array_sha256"])
                        resources()
                        start = time.monotonic()
                        with helper.rng_preserved(torch, np, cuda=True, evidence=record):
                            budget.claim(arm, r["case_id"])
                            geometry, trace = observe(observer, model, x, r["case_id"] in DIAGNOSTICS)
                            torch.cuda.synchronize()
                        record["instrumented_forward_seconds"] = time.monotonic() - start
                        record["trace"] = trace
                        record["memory_reserved_bytes"], record["host_rss_peak_bytes"] = resources()
                        file = output / "predictions" / f"{arm}__{r['case_id']}.npz"
                        member = publish_array(np, file, dict(**geometry, center=center, scale=scale))
                        payload_bytes += member["bytes"]
                        resources()
                        members.append(member)
                        audit_rows.append(dict(record, member=member))
                        emit(output / "predictions" / f"{arm}__{r['case_id']}.json", audit_rows[-1])
                        evidence["committed"] += 1
                    state_after = helper.state_sha(model)
                    clean = all(param.grad is None for param in model.parameters())
                    evidence["arms"][arm].update(state_after=state_after, gradients_absent=clean)
                    need(state == state_after == q["checkpoints"][arm]["state_sha256"] and clean, "arm state or gradient changed")
                    del model
                    torch.cuda.empty_cache()
        need(budget.started == evidence["committed"] == COUNTS["forward"], "complete prediction counts")
        summary = output / "prediction_manifest.json"
        emit(summary, dict(rows=audit_rows, counts=COUNTS))
        archive = output / "predictions.tar.gz"
        pending_archive = output / "predictions.tar.gz.partial"
        with tarfile.open(pending_archive, "x:gz", compresslevel=1) as bundle:
            bundle.add(summary, arcname=summary.name, recursive=False)
            for member in members:
                bundle.add(output / "predictions" / member["name"], arcname=member["name"], recursive=False)
        used = sum(p.stat().st_size for p in output.rglob("*") if p.is_file())
        need(used < q["limits"]["max_output_bytes"] - 1024 * 1024, "final output size")
        pending_archive.rename(archive)
        evidence.update(status="COMPLETE_PENDING_READONLY_AUDIT", counts=COUNTS,
                        archive=dict(bytes=archive.stat().st_size, sha256=file_hash(archive)),
                        manifest_sha256=file_hash(summary), archived_member_count=len(members) + 1)
        with (output / "predictions.tar.gz.sha256").open("x", encoding="ascii") as stream:
            stream.write(f"{evidence['archive']['sha256']}  {archive.name}\n")
    except BaseException as exc:
        evidence["status"] = "FAILED"
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        evidence["attempted_forwards"] = budget.started
        evidence["wall_seconds"] = time.monotonic() - since
        emit(output / "completion.json", evidence)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("request", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    q = read_request(args.request, args.sha256)
    bound = verify_assets(q)
    if args.preflight_only:
        print(json.dumps(bound[-1], sort_keys=True))
    else:
        run(q, args.sha256, *bound)


if __name__ == "__main__":
    main()
