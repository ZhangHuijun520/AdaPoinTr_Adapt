"""Single-use PV-MQ P0 worker. The CPU contract exercises this worker's loader and seed binding."""
import argparse
import ast
import gc
import hashlib
import importlib.util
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

SEED = 2026120801
COUNTS = {"forward": 2, "loss": 2, "backward": 2, "optimizer_step": 0}
PREFIXES = tuple(f"base_model.encoder.blocks.blocks.{i}.attn.mixer" for i in range(6)) + tuple(
    f"base_model.decoder.blocks.{i}.{kind}" for i in range(8) for kind in ("self_ssm", "cond_ssm"))


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def exact(record):
    p = Path(record["path"])
    need(p.is_absolute() and p.resolve(strict=True) == p and p.is_file(), f"path: {p}")
    with p.open("rb") as stream:
        value = hashlib.file_digest(stream, "sha256").hexdigest() if sys.version_info >= (3, 11) else stream_sha(stream)
    need(p.stat().st_size == record["bytes"] and value == record["sha256"], f"bytes or SHA256: {p}")
    return p


def stream_sha(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()


def source(name, binding):
    p = exact(binding)
    need(name not in sys.modules, f"preloaded module: {name}")
    spec = importlib.util.spec_from_file_location(name, p)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    exec(compile(p.read_bytes(), str(p), "exec", dont_inherit=True), vars(module))
    return module


def bind_seed(module, role):
    if role == "oasg_entry":
        need(module.TRAIN_SEED == 2026112102, "OASG seed2 guard")
        module.TRAIN_SEED = SEED
    elif role == "prime_entry":
        need(module.SEEDS == (2026112101, 2026112102), "PRIME seed guard")
        module.SEEDS = (*module.SEEDS, SEED)
    elif role == "prime_seeded_parent":
        path = Path(module.__file__)
        [node] = [n for n in ast.parse(path.read_bytes()).body if isinstance(n, ast.FunctionDef) and n.name == "_build"]
        [gate] = [n for n in ast.walk(node.body[0]) if isinstance(n, ast.Tuple)
                  and ast.literal_eval(n) == (2026112101, 2026112102)]
        gate.elts.append(ast.Constant(SEED))
        exec(compile(ast.fix_missing_locations(ast.Module([node], [])), str(path), "exec"), vars(module))
    return module


def load_batch(q, np, runtime):
    mesh = q["batch"]
    rows = [json.loads(line) for line in exact(mesh["point_manifest"]).read_bytes().splitlines()]
    indexed = {r["case_id"]: r for r in rows}
    order = json.loads(exact(mesh["order"]).read_bytes())
    ids = order["case_ids"]
    ordered = order["epochs"][0]["batches"][2]
    need(len(rows) == len(indexed) and len(ids) == len(set(ids)) == 315
         and order["epochs"][0]["epoch"] == 0 and ordered == [r["case_id"] for r in mesh["cases"]]
         and len(ordered) == len(set(ordered)) == 8, "historical Fold D third batch")
    record_rows = [indexed[cid] for cid in ids]
    sources = sorted({r["source_id"] for r in record_rows})
    need(not set(mesh["sealed_cases"]).intersection(ordered)
         and not set(mesh["sealed_sources"]).intersection(indexed[cid]["source_id"] for cid in ordered),
         "BR-HO intersection")
    root = Path(mesh["data_root"])
    for r in mesh["cases"]:
        meta = indexed[r["case_id"]]
        need(root / meta["point_path"] == Path(r["path"]) and meta["sha256"] == r["sha256"]
             and meta["target_array_sha256"] == r["target_sha256"], "historical loader record identity")
        exact(r)
    dataset = runtime.BCSPDataset(root, record_rows, sources, 8192)
    # Keep the historical runtime's sampler, workers and collator, exposing only one batch.
    narrowed = {"case_ids": ids, "epochs": [{"epoch": 0, "batches": [ordered]}]}
    [batch] = list(runtime.make_loader(dataset, narrowed, 0))
    partial, implant, actual_ids, actual_sources = batch
    need(list(actual_ids) == ordered and list(actual_sources) == [indexed[c]["source_id"] for c in ordered],
         "loader changed row order")
    for i, r in enumerate(mesh["cases"]):
        for value, field in ((partial[i], "partial_sha256"), (implant[i], "target_sha256")):
            array = value.numpy()
            need(array.shape == (8192, 3) and array.dtype == np.float32 and np.isfinite(array).all()
                 and digest(array.tobytes()) == r[field], f"loader row bytes: {actual_ids[i]} {field}")
    return partial, implant


def collect_native_assets(q):
    native = json.loads(exact(q["historical_train_request"]).read_bytes())
    assets = [native[k] for k in ("parent_scope", "static_config", "initialization")]
    assets += native["dependencies"] + native["provider"] + list(native["implementation"].values())
    scope = json.loads(exact(native["parent_scope"]).read_bytes())["bindings"]
    root = Path(native["model_root"])
    assets += [dict(r, path=str(root / r["relative_target"])) for r in scope["candidate"]]
    assets += [dict(r, path=str(root / r["relative_path"])) for r in scope["isolated_model_project_sources"]]
    assets.append(dict(scope["base_config"], path=str(root / "base_model.yaml")))
    return native, assets


def backend(native):
    import torch
    import numpy as np
    import timm
    import mamba_ssm
    import selective_scan_cuda
    import causal_conv1d_cuda
    import pointnet2_ops._ext as pointnet

    modules = (selective_scan_cuda, causal_conv1d_cuda, pointnet)
    allowed = {r["path"] for r in native["dependencies"] + native["provider"]}
    paths = [str(Path(m.__file__).resolve()) for m in modules]
    need(set(paths) <= allowed and importlib.util.find_spec("chamfer") is None, "native backend drift")
    versions = require_versions(native, torch, np, timm)
    return dict(versions=versions, native_paths=paths, mamba_version=mamba_ssm.__version__,
                chamfer="original directional Chamfer on CUDA via torch.cdist",
                cuda_initialized=torch.cuda.is_initialized())


def require_versions(native, torch, np, timm):
    versions = (torch.__version__, np.__version__, timm.__version__, torch.version.cuda)
    need(versions == tuple(native["identity"][k] for k in
                          ("torch_version", "numpy_version", "timm_version", "torch_cuda_version")),
         "native version matrix")
    return list(versions)


def device(q):
    raw = subprocess.check_output(["/usr/bin/nvidia-smi", "--query-gpu=uuid,name,driver_version,memory.total,memory.free",
                                   "--format=csv,noheader,nounits"], timeout=10, text=True)
    uuid, name, driver, total, free = (x.strip() for x in raw.strip().split(","))
    measured = {"uuid": uuid, "name": name, "driver": driver, "total_mib": int(total)}
    need(measured == q["device"] and socket.gethostname() == q["hostname"] and os.getuid() == q["uid"],
         "container/device identity")
    need(int(free) >= q["limits"]["min_gpu_free_mib"], "starting GPU free memory")
    return dict(**measured, free_mib=int(free))


def inspect_request(q, stage):
    for name, row in q["payload"].items():
        need(Path(name).name == name and row["path"] == str(stage / name), "payload path")
        exact(row)
    need(exact(q["python"]) == Path(sys.executable).resolve()
         and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, "isolated interpreter")
    output = Path(q["output"])
    need(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
         and not os.path.lexists(output), "fresh output")
    need(stage.resolve(strict=True) == stage and stage.is_dir()
         and {str(p): p.stat().st_dev for p in (stage.parent, output.parent)} == q["parent_devices"],
         "stage/output parent mounts drifted")
    resources = device(q)
    for parent in (stage.parent, output.parent):
        need(shutil.disk_usage(parent).free >= q["limits"]["min_disk_bytes"], "disk capacity")
    available = int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))) * 1024
    for root in (Path("/sys/fs/cgroup"), Path("/sys/fs/cgroup/memory")):
        limit, used = ((root / "memory.max", root / "memory.current") if (root / "memory.max").is_file()
                       else (root / "memory.limit_in_bytes", root / "memory.usage_in_bytes"))
        if limit.is_file() and used.is_file():
            cap = limit.read_text().strip()
            if cap != "max":
                available = min(available, int(cap) - int(used.read_text()))
    need(available >= q["limits"]["min_host_available_bytes"], "host memory headroom")
    native, assets = collect_native_assets(q)
    for row in [*assets, q["batch"]["order"], q["batch"]["point_manifest"], *q["batch"]["cases"]]:
        exact(row)
    return native, output, dict(gpu=resources, host_available_bytes=available,
                                asset_count=len(assets) + 11)


def prepare_modules(native, stage, q):
    provider_parent = Path(native["provider"][0]["path"]).parent.parent
    sys.path[:0] = [str(provider_parent), native["site_packages"]]
    observed = backend(native)
    need(not observed["cuda_initialized"], "dependency verification initialized CUDA")
    import numpy as np
    import torch
    import yaml
    from easydict import EasyDict

    impl = native["implementation"]
    helper = source("pv_mq_legacy_helper", impl["preflight_helper"])
    root = Path(native["model_root"])
    scope = json.loads(exact(native["parent_scope"]).read_bytes())
    helper.namespace_packages(root)
    sys.meta_path.insert(0, helper.FiniteProjectImports(root, helper.source_map(scope)))
    import importlib
    model_cls = importlib.import_module("models.AdaPoinTr").AdaPoinTr
    transformer = importlib.import_module("models.Transformer_utils")
    helper.check_backend(importlib.import_module("extensions.chamfer_dist"),
                         importlib.import_module("utils.pointnet2_utils"),
                         importlib.import_module("pointnet2_ops.pointnet2_utils"))
    transformer.enable_bcsp_knn()
    modules = {}
    for role in ("encoder", "factory", "lqi_decoder", "lqi_factory", "scq_residual", "scq_factory",
                 "prime_entry", "prime_seeded_parent", "oasg_head", "oasg_entry", "contract", "training_runtime"):
        modules[role] = bind_seed(source(native["module_names"][role], impl[role]), role)
    config = json.loads(exact(native["static_config"]).read_bytes())["model"]
    need(config == yaml.safe_load((root / "base_model.yaml").read_text())["model"], "model configuration")
    attention = source("pv_mq_frozen_attention", q["payload"]["attention_8k.py"])
    return torch, np, helper, modules, lambda: model_cls(EasyDict(config)), attention, observed


def state(model, tensor_sha):
    return {name: dict(shape=list(t.shape), dtype=str(t.dtype), bytes=t.numel() * t.element_size(),
                       sha256=tensor_sha(t))
            for name, t in tuple(model.named_parameters(remove_duplicate=False))
            + tuple(model.named_buffers(remove_duplicate=False))}


def complementary(values):
    return {k: v for k, v in values.items() if not any(k.startswith(p + ".") for p in PREFIXES)}


def finite_gradients(torch, model, arm):
    parameters = dict(model.named_parameters())
    required = ["base_model.grouper.layer1.0.weight", "base_model.coarse_pred.4.weight",
                "decode_head.layer.fc2.weight"]
    for prefix in PREFIXES:
        required.append(prefix + (".in_proj.weight" if arm == "M8" else ".qkv.weight"))
    results = {}
    for name, parameter in parameters.items():
        g = parameter.grad
        if g is not None:
            norm = torch.linalg.vector_norm(g).item()
            need(torch.isfinite(g).all() and 0 <= norm < float("inf"), f"nonfinite gradient: {name}")
            results[name] = norm
    need(all(results.get(k, 0) > 0 for k in required), "key gradients missing or zero")
    return dict(non_none=len(results), active_parameters=sum(parameters[n].numel() for n in results),
                key_l2={k: results[k] for k in required})


def dispatch_events(profile, arm):
    events = sorted({e.key for e in profile.key_averages()
                     if any(s in e.key.lower() for s in ("selective_scan", "mamba", "scaled_dot_product",
                                                        "flash_attention", "efficient_attention", "cdist"))})
    need(any("cdist" in event for event in events), "original Chamfer dispatch absent")
    need(any(("selective_scan" in event.lower() or "mamba" in event.lower()) if arm == "M8"
             else "_scaled_dot_product_" in event for event in events), f"{arm} dispatch absent")
    return events


def run(q, native, stage, output, readiness, request_sha):
    import resource

    output.mkdir(mode=0o700)
    receipt = {"status": "FAILED", "request_sha256": request_sha, "counts": dict.fromkeys(COUNTS, 0),
               "readiness": readiness, "arms": {}}
    started = time.monotonic()

    def deadline(_signum, _frame):
        raise TimeoutError("launcher wall-clock budget exhausted")

    signal.signal(signal.SIGTERM, deadline)

    def count(key):
        need(receipt["counts"][key] < COUNTS[key], "count exceeded")
        receipt["counts"][key] += 1

    try:
        for name in ("tmp", "cache", "triton", "mpl", "hf"):
            (output / name).mkdir()
        os.environ.update(CUDA_VISIBLE_DEVICES=q["device"]["uuid"], CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                          OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", MPLBACKEND="Agg",
                          TMPDIR=str(output / "tmp"), XDG_CACHE_HOME=str(output / "cache"),
                          TRITON_CACHE_DIR=str(output / "triton"), MPLCONFIGDIR=str(output / "mpl"),
                          HF_HOME=str(output / "hf"))
        allowed_arrays = {Path(r["path"]) for r in q["batch"]["cases"]}

        def boundary(event, args):
            if event == "open" and not isinstance(args[0], int):
                path = Path(os.fsdecode(args[0])).absolute()
                real = path.resolve()
                if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC):
                    need(output in real.parents, f"out-of-scope write: {path}")
                if path.suffix.lower() in {".npz", ".npy", ".pt", ".pth", ".ckpt", ".nrrd", ".nii", ".stl", ".ply"} or path.name.endswith(".nii.gz"):
                    need(path == real and (path in allowed_arrays or output in real.parents),
                         f"out-of-scope array: {path}")

        sys.addaudithook(boundary)
        torch, np, helper, modules, builder, attention, observed = prepare_modules(native, stage, q)
        receipt["backend"] = observed
        need(torch.cuda.is_available() and torch.cuda.device_count() == 1, "single native GPU")
        torch.cuda.set_device(0)
        helper.configure_numeric(torch)
        batch = load_batch(q, np, modules["training_runtime"])
        receipt["ordered_cases"] = [row["case_id"] for row in q["batch"]["cases"]]
        with helper.rng_preserved(torch, np, cuda=True, evidence=receipt.setdefault("rng", {})):
            model, proof = modules["oasg_entry"].construct(dict(variant="A", fold="D", seed=SEED),
                builder, native["initialization"], np=np, prime=modules["prime_entry"],
                seeded=modules["prime_seeded_parent"], lqi=modules["lqi_factory"], scq=modules["scq_factory"])
            helper.validate_model(model)
            receipt["construction"] = proof
            initial = state(model, helper.tensor_sha)
            receipt["common_initial_state"] = complementary(initial)
            x, y = (v.to("cuda:0") for v in batch)
            for arm in ("M8", "T8"):
                record = receipt["arms"].setdefault(arm, {})
                if arm == "T8":
                    old = {p: model.get_submodule(p) for p in PREFIXES}
                    rng = torch.random.get_rng_state().clone()
                    attention.attention_arm(model)
                    need(torch.equal(rng, torch.random.get_rng_state())
                         and all(old[p] is not model.get_submodule(p) for p in PREFIXES), "T8 install identity")
                    del old
                need(complementary(state(model, helper.tensor_sha)) == receipt["common_initial_state"],
                     "shared state changed")
                model.to("cuda:0")
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
                baseline = torch.cuda.memory_allocated()
                with helper.rng_preserved(torch, np, cuda=True, evidence=record.setdefault("rng", {})):
                    torch.manual_seed(SEED)
                    with helper.no_update(torch, model, record.setdefault("restoration", {})):
                        # CPU activity records ATen and custom-autograd dispatch without CUPTI.
                        with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU]) as profile:
                            count("forward")
                            ret = model(x, epoch=0)
                            need(ret[0].shape == (8, 256, 3) and ret[3].shape == (8, 8192, 3)
                                 and all(torch.isfinite(t).all() for t in (ret[0], ret[3])), "Q/P contract")
                            count("loss")
                            denoise, loss = model.get_loss(ret, y, 0, partial=x)
                            need(float(denoise) == 0. and torch.isfinite(loss) and float(loss) > 0, "original loss")
                            count("backward")
                            loss.backward()
                            torch.cuda.synchronize()
                        record["loss"] = float(loss.detach())
                        record["dispatch"] = dispatch_events(profile, arm)
                        del profile
                        record["gradients"] = finite_gradients(torch, model, arm)
                        del ret, denoise, loss
                peak = torch.cuda.max_memory_reserved()
                rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
                record["resources"] = dict(baseline_allocated_bytes=baseline,
                                           peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                                           peak_reserved_bytes=peak, peak_host_rss_bytes=rss)
                record["grads_cleared"] = all(p.grad is None for p in model.parameters())
                need(record["grads_cleared"] and peak <= q["limits"]["peak_reserved_bytes"]
                     and rss <= q["limits"]["max_rss_bytes"], "resource or gradient clearance gate")
                model.cpu()
                gc.collect()
                torch.cuda.empty_cache()
        need(receipt["counts"] == COUNTS, "final call budget")
        output_bytes = sum(p.stat().st_size for p in output.rglob("*") if p.is_file())
        receipt["output_bytes_before_completion"] = output_bytes
        need(output_bytes + 2**20 <= q["limits"]["max_output_bytes"], "output budget")
        receipt["status"] = "COMPLETE_PENDING_READONLY_AUDIT"
    except BaseException as exc:
        receipt["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        receipt["wall_seconds"] = time.monotonic() - started
        temp = output / "completion.partial"
        with temp.open("x", encoding="utf-8") as stream:
            json.dump(receipt, stream, sort_keys=True, indent=2, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, output / "completion.json")


def read_request(path, sha256):
    need(re.fullmatch("[0-9a-f]{64}", sha256) and path.is_absolute()
         and path.resolve(strict=True) == path and path.is_file() and path.stat().st_size <= 128 * 1024,
         "request identity")
    raw = path.read_bytes()
    need(digest(raw) == sha256, "request SHA256 mismatch")
    q = json.loads(raw)
    need(q["schema"] == "PV_MQ_P0_CUDA_ZERO_UPDATE_V1" and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION"
         and q["counts"] == COUNTS and q["main_seed"] == SEED and q["automatic_retry"] is False
         and q["fold"] == "D" and q["arms"] == ["M8", "T8"] and q["stage"] == str(path.parent)
         and q["limits"]["wall_s"] == 1190
         and set(q["payload"]) == {Path(__file__).name, "attention_8k.py", "launch_pv_mq_p0_once.sh"},
         "request scope")
    return q


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("request", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    q = read_request(args.request, args.sha256)
    native, output, readiness = inspect_request(q, args.request.parent)
    if args.preflight_only:
        print(json.dumps(readiness, sort_keys=True))
    else:
        run(q, native, args.request.parent, output, readiness, args.sha256)
