"""Bounded RD-1 on the re-bound GPU. Only forward/backward, no step."""
import hashlib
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
from pathlib import Path
from unittest.mock import patch

HOME = Path("/home/jovyan")
STAGE = HOME / "pv_ssm_a3_rd1_vpnyvv_inputs_v1"
OUT = HOME / "pv_ssm_a3_rd1_vpnyvv_results_v1"
HOST = "shu-common-25721452-notebook-vpnyvv-0"
GPU = ["GPU-1b715c07-735d-20b4-0ec3-5e7d849f49c3", "8.9", "550.107.02"]
PREFIX = Path("/opt/conda/envs/adapointr-mamba")
PHASES = ("A1", "A2", "B1", "B2")
GRAD_CAP = 420_000_000
EVIDENCE_RESERVE = 128 << 20


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 << 20), b""):
            h.update(block)
    return h.hexdigest()


def stable_json(path, obj):
    temp = path.with_suffix(".tmp")
    with temp.open("x", encoding="utf-8") as stream:
        json.dump(obj, stream, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    if os.name == "nt":
        temp.rename(path)
    else:
        os.link(temp, path)
        temp.unlink()


def exact(pin):
    p = Path(pin["path"])
    need(p.resolve(strict=True) == p and p.is_file()
         and p.stat().st_size == pin["bytes"] and sha(p) == pin["sha256"], "asset " + str(p))
    return p


def exact_tree(a, b, torch, label="state"):
    need(type(a) is type(b), label + " type")
    if isinstance(a, torch.Tensor):
        need(a.shape == b.shape and a.dtype == b.dtype
             and torch.equal(a.detach().cpu(), b.detach().cpu()), label)
    elif isinstance(a, dict):
        need(a.keys() == b.keys(), label + " keys")
        for k in a:
            exact_tree(a[k], b[k], torch, label + "." + str(k))
    elif isinstance(a, (tuple, list)):
        need(len(a) == len(b), label + " count")
        for i, z in enumerate(a):
            exact_tree(z, b[i], torch, label + "." + str(i))
    else:
        need(a == b, label)


def group_names(model, optimizer):
    names = {id(param): name for name, param in model.named_parameters()}
    return [[names[id(p)] for p in group["params"]] for group in optimizer.param_groups]


def preflight(q):
    need(socket.gethostname() == HOST and os.getuid() == 1000
         and HOME.stat().st_dev == q["mount_device"], "container/mount")
    def smi(field):
        return subprocess.check_output(
            ["/usr/bin/nvidia-smi", "--query-" + field, "--format=csv,noheader,nounits"],
            text=True, timeout=15,
        ).strip()
    gpu = smi("gpu=uuid,compute_cap,driver_version,memory.free").split(", ")
    need(gpu[:3] == GPU and int(gpu[3]) >= 20480 and not smi("compute-apps=pid"), "GPU")
    cg = Path("/sys/fs/cgroup/memory")
    free = int((cg / "memory.limit_in_bytes").read_text()) - int((cg / "memory.usage_in_bytes").read_text())
    need(free >= 12 << 30, "RAM")
    need(shutil.disk_usage(HOME).free >= (8 << 30) + 4 * GRAD_CAP + EVIDENCE_RESERVE, "peak disk")


def write_gradients(path, model, coords, torch):
    gradients, nonfinite, missing = {}, [], []
    for name, p in model.named_parameters():
        if not p.requires_grad:
            continue
        gradients[name] = None if p.grad is None else p.grad.detach().cpu()
        if p.grad is None:
            missing.append(name)
        elif not bool(torch.isfinite(p.grad).all()):
            nonfinite.append(name)
    for name, t in coords.items():
        gradients[name] = None if t.grad is None else t.grad.detach().cpu()
        if t.grad is None:
            missing.append(name)
        elif not bool(torch.isfinite(t.grad).all()):
            nonfinite.append(name)
    temp = path.with_suffix(".tmp")
    with temp.open("xb") as f:
        torch.save(gradients, f)
        f.flush()
        os.fsync(f.fileno())
    need(temp.stat().st_size <= GRAD_CAP, "gradient file cap")
    os.link(temp, path) if os.name != "nt" else temp.rename(path)
    if os.name != "nt":
        temp.unlink()
    return dict(bytes=path.stat().st_size, sha256=sha(path), missing=missing, nonfinite=nonfinite)


def train_backward(model, optimizer, d, g, objective, cdz, modules, torch, folder):
    # Restore the historical native MST synchronization and attest the four counters.
    counts = {kind + "_" + op: 0 for kind in ("chamfer", "mst") for op in ("forward", "backward")}
    def observer(kind, op):
        fn = getattr(modules[kind], op)
        def wrapped(*args):
            counts[kind + "_" + op] += 1
            r = fn(*args)
            if kind == "mst":
                need(r == 1, "native MST return")
                torch.cuda.synchronize()
            return r
        return wrapped

    optimizer.zero_grad(set_to_none=True)
    with ExitStack() as stack:
        for kind in ("chamfer", "mst"):
            for op in ("forward", "backward"):
                stack.enter_context(patch.object(modules[kind], op, observer(kind, op)))
        stable_json(folder / "forward.json", {"attempted": 1})
        q512, p16 = model(d)
        loss, terms, coords, _ = objective(q512, p16, g, cdz, model.penalty_func)
        finite = all(bool(torch.isfinite(x).all()) for x in (loss, *terms, *coords))
        stable_json(folder / "objective.json", dict(finite=finite, totals=(
            [float(loss), *[float(x) for x in terms]] if finite else None)))
        need(finite, "nonfinite forward")
        for t in coords:
            t.retain_grad()
        stable_json(folder / "backward.json", {"attempted": 1})
        loss.backward()
        torch.cuda.synchronize()
    return counts, dict(zip(("@Q128", "@P16"), coords))


def worker(q, letter):
    p0c = runpy.run_path(str(exact(q["p0c_helpers"])))
    p0b = runpy.run_path(str(exact(q["p0b_entry"])))
    construct = p0b["construct"]
    # Rebind only the two removed source roots, retaining the pinned construct implementation.
    construct.__globals__.update(P0A=STAGE / "p0a", CDZ=STAGE / "cdz")
    build, modules, cdz = construct(q)
    contract = p0b["contract"]
    need(Path(contract.__file__).resolve() == exact(q["p0b_contract"]), "objective origin")
    import numpy as np
    import torch

    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    seed = 2026120801
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    model = build()
    opt = p0c["optimizer"](model, torch)
    cp = torch.load(exact(q["checkpoint"]), map_location="cpu", weights_only=True, mmap=True)
    names = group_names(model, opt)
    need(names == q["parameter_groups"], "AdamW parameter names/order")
    def summaries():
        return dict(parameters=p0c["digest"](model.named_parameters()),
                    buffers=p0c["digest"](model.named_buffers()),
                    rng=p0c["rng_digest"](torch, np),
                    grid=p0c["digest"]([("grid", model.upsample_net.folding_seed)]))
    stable_json(OUT / (letter + "_initial.json"), summaries())
    need(summaries() == q["expected_init"], "initial C construction")
    cases = q["step3"]["case_ids"]
    pairs = [contract.load_pair(q["inputs"][k]) for k in cases]
    d, g = [torch.from_numpy(np.stack(x)).cuda().contiguous() for x in zip(*pairs)]
    for index in (1, 2):
        folder = OUT / (letter + str(index))
        folder.mkdir()
        p0c["publish_step_attempt"](folder / "attempt.json", q["step3"])
        opt.zero_grad(set_to_none=True)
        p0c["restore"](model, opt, cp, q["step2"], torch, np)
        exact_tree(p0c["snapshot"](model, opt, q["step2"], cp["loss"], torch, np), cp, torch)
        need(group_names(model, opt) == names and all(m.training for m in model.modules()), "mode/groups")
        before = summaries()
        stable_json(folder / "before.json", before)
        need(before == q["expected_step2"], "restored historical state")
        torch.cuda.reset_peak_memory_stats()
        counts, coords = train_backward(model, opt, d, g, contract.objective, cdz, modules, torch, folder)
        grads = write_gradients(folder / "raw_gradients.pt", model, coords, torch)
        free, total = torch.cuda.mem_get_info()
        after = summaries()
        stable_json(folder / "observations.json", dict(
            gradients=grads, native_counts=counts, before=before, after=after, free=free,
            allocated=torch.cuda.max_memory_allocated(), reserved=torch.cuda.max_memory_reserved(),
        ))
        need(before["parameters"] == after["parameters"], "unexpected parameter mutation")
        exact_tree(opt.state_dict(), cp["optimizer"], torch, "post-backward AdamW state")
        need(not grads["missing"] and not grads["nonfinite"] and all(v == 2 for v in counts.values())
             and free >= max(2 << 30, (total+9)//10), "gradient/native/resource guard")
        p0c["check_step_budget"](folder / "attempt.json", 180)
        stable_json(folder / "done.json", dict(forward=1, backward=1, updates=0))
        del coords


def main():
    need(len(sys.argv) in (3,4), "CLI")
    request = Path(sys.argv[1])
    need(request.parent == STAGE and request.resolve() == request and sha(request) == sys.argv[2], "request pin")
    q = json.loads(request.read_bytes())
    validated = dict(status="AWAITING_EXPLICIT_EXECUTION_AUTHORIZATION", schema="SSM_A3_RD1_NEW_GPU_V1",
                     host=HOST, gpu=GPU, order=list(PHASES), forward=4, backward=4, updates=0)
    need(all(q.get(k) == v for k,v in validated.items()), "scope")
    need(exact(q["entry"]) == Path(__file__), "entry")
    need(Path(sys.executable).resolve() == exact(q["interpreter"]), "interpreter")
    need(q["step2"]["fold"] == q["step3"]["fold"] == "C"
         and q["step2"]["step"] == 2 and q["step3"]["step"] == 3
         and len(q["step3"]["case_ids"]) == len(q["inputs"]) == 8
         and set(q["step3"]["case_ids"]) == set(q["inputs"]), "fixed batch")
    if len(sys.argv) == 4:
        letter = sys.argv[3]
        need(letter in ("A","B") and os.environ.pop("RD1_PARENT",None) == str(os.getppid())
             and "CUBLAS_WORKSPACE_CONFIG" not in os.environ, "worker origin")
        worker(q, letter)
        return
    need(not os.path.lexists(OUT), "fresh output")
    for pin in q["asset_pins"]:
        exact(pin)
    preflight(q)
    OUT.mkdir()
    scratch = OUT / "scratch"
    scratch.mkdir()
    cuda = "/usr/local/cuda-11.8"
    env = dict(RD1_PARENT=str(os.getpid()), PATH=f"{PREFIX}/bin:{cuda}/bin:/usr/bin:/bin",
               LD_LIBRARY_PATH=f"{PREFIX}/lib/python3.10/site-packages/torch/lib:{cuda}/lib64:{PREFIX}/lib",
               CUDA_VISIBLE_DEVICES=GPU[0], HOME=str(scratch), TMPDIR=str(scratch),
               XDG_CACHE_HOME=str(scratch), CUDA_CACHE_DISABLE="1", MPLBACKEND="Agg")
    stable_json(OUT / "start.json", dict(request_sha256=sys.argv[2], gpu=GPU, env=env))
    p0c = runpy.run_path(str(exact(q["p0c_helpers"])))
    beginning = time.monotonic()
    try:
        for letter in ("A", "B"):
            start = time.monotonic()
            with (OUT / (letter + ".log")).open("xb") as log, subprocess.Popen(
                [sys.executable, "-I", "-S", "-B", __file__, str(request), sys.argv[2], letter],
                env=env, stdout=log, stderr=subprocess.STDOUT
            ) as child:
                try:
                    while child.poll() is None:
                        need(time.monotonic()-start < 900 and time.monotonic()-beginning < 1800, "worker budget")
                        for label in (letter + "1", letter + "2"):
                            folder = OUT / label
                            if (folder/"attempt.ready").exists() and not (folder/"done.json").exists():
                                p0c["check_step_budget"](folder/"attempt.json", 180)
                        time.sleep(.2)
                    need(child.returncode == 0, "worker exit")
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait()
        need(all((OUT / phase / "done.json").is_file() for phase in PHASES), "incomplete four-pass ledger")
    except Exception as exc:
        stable_json(OUT / "completion.json", dict(status="FAIL", error=str(exc), updates=0))
        raise
    stable_json(OUT / "completion.json", dict(status="PASS_COLLECTION", order=PHASES,
                                             forward=4, backward=4, updates=0))


if __name__ == "__main__":
    main()
