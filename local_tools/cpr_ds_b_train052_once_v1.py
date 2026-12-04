"""One authorized CPU engineering pilot, with a barrier before label access."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import numpy as np
import psutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cpr_ds_b_case_v1 import FROZEN_KEYS, guard, load
from cpr_ds_b_probe_v1 import probe, require
from cpr_ds_b_truth_v1 import evaluate
import cpr_p1_rt210_readout_once_v1 as kernel

IDS = ["train__052__" + item for item in
       ("bilateral", "frontoorbital", "parietotemporal", "random_1", "random_2")]
GIB = 1 << 30
LIMITS = dict(seconds=900, rss_bytes=8*GIB, free_ram=10*GIB, free_disk=24*GIB,
              output_bytes=16*GIB)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def bound(rec):
    require(set(rec) == {"path", "bytes", "sha256"}, "file binding schema")
    p = Path(rec["path"])
    require(p.is_absolute() and p.resolve(strict=True) == p and p.is_file() and
            p.stat().st_size == rec["bytes"], "exact regular path and size")
    return p


def checked(rec):
    p = bound(rec)
    raw = p.read_bytes()
    require(digest(raw) == rec["sha256"], "changed file " + p.name)
    return raw


def write(path, raw):
    with path.open("xb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    require(path.read_bytes() == raw, "write/readback")
    return dict(path=str(path), bytes=len(raw), sha256=digest(raw))


def json_bytes(contents):
    return (json.dumps(contents, allow_nan=False, indent=2) + "\n").encode()


def baseline_ids(a, r, b, f):
    """Independent scalar replay of the frozen GD51 policy."""
    outside = set(range(len(a))) - set(f)
    tr, tb, ti = r.dtype.type(.70), b.dtype.type(.20), r.dtype.type(.05)
    d = sorted((j for j in f if r[j] >= tr and b[j] <= tb),
               key=lambda j: (-a[j], -r[j], b[j], j))
    l = sorted((j for j in outside if r[j] <= ti), key=lambda j: (a[j], r[j], j))
    pairs = []
    for j, k in zip(d[:409], l[:409]):
        if a[j] <= a[k]:
            break
        pairs.append((j, k))
    return np.asarray(pairs, dtype=np.int64).reshape(-1, 2).T


def visible(job):
    root = Path(job["torch_root"])
    sys.path.insert(0, str(root))
    import torch
    require(torch.__version__ == job["torch_version"] and torch.version.cuda is None and
            Path(torch.__file__).resolve().is_relative_to(root), "bound CPU Torch runtime")
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(0)
    models = {task: kernel.model(torch).requires_grad_(False).eval() for task in kernel.TASKS}
    # Complete lazy Torch/NPZ imports using artificial bytes before closing the file guard.
    warm = io.BytesIO()
    torch.save(dict(state=models["A"].state_dict()), warm)
    warm.seek(0)
    torch.load(warm, weights_only=True, map_location="cpu")
    paths = [bound(job[name]) for name in ("visible", "normalized")]
    paths.extend(bound(rec) for rec in job["heads"].values())
    guard(paths, Path(job["output"]))
    start = time.monotonic()
    for task, model in models.items():
        pack = torch.load(io.BytesIO(checked(job["heads"][task])),
                          weights_only=True, map_location="cpu")
        require((pack["arm"], pack["task"], pack["step"]) == ("GD", task, 400), "head identity")
        model.load_state_dict(pack["state"], strict=True)
    with np.load(io.BytesIO(checked(job["visible"])), allow_pickle=False) as z:
        u, f = z["world"], z["F"]
    with np.load(io.BytesIO(checked(job["normalized"])), allow_pickle=False) as z:
        x = z["features"]
    require(x.shape == (16384, 72) and x.dtype == np.float32 and np.isfinite(x).all(),
            "frozen normalized feature contract")
    features = kernel.masked(x[None], np.array([0]), np.arange(16384)[None], None, "GD")
    state = lambda: [kernel.tensor_sha(t) for m in models.values() for t in m.state_dict().values()]
    before, rng = state(), kernel.tensor_sha(torch.get_rng_state())
    readout_start = time.monotonic()
    with torch.inference_mode():
        raw = [m(torch.from_numpy(features)).flatten() for m in models.values()]
        require(all(bool(y.isfinite().all()) for y in raw) and
                bool((raw[0] <= np.log1p(1e6)).all()), "frozen GD finite/domain")
        a = torch.expm1(raw[0].clamp_min(0)).numpy()
        r, b = (torch.sigmoid(y).numpy() for y in raw[1:])
    require(before == state() and rng == kernel.tensor_sha(torch.get_rng_state()), "GD state/RNG change")
    probe_start = time.monotonic()
    t, l = baseline_ids(a, r, b, f)
    answer = probe(u, f, a, r, b, t, l)
    proof = dict(load_s=readout_start-start, gd_readout_s=probe_start-readout_start,
                 graph_and_replay_s=time.monotonic()-probe_start, gd_calls=3,
                 k=int(answer["k"]), states=len(answer["states"]), state_sha256=before, rng_sha256=rng)
    return answer, proof


def truth(job):
    paths = [bound(job[name]) for name in ("frozen", "reference")]
    guard(paths, Path(job["output"]))
    start = time.monotonic()
    frozen = load(job["frozen"], FROZEN_KEYS, job["case_id"])
    with np.load(io.BytesIO(checked(job["reference"])), allow_pickle=False) as z:
        ref = [z[key] for key in ("A1", "A1_area", "A1_is_J")]
    require(len(ref[0]) == job["a1_rows"], "frozen physical A1 row count")
    score_start = time.monotonic()
    answer = evaluate(frozen, *ref)
    return answer, dict(load_s=score_start-start, true_responsibility_s=time.monotonic()-score_start,
                        a1_rows=len(ref[0]), states=len(answer["states"]))


def worker(mode):
    q = json.load(sys.stdin)
    base = {"case_id", "output"}
    keys = {"visible", "normalized", "heads", "torch_root", "torch_version"} if mode == "visible" else {
        "frozen", "reference", "a1_rows"}
    require(set(q) == base | keys and q["case_id"] in IDS, "worker job schema")
    out = Path(q["output"])
    require(out.is_absolute() and out.parent.resolve(strict=True) == out.parent and
            not os.path.lexists(out), "fresh worker output")
    w = io.BytesIO()
    np.savez(w, check=np.arange(1))
    w.seek(0)
    with np.load(w, allow_pickle=False) as z:
        require(z["check"].item() == 0, "NPZ warmup")
    data, stats = (visible if mode == "visible" else truth)(q)
    payload = io.BytesIO()
    np.savez(payload, case_id=np.asarray(q["case_id"]), **data)
    print(json.dumps(dict(case_id=q["case_id"], mode=mode, stats=stats,
                          artifact=write(out, payload.getvalue())), allow_nan=False))


def resources(out):
    return dict(free_ram=psutil.virtual_memory().available, free_disk=shutil.disk_usage(out.parent).free)


def condition(q):
    require(q["schema"] == "bcsp-cpr-ds-b-train052-v1" and q["limits"] == LIMITS and
            q["order"] == IDS and list(q["cases"]) == IDS and
            set(q["heads"]) == set(kernel.TASKS), "frozen scope")
    require(q["status"] == "AWAITING_EXPLICIT_AUTHORIZATION" and
            Path(sys.executable).resolve() == Path(q["python"]).resolve(), "request identity")
    out = Path(q["output"])
    require(out.is_absolute() and out.parent.resolve(strict=True) == out.parent and
            not os.path.lexists(out), "fresh attempt directory")
    for key, value in resources(out).items():
        require(value >= LIMITS[key], f"startup {key}: {value} < {LIMITS[key]}")
    for rec in [*q["assets"], *q["heads"].values()]:
        checked(rec)
    for row in q["cases"].values():
        for kind in ("visible", "normalized"):
            checked(row[kind])
        bound(row["reference"])
    return out


def child(mode, job, out, deadline):
    env = os.environ | {key: "1" for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS",
                                            "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")}
    prefix = out / (job["case_id"] + "_" + mode)
    peak = 0
    with prefix.with_suffix(".stdout").open("xb") as so, prefix.with_suffix(".stderr").open("xb") as se:
        with subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker", mode],
                              stdin=subprocess.PIPE, stdout=so, stderr=se, env=env) as p:
            p.stdin.write(json_bytes(job))
            p.stdin.close()
            proc = psutil.Process(p.pid)
            try:
                while p.poll() is None:
                    require(time.monotonic() < deadline, "pilot wall limit")
                    try:
                        peak = max(peak, proc.memory_info().rss)
                    except psutil.NoSuchProcess:
                        break
                    require(peak <= LIMITS["rss_bytes"], "worker RSS limit")
                    require(sum(x.stat().st_size for x in out.iterdir()) <= LIMITS["output_bytes"],
                            "pilot output limit")
                    time.sleep(.10)
            finally:
                if p.poll() is None:
                    p.kill()
                p.wait(timeout=10)
            require(p.returncode == 0, "failed worker " + prefix.name)
    result = json.loads(prefix.with_suffix(".stdout").read_bytes())
    require(result["case_id"] == job["case_id"] and result["mode"] == mode and
            result["artifact"]["path"] == job["output"], "worker receipt identity")
    checked(result["artifact"])
    return result | {"sampled_peak_rss_bytes": peak}


def main(args):
    started = time.monotonic()
    raw = Path(args.request).read_bytes()
    require(digest(raw) == args.sha256, "request SHA256 mismatch")
    q = json.loads(raw)
    auth = json.loads(Path(args.authorization).read_bytes())
    require(auth == dict(request_sha256=args.sha256, authorize_once=True), "single-use authorization")
    out = condition(q)
    deadline = started + LIMITS["seconds"]
    require(time.monotonic() < deadline, "pilot wall limit")
    out.mkdir()
    write(out/"attempt.json", json_bytes(dict(request_sha256=args.sha256, order=IDS)))
    reports = {"visible": [], "truth": []}
    try:
        for mode in reports:
            for i, cid in enumerate(IDS):
                row = q["cases"][cid]
                job = dict(case_id=cid, output=str(out / f"{cid}_{mode}.npz"))
                if mode == "visible":
                    job.update({key: row[key] for key in ("visible", "normalized")})
                    job.update({key: q[key] for key in ("heads", "torch_root", "torch_version")})
                else:
                    require(len(reports["visible"]) == 5, "all visible artifacts must be frozen first")
                    job.update(frozen=reports["visible"][i]["artifact"], reference=row["reference"],
                               a1_rows=row["a1_rows"])
                reports[mode].append(child(mode, job, out, deadline))
            if mode == "visible":
                write(out/"visible_barrier.json", json_bytes(reports["visible"]))
        require(time.monotonic() < deadline, "pilot wall limit")
        write(out/"completion.json", json_bytes(dict(status="COMPLETE_AWAITING_FREEZE",
             request_sha256=args.sha256, wall_s=time.monotonic()-started, reports=reports,
             counts=dict(cases=5, gd_readout=15, donor_forward=0, fc=0, optimizer_steps=0))))
    except Exception as error:
        write(out/"failure.json", json_bytes(dict(status="FAILED_STOP_NO_RETRY",
              request_sha256=args.sha256, error=str(error), reports=reports)))
        raise


if __name__ == "__main__":
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "isolated -I -B")
    cli = argparse.ArgumentParser()
    cli.add_argument("--worker", choices=("visible", "truth"))
    cli.add_argument("--request")
    cli.add_argument("--sha256")
    cli.add_argument("--authorization")
    args = cli.parse_args()
    if args.worker:
        worker(args.worker)
    else:
        main(args)
