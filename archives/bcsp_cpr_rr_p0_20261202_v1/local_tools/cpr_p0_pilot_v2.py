"""Authorized two-case CPR-P0b CPU supervisor and isolated case worker."""
import argparse
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import time
from datetime import datetime

for name, value in {"CUDA_VISIBLE_DEVICES": "", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
                    "OMP_NUM_THREADS": "1"}.items():
    os.environ[name] = value

import numpy as np
import psutil
import scipy

SIZE = 8192
PILOTS = {"C": "train__001__bilateral", "D": "train__004__bilateral"}
ORACLES = {"O1": 1, "O2": 2, "C1": 1, "O3": 3, "C2": 2}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def exact(record):
    path = Path(record["path"])
    require(path.is_absolute() and path.resolve() == path and path.is_file(), "frozen regular path")
    data = path.read_bytes()
    require((len(data), sha(data)) == (record["bytes"], record["sha256"]), f"frozen bytes {path}")
    return data


def load_bound(record, name):
    path = record["path"]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    exec(compile(exact(record), path, "exec"), mod.__dict__)
    return mod


def save(path, body):
    raw = (json.dumps(body, ensure_ascii=False, allow_nan=False) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    require(path.read_bytes() == raw, "JSON read-back")
    return sha(raw)


def validated(a):
    require(sys.flags.isolated and sys.dont_write_bytecode, "isolated CPU interpreter")
    req = Path(a.request).resolve()
    raw = req.read_bytes()
    require(sha(raw) == a.request_sha256, "request SHA256 mismatch")
    q = json.loads(raw)
    auth = json.loads(exact(dict(path=str(Path(a.authorization).resolve()),
                                 bytes=Path(a.authorization).stat().st_size, sha256=a.authorization_sha256)))
    require(auth == dict(request_sha256=a.request_sha256, explicit_user_authorization=True,
                         scope="CPR_P0B_FIXED_TWO_CASES_ONCE"), "separate authorization")
    require(q["schema"] == "bcsp-cpr-p0b-pair-v1" and q["cases"] == PILOTS
            and q["single_attempt"] is True and q["automatic_retry"] is False,
            "two fixed cases, one attempt")
    require(q["runtime"] == dict(executable=str(Path(sys.executable).resolve()),
                                 python=sys.version.split()[0], numpy=np.__version__,
                                 scipy=scipy.__version__, psutil=psutil.__version__), "frozen runtime")
    require(Path(q["entry"]["path"]) == Path(__file__).resolve(), "bound launcher")
    exact(q["entry"])
    limits = q["limits"]
    require(0 < limits["seconds_each"] <= 180 and 0 < limits["rss_bytes"] <= 8*2**30
            and 0 < limits["output_bytes"] <= 16*2**30 and limits["disk_free_bytes"] >= 24*2**30,
            "frozen resources")
    deadline = datetime.fromisoformat(q["deadline"])
    require(deadline.utcoffset() is not None and datetime.now(deadline.tzinfo) < deadline, "deadline")
    output = Path(q["output"])
    require(output.is_absolute() and output.resolve() == output and output.parent.is_dir(), "output path")
    return q, deadline, output


def load_case(bind, case_id):
    case = bind["case"]
    require(case["case_id"] == case_id, "case identity")
    with np.load(io.BytesIO(exact(case["reference"])), allow_pickle=False) as z:
        ref = {k: z[k] for k in z.files}
    with np.load(io.BytesIO(exact(case["point_file"])), allow_pickle=False) as z:
        gt = z["implant"]
    n, s = [], []
    with tarfile.open(fileobj=io.BytesIO(exact(bind["archive"])), mode="r:gz") as tar:
        for arm, dest in (("N", n), ("S", s)):
            record = bind["members"][arm]
            member = tar.getmember(record["name"])
            require(member.isfile() and member.size == record["bytes"], "tar member type or size")
            raw = tar.extractfile(member).read()
            require(sha(raw) == record["sha256"], "tar member hash")
            with np.load(io.BytesIO(raw), allow_pickle=False) as z:
                dest.append({k: z[k] for k in z.files})
            require({k: sha(v.tobytes()) for k, v in dest[0].items()} == record["arrays_sha256"], "arrays")
    historic = [json.loads(line) for line in exact(bind["score_outputs"]["model_scores.jsonl"]).splitlines()]
    old = {r["arm"]: r for r in historic if r["case_id"] == case_id and r["arm"] in "NS"}
    require(set(old) == set("NS"), "historical score pair")
    return n[0], s[0], ref, gt, case["normalization"], old


def original_score(scorer, metric, arr, ref, a2, gt, norm):
    captured = {}

    class Observer:
        def __getattr__(self, name):
            return getattr(metric, name)

        def nearest(self, query, points):
            value = metric.nearest(query, points)
            if query is ref["a_centers"] and len(points) in (256, SIZE):
                captured["dense" if len(points) == SIZE else "coarse"] = value
            return value

    result = scorer.score_prediction(Observer(), arr, ref, a2, gt, norm)
    require(set(captured) == {"coarse", "dense"} and all(np.isfinite(d).all() for d in captured.values()),
            "original A1 distance capture")
    weights = ref["a_weights"]
    for stage, distances in captured.items():
        for label, mask in (("J", ref["a_is_j"]), ("E", ~ref["a_is_j"])):
            for t in (.5, 1., 3.):
                result[stage][f"{label}_Cover_at_{t:g}"] = float(np.average(distances[mask] <= t, weights=weights[mask]))
    return result, captured["dense"]


def check_historical(now, old):
    require(now["severe_geometry"] == old["severe_geometry"], "historical serious case identity")
    for stage in ("coarse", "dense"):
        for key, value in now[stage].items():
            if key == "radius_gyration_ratio":
                continue
            factor = 100 if "Cover" in key or key == "far20" else 1
            require(abs(value - old[stage][key])*factor <= 1e-4, f"historical endpoint {stage}/{key}")


def independent_trace(core, graph, ids, start, trace, native, reverse, layer):
    selected = set(int(i) for i in start)
    previous = 0
    near, far, rank, cap = core.risk_flags(reverse, SIZE)
    support = np.zeros(native.shape, np.int32)
    quota = np.bincount(start % SIZE // 32, minlength=256)
    def faces(index, level):
        lo, hi = graph.offsets[index:index+2]
        rows = graph.faces[lo:hi]
        return rows if level else rows[graph.inside2[lo:hi]]
    for i in start:
        for level in range(2):
            support[level, faces(i, level)] += 1
    near_count, far_count = int(near[start].sum()), int(far[start].sum())
    for move in trace["accepted"]:
        a, b = move["remove"], move["add"]
        require(a in selected and b not in selected and previous < move["evaluated"] <= trace["proposals"],
                "accepted trace lineage")
        pa, pb = a % SIZE // 32, b % SIZE // 32
        require((layer != 1 or a % SIZE == b % SIZE)
                and (layer != 2 or pa == pb), "replayed slot quota")
        quota[pa] -= 1
        quota[pb] += 1
        require(layer != 3 or (quota[pa] >= 8 and quota[pb] <= 64), "replayed parent quota")
        near_count += int(near[b]) - int(near[a])
        far_count += int(far[b]) - int(far[a])
        require(near_count >= rank and far_count <= cap, "replayed reverse risk")
        for level in range(2):
            rem, add = faces(a, level), faces(b, level)
            support[level, rem] -= 1
            support[level, add] += 1
            require((support[level, rem] >= native[level, rem]).all(), "replayed native coverage")
        selected.remove(a)
        selected.add(b)
        previous = move["evaluated"]
    require(sorted(selected) == ids.tolist(), "trace endpoint")
    core.validate_selection(ids, layer, SIZE, 32, 8)
    require(near[ids].sum() >= rank and far[ids].sum() <= cap, "final reverse risk")
    require(sum(r["evaluated"] for r in trace["rounds"]) == trace["proposals"]
            and sum(trace["rejection"].values()) + len(trace["accepted"]) <= trace["proposals"] <= 32768,
            "proposal ledger")
    return support > 0


def worker(q, fold, output):
    require(output.is_dir() and not any(output.iterdir()), "fresh case staging directory")
    for name in ("torch", "mamba_ssm"):
        require(name not in sys.modules, "model runtime imported")
    core = load_bound(q["core"], "cpr_cpu_core")
    receipt = json.loads(exact(q["p0a"]))
    require(receipt["status"] == "PASS_CPR_P0A_LOCAL_READONLY_ASSET_DELTA", "P0a evidence")
    bind = dict(receipt["folds"][fold])
    case_id = PILOTS[fold]
    bind.update(next(c for c in bind["cases"] if c["case"]["case_id"] == case_id))
    bind["archive"] = bind["assets"]["archive"]
    scorer = load_bound(bind["assets"]["scorer"], "cpr_frozen_scorer")
    metric = load_bound(bind["assets"]["metrics"], "cpr_frozen_metric")
    times = {}
    start = time.monotonic()
    n, s, ref, gt, norm, old = load_case(bind, case_id)
    pred = np.concatenate([n["prediction"], s["prediction"]])
    world = metric.world_points(pred, norm)
    centers = ref["a_centers"]
    a2 = metric.a2_reference(ref)[0]
    gt = metric.world_points(gt, norm)
    weights = core.weights_pp(ref["a_weights"], ref["a_is_j"])
    times["load"] = time.monotonic()-start
    t = time.monotonic()
    nn, dn = original_score(scorer, metric, n, ref, a2, gt, norm)
    ss, ds = original_score(scorer, metric, s, ref, a2, gt, norm)
    check_historical(nn, old["N"])
    check_historical(ss, old["S"])
    times["historical_score_replay"] = time.monotonic()-t
    t = time.monotonic()
    graph = core.build_graph(world, centers)
    native, union = [np.asarray([d <= x for x in core.THRESHOLDS]) for d in (dn, np.minimum(dn, ds))]
    require(np.array_equal(core.counts_for(graph, np.arange(2*SIZE)<SIZE, len(dn)) > 0, native),
            "native graph mask differs from scorer")
    require(np.array_equal(core.counts_for(graph, np.ones(2*SIZE,bool), len(dn)) > 0, union),
            "union graph mask differs from scorer")
    reverse = metric.nearest(world, a2)
    times["graph_and_risk_audit"] = time.monotonic()-t
    del a2
    t = time.monotonic()
    selections = {"F": core.fps(world, SIZE)}
    times["FPS"] = time.monotonic()-t
    traces, cached_masks, starts = {}, {}, {}
    for arm, prior in (("O1", None), ("O2", "O1"), ("C1", "O1"), ("O3", "O2"), ("C2", "O2")):
        t = time.monotonic()
        initial = np.arange(SIZE) if prior is None else selections[prior]
        ids, counts, trace = core.search(graph, weights, reverse, initial, layer=ORACLES[arm])
        selections[arm], cached_masks[arm], traces[arm], starts[arm] = ids, counts > 0, trace, initial
        if arm.startswith("O"):
            layer = ORACLES[arm]
            selections[f"Rand{layer}"] = core.random_match(ids, fold, case_id, layer)
        times[arm] = time.monotonic()-t
    a2 = metric.a2_reference(ref)[0]
    t = time.monotonic()
    results = {"N": nn, "S": ss}
    dist = {"N": dn, "S": ds}
    for arm, ids in selections.items():
        arr = dict(n, prediction=pred[ids], parent_index=(ids % SIZE)//32)
        results[arm], dist[arm] = original_score(scorer, metric, arr, ref, a2, gt, norm)
        mask = np.asarray([dist[arm] <= threshold for threshold in core.THRESHOLDS])
        require(not (mask & ~union).any(), "union bound")
        if arm in ORACLES:
            require(np.array_equal(mask, cached_masks[arm]) and not (native & ~mask).any(), "hard mask scorer audit")
            replayed = independent_trace(core, graph, ids, starts[arm], traces[arm], native, reverse, ORACLES[arm])
            require(np.array_equal(replayed, mask), "trace/scorer coverage")
            require(results[arm]["dense"]["reverse_A2_P95_mm"] <= nn["dense"]["reverse_A2_P95_mm"]+.5
                    and round(SIZE*results[arm]["dense"]["far20"]) <= round(SIZE*nn["dense"]["far20"])+20,
                    "original scorer risk")
    transfers = {}
    for arm, d in dist.items():
        mask = np.asarray([d <= threshold for threshold in core.THRESHOLDS])
        part = {}
        for j, tau in enumerate(core.THRESHOLDS):
            nmask, pmask = native[j], mask[j]
            terms = [weights[:, v].sum(axis=1) for v in
                     (~nmask & pmask, nmask & ~pmask, nmask & pmask, ~nmask & ~pmask)]
            require(np.allclose(np.sum(terms, axis=0), 100, rtol=0, atol=1e-8), "area conservation")
            require(np.allclose(terms[0]-terms[1], weights[:, pmask].sum(axis=1)-weights[:, nmask].sum(axis=1),
                                rtol=0, atol=1e-8), "transfer conservation")
            part[str(tau)] = {r: dict(zip(("Gain", "Loss", "Retained", "Miss", "Net"),
                                        [float(v[k]) for v in (*terms, terms[0]-terms[1])]))
                              for k, r in enumerate(("J", "E"))}
        transfers[arm] = part
    times["independent_final_scoring_audit"] = time.monotonic()-t
    with (output/"arrays.npz").open("xb") as stream:
        np.savez_compressed(stream, csr_offsets=graph.offsets, csr_faces=graph.faces, csr_inside2=graph.inside2,
                            reverse=reverse, native=native, union=union,
                            **{f"ids_{k}":v for k,v in selections.items()},
                            **{f"distance_{k}":v for k,v in dist.items()})
    array_sha = sha((output/"arrays.npz").read_bytes())
    save(output/"case_result.json", dict(fold=fold, case_id=case_id, times=times, results=results, transfers=transfers,
         traces=traces, union_coverage_pp=[(weights[:,m].sum(axis=1)).tolist() for m in union],
         edges=len(graph.faces), array_sha256=array_sha, full_cpu_scores=len(results),
         model_loads=0, forward_calls=0, optimizer_steps=0, seconds=time.monotonic()-start))


def supervise(q, deadline, output, a):
    limits = q["limits"]
    require(not os.path.lexists(output), "output already exists")
    free = shutil_disk(output.parent)
    require(free >= limits["disk_free_bytes"] and psutil.virtual_memory().available >= limits["rss_bytes"], "available resources")
    require((deadline-datetime.now(deadline.tzinfo)).total_seconds() > 2*limits["seconds_each"], "deadline does not fit both cases")
    exact(q["core"])
    exact(q["p0a"])
    output.mkdir()
    save(output/"claim.json", dict(request_sha256=a.request_sha256, authorization_sha256=a.authorization_sha256))
    ledger = {}
    try:
        for fold in PILOTS:
            require(shutil_disk(output) >= limits["disk_free_bytes"]
                    and psutil.virtual_memory().available >= limits["rss_bytes"], "per-case available resources")
            folder = output/fold
            folder.mkdir()
            cmd = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--request", a.request,
                   "--request-sha256", a.request_sha256, "--authorization", a.authorization,
                   "--authorization-sha256", a.authorization_sha256, "--worker", fold]
            start = time.monotonic()
            peak = 0
            with (output/f"{fold}_worker.log").open("xb") as log:
                with subprocess.Popen(cmd, stdout=log, stderr=log) as proc:
                    try:
                        while proc.poll() is None:
                            try:
                                p = psutil.Process(proc.pid)
                                rss = p.memory_info().rss + sum(c.memory_info().rss for c in p.children(recursive=True))
                            except psutil.NoSuchProcess:
                                rss = 0
                            peak = max(peak, rss)
                            size = sum(p.stat().st_size for p in output.rglob("*") if p.is_file())
                            require(peak <= limits["rss_bytes"] and size <= limits["output_bytes"]
                                    and datetime.now(deadline.tzinfo) < deadline
                                    and time.monotonic()-start <= limits["seconds_each"], "pilot resource limit")
                            time.sleep(.1)
                        require(proc.returncode == 0, f"case {fold} worker exit {proc.returncode}")
                    except BaseException:
                        if proc.poll() is None:
                            proc.kill()
                            proc.wait()
                        raise
            require(time.monotonic()-start <= limits["seconds_each"] and datetime.now(deadline.tzinfo) < deadline
                    and sum(p.stat().st_size for p in output.rglob("*") if p.is_file()) <= limits["output_bytes"],
                    "final resource limit")
            raw = (folder/"case_result.json").read_bytes()
            result = json.loads(raw)
            require(result["fold"] == fold and result["case_id"] == PILOTS[fold]
                    and result["full_cpu_scores"] == 11 and
                    sha((folder/"arrays.npz").read_bytes()) == result["array_sha256"], "case result identity")
            ledger[fold] = dict(sampled_peak_rss=peak, seconds=time.monotonic()-start, result_sha256=sha(raw))
        save(output/"completion.json", dict(status="PILOT_PAIR_COMPLETE_AWAITING_FORMAL_AUDIT", cases=ledger))
    except BaseException as error:
        save(output/"failure.json", dict(status="FAILED_STOP_NO_RETRY", error=repr(error), complete=ledger))
        raise


def shutil_disk(path):
    import shutil
    return shutil.disk_usage(path).free


def main():
    parser = argparse.ArgumentParser()
    for name in ("request", "request-sha256", "authorization", "authorization-sha256"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--worker", choices=tuple(PILOTS))
    a = parser.parse_args()
    q, deadline, output = validated(a)
    if a.worker:
        claim = json.loads((output/"claim.json").read_bytes())
        require(claim == dict(request_sha256=a.request_sha256, authorization_sha256=a.authorization_sha256),
                "parent execution claim")
        worker(q, a.worker, output/a.worker)
    else:
        supervise(q, deadline, output, a)


if __name__ == "__main__":
    main()

