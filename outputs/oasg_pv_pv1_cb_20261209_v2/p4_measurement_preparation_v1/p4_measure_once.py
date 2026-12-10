"""One isolated P4 measurement unit. The launcher owns the run schedule."""

import hashlib
import json
from pathlib import Path
import random
import sys
import time
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from p4_launch_once import bound_file, exact, gpu_snapshot, require, request


def arrays(np, record, training):
    path = exact(record if not training else record | {"path": record["remote_path"]})
    with np.load(path, allow_pickle=False) as source:
        names = ("partial", "implant") if training else ("partial",)
        values = tuple(np.ascontiguousarray(source[name]) for name in names)
    keys = ("d8_row_bytes_sha256", "g8_row_bytes_sha256") if training else ("partial_sha256",)
    for value, key in zip(values, keys, strict=True):
        require(value.shape == (8192, 3) and value.dtype == np.float32
                and np.isfinite(value).all() and hashlib.sha256(value.tobytes()).hexdigest() == record[key],
                f"point identity: {record['case_id']}/{key}")
    return values


def normalize(np, world, center, scale):
    return np.ascontiguousarray((world - center) / scale, dtype=np.float32)


def batch_arrays(np, fold):
    batch = tuple(arrays(np, item, True) for item in fold["training_batch"])
    result = tuple(np.stack(rows) for rows in zip(*batch, strict=True))
    for name, a in zip(("d8", "g8"), result, strict=True):
        require(hashlib.sha256(a.tobytes()).hexdigest() == fold["batch_stack"][f"{name}_stack_sha256"],
                f"{name} batch stack")
    return result


def timing(torch, operation, events):
    cuda = torch.cuda
    cuda.synchronize()
    cuda.reset_peak_memory_stats()
    allocated, reserved = cuda.memory_allocated(), cuda.memory_reserved()
    if events:
        start, stop = (cuda.Event(enable_timing=True) for _ in range(2))
    t = time.perf_counter()
    if events:
        start.record()
    value = operation()
    if events:
        stop.record()
    cuda.synchronize()
    wall = (time.perf_counter() - t) * 1000
    peak_a, peak_r = cuda.max_memory_allocated(), cuda.max_memory_reserved()
    return value, dict(host_ms=wall, cuda_ms=start.elapsed_time(stop) if events else None,
                       base_allocated=allocated, base_reserved=reserved, peak_allocated=peak_a,
                       peak_reserved=peak_r, added_allocated=peak_a-allocated, added_reserved=peak_r-reserved)


def runtime(q, fold, arm):
    from p4_launch_once import import_pinned
    c = q["construction"]
    if arm in ("M8", "T8"):
        legacy = import_pinned("p4_construct", c["entry"])
        spec = c["folds"][fold]
        p0 = legacy.source("p4_historical_p0", c["helpers"]["p0_worker"])
        old = json.loads(exact(c["helpers"]["historical_request"]).read_bytes())
        amended = legacy.rebound(old, c["attention_pin_change"])
        native = json.loads(exact(spec["native_request"]).read_bytes())
        sys.path[:0] = [spec["provider_root"], native["site_packages"]]
        import torch
        with patch("torch.utils.cpp_extension.load", side_effect=RuntimeError("JIT disabled")):
            if fold == "D":
                env = p0.prepare_modules(native, legacy.HERE, amended)
            else:
                adapter = legacy.source("p4_historical_c_adapter", c["helpers"]["foldc_adapter"])
                env = adapter.prepare_modules(p0, native, legacy.HERE, amended)
        torch, np, helper, mods, builder, attention, backend = env
        require(backend["native_paths"] == spec["native_binary_paths"] and not backend["cuda_initialized"],
                "M8/T8 dependency binding")
        helper.configure_numeric(torch)

        def build():
            model, proof = mods["oasg_entry"].construct(dict(variant="A", fold=fold, seed=q["seed"]),
                builder, native["initialization"], np=np, prime=mods["prime_entry"],
                seeded=mods["prime_seeded_parent"], lqi=mods["lqi_factory"], scq=mods["scq_factory"])
            require(proof == spec["construction"], "M8/T8 constructor proof")
            helper.validate_model(model)
            sites = legacy.env_mixers(model, attention, spec["mixer_paths"])
            require(all(type(x).__module__.startswith("mamba_ssm.") for x in sites), "Mamba sites")
            shared = attention.common_digest(model)
            require(shared == q["measurement"]["folds"][fold]["checkpoints"][arm]["preload_sha256"], "shared state")
            if arm == "T8":
                require(attention.attention_arm(model) == shared and attention.common_digest(model) == shared,
                        "T8 common state")
                replaced = legacy.env_mixers(model, attention, spec["mixer_paths"])
                for name, old_site, current in zip(spec["mixer_paths"], sites, replaced, strict=True):
                    require(type(current) is attention.SDPA and current is not old_site
                            and current.causal == name.endswith(".cond_ssm"), name)
            return model

        def loss(model, raw, d, g):
            aux, recon = model.get_loss(raw, g, 0, partial=d)
            return aux + recon, {"auxiliary": aux, "reconstruction": recon}

        train = mods["training_runtime"]
        return torch, np, build, helper.state_sha, lambda raw: raw, loss, train.make_optimizer, train.set_bn_momentum

    b = q["baseline"]
    sys.path[:0] = [b["model_root"], b["provider_root"], b["site_packages"]]
    import numpy as np
    import torch
    with patch("torch.utils.cpp_extension.load", side_effect=RuntimeError("JIT disabled")):
        from pointnet2_ops import pointnet2_utils
        import cb_adapter as cb
        from extensions import chamfer_dist
    from p4_launch_once import import_pinned
    native = import_pinned("p4_baseline_native", b["native_entry"])
    train = import_pinned("p4_baseline_training", b["training_entry"][arm])
    ops = b["environment"]["ops"]
    require(Path(cb.__file__) == Path(b["model_root"]) / "cb_adapter.py"
            and Path(chamfer_dist.__file__) == Path(b["model_root"]) / "extensions/chamfer_dist/__init__.py"
            and chamfer_dist.chamfer is None and Path(pointnet2_utils.__file__) == Path(ops["pointnet2"]["path"])
            and Path(sys.modules["pointnet2_ops._ext"].__file__) == Path(ops["pointnet2_ops._ext"]["path"]),
            "baseline runtime and native Chamfer")

    def build():
        model = cb.construct(arm)
        model.loss_func = chamfer_dist.ChamferDistanceL1(ignore_zeros=False)
        return model

    def geometry(raw):
        normalized = cb.normalize_output(arm, raw, False)
        return normalized.coarse, normalized.dense

    def loss(model, raw, d, g):
        return cb.loss(arm, model, cb.normalize_output(arm, raw, True), g, 3899, model.loss_func)

    def bn(model, epoch):
        for module in model.modules():
            if isinstance(module, torch.nn.modules.batchnorm._BatchNorm):
                module.momentum = max(.9 * .5 ** (epoch / 21), .01)

    return torch, np, build, native.state_sha, geometry, loss, lambda model: train.configure(torch, model)[0], bn


def load_terminal(torch, model, state_sha, pin, arm, fold, seed):
    baseline = arm in ("PCN8", "Ada8-DN")
    # Baseline files are frozen trusted artifacts with serialized NumPy RNG metadata.
    saved = torch.load(bound_file(pin), map_location="cpu", weights_only=not baseline)
    require((saved["epoch"], saved["updates"]) == (99, 3900), "terminal step")
    if baseline:
        require((saved["arm"], saved["fold"], saved["request_sha256"]) ==
                (arm, fold, pin["training_request_sha256"]), "baseline terminal identity")
    else:
        require(saved["scq_prime_run_identity"] == dict(variant=arm, fold=fold, seed=seed)
                and saved["stage"] == "BCSP_INPUT_DENSITY_V1", "M8/T8 terminal identity")
    terminal = pin.get("state_sha256", pin.get("model_state_sha256"))
    model.load_state_dict(saved["base_model"], strict=True)
    require(state_sha(model) == terminal, "terminal model state")
    optimizer = saved["optimizer"]
    check_saved_optimizer(optimizer, pin["optimizer_slots"])
    return terminal, optimizer


def check_saved_optimizer(optimizer, expected):
    state = optimizer["state"]
    require(len(state) == expected and all(int(s["step"]) == 3900 for s in state.values()),
            "saved AdamW slots")
    require(all(len(g["params"]) and float(g["lr"]) > 0 for g in optimizer["param_groups"]),
            "saved AdamW groups")


def configure_optimizer(make_optimizer, model, saved, restore):
    optimizer = make_optimizer(model)
    old_groups = saved["param_groups"]
    require([len(g["params"]) for g in optimizer.param_groups] ==
            [len(g["params"]) for g in old_groups], "AdamW group cardinalities")
    if restore:
        optimizer.load_state_dict(saved)
    else:
        for group, old in zip(optimizer.param_groups, old_groups, strict=True):
            group.update({key: value for key, value in old.items() if key != "params"})
    require([g["lr"] for g in optimizer.param_groups] == [g["lr"] for g in old_groups],
            "AdamW terminal learning rate")
    return optimizer


def report(stream, row):
    stream.write(json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n")
    stream.flush()


def unit(q, job, stream):
    started = time.perf_counter()
    fold, arm, phases, case, session = job
    data = q["measurement"]["folds"][fold]
    pin = data["checkpoints"][arm]
    torch, np, build, state_sha, geometry, loss, make_optimizer, set_bn = runtime(q, fold, arm)
    require(str(torch.__version__) == q["baseline"]["environment"]["torch_version"]
            and torch.version.cuda == q["baseline"]["environment"]["cuda_build"], "Torch identity")
    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    prepared = time.perf_counter()
    seed = q["seed"]
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    model = build()
    built = time.perf_counter()
    terminal, saved = load_terminal(torch, model, state_sha, pin, arm, fold, seed)
    loaded = time.perf_counter()
    require(torch.cuda.device_count() == 1, "one visible GPU")
    model.cuda()
    prefix = dict(fold=fold, arm=arm, case_id=case, session=session)
    params = tuple(model.parameters())
    require(all(p.dtype == torch.float32 for p in params), "FP32 model")
    total = sum(p.numel() for p in params)
    trainable = sum(p.numel() for p in params if p.requires_grad)
    memory_bytes = torch.cuda.get_device_properties(0).total_memory

    def record_sample(row):
        import resource
        require(0 < row["host_ms"] and row["peak_reserved"] <= int(memory_bytes * .9)
                and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 <= q["limits"]["unit_rss_max_bytes"],
                "timing unit memory bound")
        report(stream, prefix | row)

    if case is not None:
        model.eval()
        rec = next(item for item in data["inference"] if item["case_id"] == case)
        partial, = arrays(np, rec, False)
        center = np.asarray(rec["normalization"]["center"], dtype=np.float64)
        scale = rec["normalization"]["scale"]
        world = partial.astype(np.float64) * scale + center
        require(np.array_equal(partial, normalize(np, world, center, scale)), "D8 inverse replay")
        resident = torch.from_numpy(partial).unsqueeze(0).cuda() if phases != ("E2E-WARM",) else None
        torch.cuda.synchronize()
        placed = time.perf_counter()
        for phase in phases:
            before = gpu_snapshot()
            report(stream, prefix | dict(kind="telemetry_before", phase=phase, device=before))
            pre_forward = time.perf_counter()
            mode = q["measurement"]["timing_modes"][phase].get("per_case_session", {"warm":0,"timed":1})
            events = phase != "E2E-WARM"
            def infer():
                if events:
                    return model(resident)
                d = torch.from_numpy(normalize(np, world, center, scale)).unsqueeze(0).cuda()
                return tuple(value.cpu() for value in model(d))
            with torch.inference_mode():
                for n in range(mode["warm"] + mode["timed"]):
                    raw, row = timing(torch, infer, events)
                    finished = time.perf_counter()
                    qpts, ppts = geometry(raw)
                    coarse = q["measurement"]["scope"]["coarse_points"][arm]
                    require(qpts.shape == (1, coarse, 3) and ppts.shape == (1, 8192, 3)
                            and all(x.dtype == torch.float32 and torch.isfinite(x).all().item()
                                    for x in (qpts,ppts)), "Native geometry")
                    if phase == "COLD":
                        row.update(import_setup_ms=(prepared-started)*1000, construction_ms=(built-prepared)*1000,
                                   verified_load_ms=(loaded-built)*1000, placement_and_input_ms=(placed-loaded)*1000,
                                   presample_overhead_ms=(pre_forward-placed)*1000,
                                   first_forward_elapsed_from_entry_ms=(finished-started)*1000,
                                   entry_start_perf=started, first_forward_end_perf=finished,
                                   cache="OS page cache prewarmed by hash verification")
                    record_sample(row | dict(kind="sample", phase=phase, index=n+1, warmup=n<mode["warm"]))
                    del raw,qpts,ppts
            report(stream, prefix | dict(kind="telemetry_after", phase=phase, device=gpu_snapshot()))
        require(state_sha(model) == terminal and all(p.grad is None for p in params), "inference state")
        report(stream, prefix | dict(kind="terminal", parameters=total, trainable=trainable,
                                      input_state=terminal, final_state=terminal, optimizer_updates=0))
        return

    phase, = phases
    model.train()
    set_bn(model, 99)
    mode = q["measurement"]["timing_modes"][phase]
    complete = phase != "F+B"
    optimizer = configure_optimizer(make_optimizer, model, saved, phase == "TRAIN-STEP") if complete else None
    start_slots = len(optimizer.state) if complete else 0
    expected_slots = pin["optimizer_slots"]
    require(start_slots == (expected_slots if phase == "TRAIN-STEP" else 0), "initial optimizer state")
    if phase == "TRAIN-STEP":
        require(all(int(s["step"]) == 3900 and s["exp_avg"].is_cuda and s["exp_avg_sq"].is_cuda
                    for s in optimizer.state.values()), "restored CUDA slots")
    del saved
    d,g = (torch.from_numpy(a).cuda() for a in batch_arrays(np,data))
    buffers = {name: value.detach().clone() for name,value in model.named_buffers()} if not complete else {}
    report(stream, prefix | dict(kind="telemetry_before", phase=phase, device=gpu_snapshot()))
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    rows = mode["warm"] + mode["timed"]
    def step():
        if complete:
            optimizer.zero_grad(set_to_none=True)
        score, parts = loss(model, model(d), d, g)
        score.backward()
        if complete:
            torch.nn.utils.clip_grad_norm_(params, 10, error_if_nonfinite=True)
            optimizer.step()
        return score.detach(), parts
    for n in range(rows):
        if not complete:
            model.zero_grad(set_to_none=True)
        (score,parts), row = timing(torch,step,False)
        active = tuple(p for p in params if p.grad is not None)
        require(len(active)==expected_slots and all(torch.isfinite(p.grad).all().item() for p in active)
                and torch.isfinite(score).item() and score.item()>0, "loss and active gradients")
        scalars={k:float(v) for k,v in parts.items()}
        if arm in ("M8","T8"):
            require(scalars["auxiliary"] == 0, "native M8/T8 denoise")
        if arm == "PCN8":
            require(scalars["alpha"] == 1.0, "terminal PCN alpha")
        record_sample(row | dict(kind="sample",phase=phase,index=n+1,warmup=n<mode["warm"],
                                 loss=float(score),loss_terms=scalars,active_grad_parameters=sum(x.numel() for x in active)))
    report(stream, prefix | dict(kind="telemetry_after", phase=phase, device=gpu_snapshot()))
    if not complete:
        with torch.no_grad():
            for name,value in model.named_buffers():
                value.copy_(buffers[name])
    active_slots = len(optimizer.state) if complete else 0
    if complete:
        end_step = (3900 if phase=="TRAIN-STEP" else 0) + rows
        require(active_slots==expected_slots and all(int(s["step"])==end_step for s in optimizer.state.values()),
                "disposable AdamW step count")
    final_state = state_sha(model)
    require((final_state != terminal) == complete, "disposable model state")
    report(stream,prefix | dict(kind="terminal",parameters=total,trainable=trainable,input_state=terminal,
                                 final_state=final_state,optimizer_slots_before=start_slots,
                                 optimizer_slots_after=active_slots,optimizer_updates=rows if complete else 0,
                                 lr=[g["lr"] for g in optimizer.param_groups] if complete else []))


if __name__ == "__main__":
    q, path = request(sys.argv[1])
    out = Path(sys.argv[3])
    require(out.parent == Path(q["output"]) and out.name.startswith("unit_") and out.suffix == ".jsonl",
            "unit output path")
    require(json.loads((out.parent/"attempt.json").read_bytes())["request_sha256"] == sys.argv[1],
            "launcher attempt evidence")
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        unit(q,json.loads(sys.argv[2]),stream)
