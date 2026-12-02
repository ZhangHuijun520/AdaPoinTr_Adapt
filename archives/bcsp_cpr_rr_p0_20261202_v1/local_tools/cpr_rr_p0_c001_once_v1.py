"""Single authorized local CPR-RR-P0 C001 pilot."""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import sys
import threading
import time

os.environ.update(CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1",
                  OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import psutil
import scipy

import audit_cpr_p0b_readonly_v1 as previous_audit
import audit_cpr_rr_p0_v1 as audit
import cpr_p0_pilot_v2 as pilot
import cpr_rr_p0_v1 as rr


CASE = "train__001__bilateral"
SCOPE = "CPR_RR_P0_C001_DUAL_ARM_ONCE"
GIB = 2**30


def guard(readable, output, writable):
    """Guard explicit Python file access for this entry's frozen asset graph."""
    reads = {Path(p).resolve() for p in readable} | writable

    def checked(path):
        pilot.require(not isinstance(path, int), "unbound file descriptor")
        return Path(os.fsdecode(path)).resolve()

    def hook(event, args):
        if event == "open":
            path, _, flags = args
            writing = flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)
            pilot.require(checked(path) in (writable if writing else reads), "unbound file access")
        elif event == "os.mkdir":
            pilot.require(checked(args[0]) == output, "unbound directory creation")
        elif event == "os.rename":
            src, dest = map(checked, args[:2])
            pilot.require(src in writable and dest in writable and src.name == dest.name + ".tmp"
                          and not dest.exists(), "unbound or overwriting rename")
        elif event in {"os.remove", "os.rmdir", "os.chmod", "os.chown", "os.utime", "os.truncate",
                       "os.link", "os.symlink", "os.system", "subprocess.Popen"} or event.startswith("socket."):
            raise PermissionError("blocked operation " + event)

    sys.addaudithook(hook)


def publish(output, name, raw):
    path = output / name
    stage = output / (name + ".tmp")
    with stage.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    pilot.require(stage.read_bytes() == raw, "output read-back")
    os.rename(stage, path)
    return dict(bytes=len(raw), sha256=pilot.sha(raw))


def json_bytes(obj):
    return (json.dumps(obj, allow_nan=False, ensure_ascii=False) + "\n").encode()


def resources(output, limits):
    pilot.require(psutil.virtual_memory().available >= limits["ram_bytes"], "available RAM below reserve")
    pilot.require(shutil.disk_usage(output.parent).free >= limits["disk_bytes"], "free disk below reserve")


def run(q, output, started, request_sha):
    from io import BytesIO

    bind = q["binding"]
    scorer = pilot.load_bound(bind["assets"]["scorer"], "rr_bound_scorer")
    metric = pilot.load_bound(bind["assets"]["metrics"], "rr_bound_metric")
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    records = [*q["sources"], *q["anchors"], *bind["assets"].values(), bind["archive"],
               bind["case"]["reference"], bind["case"]["point_file"], *bind["score_outputs"].values(),
               q["parent_result"], q["parent_arrays"]]
    read_paths = [r["path"] for r in records]
    files = ("arrays.npz", "pilot.json", "failure.json")
    writable = {output / (name + suffix) for name in files for suffix in ("", ".tmp")}
    # Resolve NumPy's lazy ZIP codec imports before installing the exact file policy.
    probe = BytesIO()
    np.savez_compressed(probe, probe=np.zeros(1, np.uint8))
    probe.seek(0)
    with np.load(probe, allow_pickle=False) as zipped:
        pilot.require(zipped["probe"].shape == (1,), "in-memory NPZ runtime")
    resources(output, q["limits"])
    guard(read_paths, output, writable)
    for record in {r["path"]: r for r in records}.values():
        pilot.exact(record)
    pilot.require(time.monotonic() - started < q["limits"]["seconds"], "validation already consumed time cap")
    resources(output, q["limits"])
    output.mkdir()
    done = threading.Event()
    expired = threading.Event()
    sampled = {"rss_peak_bytes": 0}

    def monitor():
        process = psutil.Process()
        while not done.wait(0.2):
            rss = process.memory_info().rss
            sampled["rss_peak_bytes"] = max(rss, sampled["rss_peak_bytes"])
            reason = None
            if time.monotonic() - started >= q["limits"]["seconds"]:
                reason = "wall clock limit"
            elif rss > q["limits"]["rss_bytes"]:
                reason = "RSS limit"
            elif shutil.disk_usage(output.parent).free < q["limits"]["disk_bytes"]:
                reason = "disk reserve"
            if reason:
                expired.set()
                try:
                    publish(output, "failure.json", json_bytes(dict(reason=reason, request_sha256=request_sha)))
                finally:
                    os._exit(2)

    worker = threading.Thread(target=monitor, daemon=True)
    worker.start()
    phases = {}
    try:
        phase = time.monotonic()
        n, s, ref, gt, norm, old = pilot.load_case(bind, CASE)
        parent = json.loads(pilot.exact(q["parent_result"]))
        pilot.require(parent["fold"] == "C" and parent["case_id"] == CASE
                      and parent["array_sha256"] == q["parent_arrays"]["sha256"], "C001 parent atoms")
        with np.load(BytesIO(pilot.exact(q["parent_arrays"])), allow_pickle=False) as archive:
            saved = {k: archive[k] for k in ("csr_offsets", "reverse", "ids_O1", "ids_F", "native")}
        points = metric.world_points(np.concatenate((n["prediction"], s["prediction"])), norm)
        a2 = metric.a2_reference(ref)[0]
        gt = metric.world_points(gt, norm)
        phases["load"] = time.monotonic() - phase
        phase = time.monotonic()
        for arm, donor in (("N", n), ("S", s)):
            score, _ = pilot.original_score(scorer, rr.SingleThreadMetric(metric), donor, ref, a2, gt, norm)
            pilot.check_historical(score, old[arm])
            previous_audit.same(score, parent["results"][arm], arm + " parent replay")
        phases["native_history"] = time.monotonic() - phase
        rows, arrays = {}, {}
        for arm in ("O1", "F"):
            phase = time.monotonic()
            ids = saved["ids_" + arm]
            outcome = rr.select_once(ids, saved["reverse"], saved["csr_offsets"], arm)
            phases[arm + "_count"] = time.monotonic() - phase
            phase = time.monotonic()
            score, _ = rr.score_selection(pilot, scorer, metric, n, s, ids, ref, a2, gt, norm)
            previous_audit.same(score, parent["results"][arm], arm + " parent replay")
            selected = outcome["selected_ids"]
            score, distance = rr.score_selection(pilot, scorer, metric, n, s, selected, ref, a2, gt, norm)
            phases[arm + "_score_and_parent_replay"] = time.monotonic() - phase
            phase = time.monotonic()
            audited, independent_distance = audit.audit_selection(points, ref, a2, gt, ids, outcome)
            severe = audited.pop("severe_geometry")
            pilot.require(severe == score["severe_geometry"]
                          and all(abs(score["dense"][k] - v) <= 1e-8 for k, v in audited.items())
                          and np.allclose(distance, independent_distance, atol=1e-8, rtol=0), "independent score")
            for i, tau in enumerate((2.0, 3.0)):
                if arm == "O1":
                    pilot.require(not np.any(saved["native"][i] & (distance > tau)), "native coverage loss")
            phases[arm + "_audit"] = time.monotonic() - phase
            arrays.update({arm + "_" + k: value for k, value in outcome.items() if isinstance(value, np.ndarray)})
            arrays[arm + "_world"] = points[selected]
            arrays[arm + "_normalized"] = np.concatenate((n["prediction"], s["prediction"]))[selected]
            arrays[arm + "_A1"] = distance
            rows[arm] = dict(score=score, audit_metrics=audited,
                             counts={k: v for k, v in outcome.items() if not isinstance(v, np.ndarray)})
        package = BytesIO()
        np.savez_compressed(package, **arrays)
        raw = package.getvalue()
        pilot.require(len(raw) <= q["limits"]["output_bytes"], "pilot output size")
        phase = time.monotonic()
        identity = publish(output, "arrays.npz", raw)
        phases["arrays_write_and_readback"] = time.monotonic() - phase
        pilot.require(not expired.is_set() and time.monotonic() - started < q["limits"]["seconds"], "pilot resource limit")
        publish(output, "pilot.json", json_bytes(dict(status="PILOT_COMPLETE_AWAITING_FREEZE",
                scope=SCOPE, request_sha256=request_sha, case_id=CASE, arms=rows, arrays=identity,
                phases_s=phases, total_s=time.monotonic() - started, resources=sampled,
                model_calls=0, optimizer_steps=0)))
    except Exception as error:
        publish(output, "failure.json", json_bytes(dict(reason=str(error), request_sha256=request_sha)))
        raise
    finally:
        done.set()
        worker.join()


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser()
    for name in ("request", "request-sha256", "authorization", "authorization-sha256"):
        parser.add_argument("--" + name, required=True)
    a = parser.parse_args()
    pilot.require(sys.flags.isolated and sys.dont_write_bytecode, "use isolated interpreter without bytecode")
    request = Path(a.request).resolve()
    raw = request.read_bytes()
    pilot.require(pilot.sha(raw) == a.request_sha256, "request SHA256 mismatch")
    auth = Path(a.authorization).read_bytes()
    pilot.require(pilot.sha(auth) == a.authorization_sha256 and json.loads(auth) ==
                  dict(scope=SCOPE, request_sha256=a.request_sha256, explicit_user_authorization=True),
                  "separate authorization")
    q = json.loads(raw)
    pilot.require(q["scope"] == SCOPE and q["case_id"] == CASE and q["arms"] == ["O1", "F"]
                  and q["binding"]["case"]["case_id"] == CASE and q["binding"]["case"]["fold"] == "C"
                  and q["single_attempt"] is True and q["automatic_retry"] is False, "fixed C001 scope")
    pilot.require(q["runtime"] == dict(executable=str(Path(sys.executable).resolve()),
                  python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__,
                  psutil=psutil.__version__), "frozen runtime")
    sources = {Path(r["path"]).resolve(): r for r in q["sources"]}
    for module in (sys.modules[__name__], rr, audit, pilot, previous_audit):
        pilot.exact(sources[Path(module.__file__).resolve()])
    out = Path(q["output"])
    pilot.require(out.is_absolute() and out.resolve() == out and out.parent == request.parent
                  and not out.exists(), "fresh sibling output")
    limits = q["limits"]
    pilot.require(limits["ram_bytes"] >= 8 * GIB and limits["disk_bytes"] >= 4 * GIB
                  and 0 < limits["seconds"] <= 180 and 0 < limits["rss_bytes"] <= 8 * GIB
                  and 0 < limits["output_bytes"] <= GIB, "frozen resource bounds")
    run(q, out, started, a.request_sha256)


if __name__ == "__main__":
    main()
