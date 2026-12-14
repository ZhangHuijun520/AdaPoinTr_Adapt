"""Single P0B production launcher for the frozen C/D training-batch contract."""
import hashlib
import importlib
import importlib.util
import json
import os
import random
import runpy
import shutil
import socket
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path, PurePosixPath
from unittest.mock import patch

POSIX_HOME = PurePosixPath("/home/jovyan")
HOME = Path(POSIX_HOME)
STAGE = HOME / "pv_ssm_a3_rd4_p0b_inputs_v1"
OUT = Path("/tmp/pv_ssm_a3_rd4_p0b_results_v1")
P0A = STAGE / "p0a_restore"
CDZ = STAGE / "cdz_restore"
BUILD = HOME / "pv_ra_3dmc_a2_extensions_1l68oj_v1"
PREFIX = Path("/opt/conda/envs/adapointr-mamba")
REQUEST = "RD4_P0B_request_v1.json"
SEED = 2026120801
sys.path.insert(0, str(Path(__file__).resolve().parent))
import p0b_contract as contract


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(4 << 20), b""):
            h.update(block)
    return h.hexdigest()


def exact(pin):
    p = Path(pin["path"])
    need(p.is_file() and p.resolve() == p and p.stat().st_size == pin["bytes"]
         and sha(p) == pin["sha256"], "asset identity " + str(p))
    return p


def write(path, obj):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(obj, handle, sort_keys=True, allow_nan=False)


def validate(q):
    need(q["schema"] == "RD4_P0B_CUDA_V1" and q["status"] == "AWAITING_EXPLICIT_EXECUTION_AUTHORIZATION"
         and q["scope"] == contract.SCOPE and q["seed"] == SEED, "request contract")
    need(q["stage"] == str(POSIX_HOME / STAGE.name) and q["output"] == OUT.as_posix()
         and q["unit_seconds"] == 180 and q["wall_seconds"] == 1200, "paths and limits")
    need(q["proxy_accepted"] is True and q["mst"] == [list(x) for x in contract.MST], "MST acceptance")
    need([(r["fold"], r["batch_size"]) for r in q["schedule"]] ==
         [(f, b) for f in ("C", "D") for b in (1, 8, 8)], "fold/batch schedule")
    used = set()
    for row in q["schedule"]:
        ids = row["case_ids"]
        need(len(ids) == len(set(ids)) == row["batch_size"], "ordered case IDs")
        for case in ids:
            key = row["fold"] + "/" + case
            pin = q["inputs"][key]
            path = PurePosixPath(pin["path"])
            need(path.name == case + "_8192.npz"
                 and path.parent == POSIX_HOME / "adapointr_work" / "PoinTr" / "data" /
                 ("bcsp_geov1_fold" + row["fold"].lower() + "_8192_seed0_v1") / "points"
                 and case.startswith("train__"), "training-only path")
            used.add(key)
    need(used == set(q["inputs"]), "input whitelist")
    need(set(q["modules"]) == {"pointnet2", "knn", "chamfer", "mst", "scan", "conv", "mamba_python"}, "modules")
    need(q["expected_missing_gradients"] == [], "frozen missing-gradient list")
    need(q["native_totals"] == dict(cd_forward=12, cd_backward=12, mst_forward=12, mst_backward=12),
         "native call scope")
    need(q["modules"]["mst"]["path"] != q["original_mst"]["path"], "candidate identity")


def smi(fields):
    return subprocess.check_output(["/usr/bin/nvidia-smi", "--query-" + fields,
                                    "--format=csv,noheader,nounits"], text=True, timeout=10).strip()


def preflight(q):
    need(socket.gethostname() == q["host"] and os.getuid() == 1000 and HOME.stat().st_dev == q["mount_dev"], "host")
    need(STAGE.resolve() == STAGE and not os.path.lexists(OUT), "new output path")
    need(Path("/tmp").stat().st_dev == q["scratch_device"], "scratch mount")
    repeat = json.loads(exact(q["p16_repeat_audit"]).read_bytes())
    need(repeat["status"] == "PASS" and repeat["request_sha256"] == q["p16_repeat_request_sha256"]
         and repeat["counts"] == dict(processes=2, mst_forward=4, mst_backward=4, model_forward=0, updates=0),
         "P16 repeat audit")
    exact(q["abi_runtime_verifier"])
    exact(q["original_mst"])
    need(exact(q["interpreter"]) == Path(sys.executable).resolve()
         and exact(q["entry"]) == Path(__file__).resolve(), "entry")
    for pin in [q["contract_entry"], q["cdz"], q["resolver"], q["abi_completion"],
                *q["sources"].values(), *q["modules"].values(), *q["support"].values()]:
        exact(pin)
    for pin in q["inputs"].values():
        exact(pin)
    uuid, cap, driver, free, total = smi("gpu=uuid,compute_cap,driver_version,memory.free,memory.total").split(", ")
    need([uuid, cap, driver] == q["gpu"] and int(free) >= 20480 and not smi("compute-apps=pid"), "exclusive GPU")
    cg = Path("/sys/fs/cgroup/memory")
    ram = int((cg / "memory.limit_in_bytes").read_text()) - int((cg / "memory.usage_in_bytes").read_text())
    disk = shutil.disk_usage(HOME).free
    need(ram >= 12 << 30 and disk >= (8 << 30) + (4 << 20) and shutil.disk_usage("/tmp").free >= 20 << 30, "host resources")
    return dict(uuid=uuid, free_mib=int(free), total_mib=int(total), ram=ram, disk=disk)


def load_candidate(pin, original):
    name = "expansion_penalty"
    need(name not in sys.modules, "MST already loaded")
    path = exact(pin)
    need(path != Path(original["path"]), "original MST selected")
    spec = importlib.util.spec_from_file_location(name, path)
    need(spec is not None and spec.loader is not None, "MST loader")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    need(Path(module.__file__).resolve() == path, "candidate MST origin")
    return module


def construct(q, request_hash):
    author = P0A / "author"
    sys.path[:0] = [str(author), str(BUILD / "author"), str(BUILD / "lib"), str(BUILD / "knn"),
                    q["pointnet_root"], str(PREFIX / "lib/python3.10/site-packages"), str(CDZ)]
    import torch
    import torch.utils.cpp_extension as ext
    import yaml
    from easydict import EasyDict
    need(str(torch.__version__) == "2.4.1+cu118" and torch.version.cuda == "11.8"
         and not torch.compiled_with_cxx11_abi(), "Torch ABI")
    need(torch.cuda.device_count() == 1 and torch.cuda.get_device_capability() == (8, 9), "GPU")
    mst = load_candidate(q["modules"]["mst"], q["original_mst"])
    verifier = runpy.run_path(str(exact(q["abi_runtime_verifier"])))["verify_runtime_libraries"]
    mapped = verifier(Path("/proc/self/maps").read_text(), q["runtime_libraries"],
                      OUT / "runtime_libraries.json", request_hash)
    need(q["modules"]["mst"]["path"] in mapped and q["original_mst"]["path"] not in mapped,
         "MST mapped binary identity")
    resolver = runpy.run_path(str(exact(q["resolver"])))["import_prebuilt"]
    loads = []
    with patch.object(ext, "load", resolver(q["modules"]["knn"], BUILD / "knn/knn_cuda", loads)):
        import models
        from knn_cuda import _knn
        from mamba_ssm.modules.mamba_simple import Mamba
    need(loads == [q["modules"]["knn"]["path"]], "KNN load")
    modules = dict(knn=_knn, pointnet2=importlib.import_module("pointnet2_ops._ext"),
                   chamfer=importlib.import_module("chamfer"), mst=mst,
                   scan=importlib.import_module("selective_scan_cuda"), conv=importlib.import_module("causal_conv1d_cuda"),
                   mamba_python=importlib.import_module(Mamba.__module__))
    for name, mod in modules.items():
        need(Path(mod.__file__).resolve() == Path(q["modules"][name]["path"]), "module origin " + name)
    need(sys.modules["expansion_penalty"] is mst, "MST module replacement")
    write(OUT / "module_origins.json", {name: str(Path(mod.__file__).resolve()) for name, mod in modules.items()})
    for name, pin in q["sources"].items():
        if name.endswith(".py"):
            module = name.removeprefix("author/").removesuffix(".py").replace("/", ".").removesuffix(".__init__")
            need(Path(importlib.import_module(module).__file__).resolve() == Path(pin["path"]), "source origin " + module)
    from cdz import chamfer_l1_cdz
    need(Path(sys.modules["cdz"].__file__).resolve() == Path(q["cdz"]["path"]), "CDZ origin")
    for module, name in (("extensions.chamfer_dist", "author/extensions/chamfer_dist/__init__.py"),
                         ("extensions.expansion_penalty.expansion_penalty_module",
                          "author/extensions/expansion_penalty/expansion_penalty_module.py")):
        need(Path(importlib.import_module(module).__file__).resolve() == Path(q["support"][name]["path"]), "wrapper origin")
    yml = yaml.safe_load((author / "cfgs/PCN_models/AnchorFormer.yaml").read_text())["model"]
    need([yml[k] for k in ("NAME", "num_pred", "num_query", "num_encoder_blk", "num_decoder_blk", "trans_dim")]
         == ["AnchorFormer", 16384, 256, 8, 6, 384], "model configuration")
    def build():
        model = models.build_model_from_cfg(EasyDict(yml)).cuda().train()
        need(not model.include_input and model.fold_step == 8, "dense route")
        for m in model.modules():
            if isinstance(m, torch.nn.modules.batchnorm._BatchNorm):
                m.momentum = 0.9
        return model
    return build, modules, chamfer_l1_cdz


def work(q, request_hash):
    import resource

    build, modules, cdz = construct(q, request_hash)
    import numpy as np
    import torch
    from pointnet2_ops import pointnet2_utils

    def array(t):
        return t.detach().cpu().contiguous().numpy()

    def digest(pairs):
        h = hashlib.sha256()
        for name, t in pairs:
            h.update(json.dumps([name, str(t.dtype), list(t.shape)]).encode())
            h.update(array(t).tobytes())
        return h.hexdigest()

    def rng():
        return dict(cpu=digest([("cpu", torch.get_rng_state())]),
                    cuda=digest([("cuda", torch.cuda.get_rng_state())]),
                    python=hashlib.sha256(repr(random.getstate()).encode()).hexdigest(),
                    numpy=hashlib.sha256(repr(np.random.get_state()).encode()).hexdigest())

    def save_rng():
        return random.getstate(), np.random.get_state(), torch.get_rng_state(), torch.cuda.get_rng_state()

    def restore_rng(saved):
        py, np_, cpu, cuda = saved
        random.setstate(py)
        np.random.set_state(np_)
        torch.set_rng_state(cpu)
        torch.cuda.set_rng_state(cuda)

    def memory():
        free, total = torch.cuda.mem_get_info()
        peak = torch.cuda.max_memory_reserved()
        need(free >= max(2 << 30, (total + 9) // 10)
             and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 <= 12 << 30, "memory protection")
        return dict(free=free, total=total, reserved=peak, allocated=torch.cuda.max_memory_allocated(),
                    host_maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024)

    def set_seed():
        random.seed(SEED)
        np.random.seed(SEED)
        torch.manual_seed(SEED)
        torch.cuda.manual_seed_all(SEED)

    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    counts = dict(forward=0, backward=0, updates=0)
    first = None
    ambient = save_rng()
    ambient_hash = rng()
    for fold in ("C", "D"):
        set_seed()
        model = build()
        initial = {n: t.detach().cpu().clone() for n, t in model.named_buffers()}
        start = dict(parameters=digest(model.named_parameters()), buffers=digest(model.named_buffers()),
                     rng=rng(), grid=digest([("grid", model.upsample_net.folding_seed)]))
        if first is None:
            first = start
        need(start == first, "fold seed/initial state agreement")
        for i, row in enumerate(q["schedule"]):
            if row["fold"] != fold:
                continue
            write(OUT / f"{i:02d}_attempt.json", dict(index=i, **row, before=dict(rng=rng(), buffers=digest(model.named_buffers()))))
            pair = [contract.load_pair(q["inputs"][fold + "/" + c]) for c in row["case_ids"]]
            d, g = [torch.from_numpy(np.stack(t)).cuda().contiguous() for t in zip(*pair)]
            batch = row["batch_size"]
            cap, fps, observed_cd, marked = {}, [], [], {}
            ops = dict(cd_forward=0, cd_backward=0, mst_forward=0, mst_backward=0)
            edge = importlib.import_module("models.EdgeConv")
            original_knn = edge.knn
            original_fps = pointnet2_utils.furthest_point_sample

            def knn(k, query):
                if "first_knn" not in marked:
                    need(torch.equal(k, d.transpose(1, 2)) and torch.equal(query, d.transpose(1, 2)), "D-only first KNN")
                    prior = torch.cuda.memory_allocated()
                    result = original_knn(k, query)
                    torch.cuda.synchronize()
                    marked["first_knn"] = dict(before=prior, after=torch.cuda.memory_allocated(), **memory())
                    return result
                return original_knn(k, query)

            def select(points, count):
                idx = original_fps(points, count)
                fps.append((points.detach(), idx.detach(), count))
                return idx

            def capture(label, field=None):
                def hook(_mod, _args, out):
                    cap[label] = out if field is None else out[field]
                return hook

            def native(kind, operation):
                original = getattr(modules[kind], operation)
                label = ("cd" if kind == "chamfer" else "mst") + "_" + operation
                def observed(*args):
                    ops[label] += 1
                    result = original(*args)
                    if kind == "mst":
                        need(result == 1, "native MST return " + operation)
                        torch.cuda.synchronize()
                        marked[label + str(ops[label])] = memory()
                    if label == "cd_forward" and batch == 1:
                        observed_cd.append(tuple(array(t)[0] for t in result))
                    return result
                return observed

            model.zero_grad(set_to_none=True)
            torch.cuda.reset_peak_memory_stats()
            with ExitStack() as stack:
                stack.enter_context(patch.object(edge, "knn", knn))
                stack.enter_context(patch.object(pointnet2_utils, "furthest_point_sample", select))
                for label, module, field in (("grouper", model.base_model.grouper, 0),
                                              ("parent", model.base_model, 1),
                                              ("offset", model.upsample_net, None)):
                    stack.callback(module.register_forward_hook(capture(label, field)).remove)
                for kind in ("chamfer", "mst"):
                    for operation in ("forward", "backward"):
                        stack.enter_context(patch.object(modules[kind], operation, native(kind, operation)))
                write(OUT / f"{i:02d}_forward_submitted.json", dict(index=i))
                counts["forward"] += 1
                q512, p16 = model(d)
                need([(p.shape[1], n) for p, _, n in fps] == [(8192, 512), (512, 128), (8192, 256)], "FPS route")
                def gather(points, indices, size):
                    need(tuple(indices.shape) == (batch, size) and
                         bool(((indices >= 0) & (indices < points.shape[1])).all()), "FPS bounds")
                    return points.gather(1, indices.long().unsqueeze(-1).expand(-1, -1, 3))
                first_fps = gather(d, fps[0][1], 512)
                need(torch.equal(fps[0][0], d) and torch.equal(fps[1][0], first_fps) and torch.equal(fps[2][0], d), "FPS sources")
                parent, offset = cap["parent"], cap["offset"]
                need(torch.equal(gather(first_fps, fps[1][1], 128), cap["grouper"].transpose(1, 2))
                     and torch.equal(parent[:, :128], cap["grouper"].transpose(1, 2)), "observed parent identity")
                need(torch.equal(q512, torch.cat((parent, gather(d, fps[2][1], 256)), 1))
                     and torch.equal(p16, (parent.unsqueeze(-1) + offset.reshape(batch, 256, 3, 64))
                                     .transpose(2, 3).reshape(batch, 16384, 3)), "training lineage")
                total, terms, coords, penalties = contract.objective(q512, p16, g, cdz, model.penalty_func)
                for t in coords:
                    need(bool(torch.isfinite(t).all()), "nonfinite coordinates")
                    t.retain_grad()
                need(all(bool(torch.isfinite(t)) for t in (total, *terms)), "nonfinite loss")
                write(OUT / f"{i:02d}_backward_submitted.json", dict(index=i))
                counts["backward"] += 1
                total.backward()
                torch.cuda.synchronize()
            need(ops == dict(cd_forward=2, cd_backward=2, mst_forward=2, mst_backward=2), "native call count")
            absent = [n for n, t in model.named_parameters() if t.requires_grad and t.grad is None]
            # Save failures with the precise parameter name before the guard stops the worker.
            bad = [n for n, t in model.named_parameters() if t.grad is not None and not bool(torch.isfinite(t.grad).all())]
            write(OUT / f"{i:02d}_gradient_guard.json", dict(missing=absent, nonfinite=bad, native_calls=ops))
            need(absent == q["expected_missing_gradients"] and not bad, "parameter gradient guard")
            gradients = {}
            for prefix in ("base_model.grouper.", "base_model.encoder.", "base_model.decoder.",
                           "base_model.coarse_pred.", "upsample_net."):
                gnorms = [float(t.grad.norm()) for n, t in model.named_parameters() if n.startswith(prefix)]
                need(bool(gnorms) and all(np.isfinite(gnorms)), "key module gradient norm")
                gradients[prefix] = dict(tensors=len(gnorms), l2=float(np.linalg.norm(gnorms)))
            for t in coords:
                need(t.grad is not None and bool(torch.isfinite(t.grad).all()), "coordinate gradient")
            peak = memory()
            # After the F+B resource check, the parent allows a separate bounded CPU audit window.
            write(OUT / f"{i:02d}_cuda_done.json", dict(counts=counts, peak=peak))
            checks = []
            arrays = dict(q128=array(coords[0]), p16=array(coords[1]), q128_gradient=array(coords[0].grad),
                          p16_gradient=array(coords[1].grad), i512=array(fps[0][1]), i128=array(fps[1][1]),
                          tail256=array(fps[2][1]))
            for (dist, idx, mean), (group, _, _) in zip(penalties, contract.MST):
                distance, assignment, average = array(dist), array(idx), array(mean)
                src = np.arange(distance.shape[1])[None]
                active = assignment != -1
                need(np.isfinite(distance).all() and np.isfinite(average).all() and np.all(distance >= 0)
                     and np.all(distance[~active] == 0) and np.all(assignment[active] >= 0)
                     and np.all(assignment[active] < distance.shape[1])
                     and np.all((assignment // group == src // group)[active])
                     and np.all((assignment != src)[active]), "MST assignment contract")
                arrays.update({f"mst{group}_distance": distance, f"mst{group}_assignment": assignment,
                               f"mst{group}_mean": average})
            if batch == 1:
                arrays["g8"] = array(g)
                checks = contract.save_b1_comparison(OUT, i, arrays, observed_cd)
            else:
                with (OUT / f"{i:02d}_arrays.npz").open("xb") as handle:
                    np.savez(handle, **arrays)
            raw = [float(t) for t in terms]
            write(OUT / f"{i:02d}_done.json", dict(total=float(total), raw=raw,
                   weighted=[raw[0], raw[1], 0.10 * raw[2], 0.05 * raw[3]], reference=checks, native_calls=ops,
                   key_gradients=gradients, resource_marks=marked, peak=peak, rng=rng(), buffers=digest(model.named_buffers())))
            model.zero_grad(set_to_none=True)
            del pair, d, g, q512, p16, total, terms, coords, penalties, cap, fps, offset, parent, t
            for m in model.modules():
                if type(m).__name__ == "AdaptiveInstanceNorm1d":
                    m.weight = m.bias = None
            del model.pred_coarse_point, model.pred_dense_point
        before_restore = digest(model.named_buffers())
        with torch.no_grad():
            for n, b in model.named_buffers():
                b.copy_(initial[n])
        need(digest(model.named_parameters()) == start["parameters"] and digest(model.named_buffers()) == start["buffers"]
             and digest([("grid", model.upsample_net.folding_seed)]) == start["grid"]
             and all(t.grad is None for t in model.parameters()), "restored model")
        write(OUT / (fold + "_state.json"), dict(start=start, buffers_pre_restore=before_restore,
              rng_end=rng(), restored_parameters=digest(model.named_parameters()), restored_buffers=digest(model.named_buffers())))
        del model, initial
        torch.cuda.empty_cache()
    restore_rng(ambient)
    need(rng() == ambient_hash and counts == dict(forward=6, backward=6, updates=0), "final RNG/counters")
    write(OUT / "worker_pass.json", dict(counts=counts, ambient_rng_start=ambient_hash, ambient_rng_restored=rng()))


def supervise(proc, q):
    t0 = time.monotonic()
    current = None
    started = None
    for_poll = None
    while proc.poll() is None:
        elapsed = time.monotonic() - t0
        need(elapsed < q["wall_seconds"], "total wall budget")
        for i in range(6):
            stem = OUT / f"{i:02d}"
            if Path(str(stem) + "_attempt.json").is_file() and not Path(str(stem) + "_cuda_done.json").is_file():
                if current != i:
                    current, started = i, time.monotonic()
                need(time.monotonic() - started <= q["unit_seconds"], f"F+B timeout batch {i}")
                if for_poll is None or time.monotonic() - for_poll >= 1:
                    free, total = map(int, smi("gpu=memory.free,memory.total").split(", "))
                    with (OUT / "device_memory.jsonl").open("a", encoding="utf-8") as log:
                        log.write(json.dumps(dict(index=i, seconds=elapsed, free_mib=free, total_mib=total)) + "\n")
                    need(free >= max(2048, (total + 9) // 10), "sampled device memory protection")
                    for_poll = time.monotonic()
        time.sleep(.25)
    need(proc.returncode == 0 and (OUT / "worker_pass.json").is_file(), "worker failure")


def main():
    need(len(sys.argv) in (3, 4), "CLI")
    p, request_hash = Path(sys.argv[1]), sys.argv[2]
    need(p == STAGE / REQUEST and p.resolve() == p and sha(p) == request_hash, "request identity")
    q = json.loads(p.read_bytes())
    validate(q)
    if len(sys.argv) == 4:
        need(sys.argv[3] == "worker" and os.environ.pop("P0B_PARENT", None) == str(os.getppid()), "worker parent")
        work(q, request_hash)
        return
    pre = preflight(q)
    os.umask(0o077)
    OUT.mkdir(mode=0o700)
    scratch = OUT / "scratch"
    scratch.mkdir()
    cuda = "/usr/local/cuda-11.8"
    env = dict(P0B_PARENT=str(os.getpid()), PATH=f"{PREFIX}/bin:{cuda}/bin:/usr/bin:/bin",
               LD_LIBRARY_PATH=q["ld_library_path"],
               CUDA_VISIBLE_DEVICES=q["gpu"][0], HOME=str(scratch), TMPDIR=str(scratch),
               XDG_CACHE_HOME=str(scratch), CUDA_CACHE_DISABLE="1", MPLBACKEND="Agg")
    status, error = "PASS", None
    with (OUT / "stdout.log").open("xb") as out, (OUT / "stderr.log").open("xb") as err:
        with subprocess.Popen([sys.executable, "-I", "-S", "-B", __file__, str(p), request_hash, "worker"],
                              env=env, stdout=out, stderr=err) as proc:
            try:
                supervise(proc, q)
            except Exception as exc:
                status, error = "FAIL", repr(exc)
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
    attempts = sorted(p.name for p in OUT.glob("*_attempt.json"))
    successes = sorted(p.name for p in OUT.glob("[0-9][0-9]_done.json"))
    counts = dict(forward=len(list(OUT.glob("*_forward_submitted.json"))),
                  backward=len(list(OUT.glob("*_backward_submitted.json"))), updates=0)
    native_totals = dict.fromkeys(q["native_totals"], 0)
    for evidence in sorted(OUT.glob("[0-9][0-9]_gradient_guard.json")):
        for label, count in json.loads(evidence.read_bytes())["native_calls"].items():
            native_totals[label] += count
    if status == "PASS":
        need(native_totals == q["native_totals"], "terminal native counts")
        worker = json.loads((OUT / "worker_pass.json").read_bytes())
        need(len(attempts) == len(successes) == 6
             and counts == worker["counts"] == dict(forward=6, backward=6, updates=0), "completion accounting")
    write(OUT / "completion.json", dict(status=status, error=error, request=request_hash, scope=q["scope"],
          attempts=attempts, successes=successes, submission_counts=counts, native_totals=native_totals, preflight=pre,
          files={p.name: sha(p) for p in OUT.iterdir() if p.is_file()}))
    if status != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()

