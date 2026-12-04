"""Freeze CA50 DS-B proxy states from the audited visible P1 caches."""
import argparse
from collections import Counter
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cpr_ds_b_case_v1 import guard
from cpr_ds_b_probe_v1 import probe, require
from cpr_ds_b_train052_once_v1 import (LIMITS as PILOT_LIMITS, bound, checked, digest,
                                      json_bytes, resources, write)


LIMITS = PILOT_LIMITS | {"seconds": 600}
SUFFIXES = ("bilateral", "frontoorbital", "parietotemporal", "random_1", "random_2")
SCOPE = dict(sources=10, cases=50, max_states=150, gd_calls=0, donor_forward=0, fc=0,
             training_steps=0, label_reads=0, final_selections=0)


def inputs(visible_raw, scores_raw):
    with np.load(io.BytesIO(visible_raw), allow_pickle=False) as p:
        require(set(p.files) == {"world", "F", "G30_D10", "H_parent"}, "visible field contract")
        u, f = p["world"], p["F"]
    with np.load(io.BytesIO(scores_raw), allow_pickle=False) as p:
        require(set(p.files) == {"candidate_id","F","a_hat","p_r","p_b","y_rank","B0_B5",
                                 "T","L","k","clipped"}, "score field contract")
        require(np.array_equal(p["candidate_id"], np.arange(16384)) and np.array_equal(p["F"], f),
                "candidate row and F identity")
        score = [p[key] for key in ("a_hat", "p_r", "p_b")]
        require(all(x.shape == (5,16384) and x.dtype == np.float32 for x in score), "frozen readout shape")
        t, l, k = p["T"], p["L"], p["k"]
        require(t.shape == l.shape == (144,409) and k.shape == (144,) and
                all(x.dtype.kind in "iu" for x in (t,l,k)), "frozen grid field contract")
        n = int(k[51])
        require(0 <= n <= 409 and np.all(t[51,n:] == -1) and np.all(l[51,n:] == -1),
                "GD51 prefix and padding")
    return u, f, *(x[1] for x in score), t[51,:n], l[51,:n]


def worker(job):
    require(set(job) == {"case_id", "visible", "scores", "output"}, "exact visible worker schema")
    out = Path(job["output"])
    require(out.parent.resolve(strict=True) == out.parent and not os.path.lexists(out),
            "fresh visible artifact")
    paths = [bound(job[key]) for key in ("visible","scores")]
    require(all(p.name == job["case_id"]+".npz" for p in paths) and len(set(paths)) == 2,
            "case file binding")
    warm = io.BytesIO()
    np.savez(warm, check=np.arange(1))
    warm.seek(0)
    with np.load(warm, allow_pickle=False) as pack:
        require(pack["check"].item() == 0, "NPZ warmup")
    guard(paths, out)
    start = time.monotonic()
    args = inputs(*(checked(job[key]) for key in ("visible","scores")))
    compute = time.monotonic()
    result = probe(*args)
    payload = io.BytesIO()
    np.savez(payload, case_id=np.asarray(job["case_id"]), **result)
    atom = write(out, payload.getvalue())
    return dict(case_id=job["case_id"], artifact=atom, k=int(result["k"]),
                probe_states=len(result["states"]), alternative_ids=len(result["alternatives"]),
                input_s=compute-start, probe_and_freeze_s=time.monotonic()-compute)


def condition(q):
    require(q["schema"] == "bcsp-cpr-ds-b-ca50-visible-v1" and
            q["status"] == "AWAITING_EXPLICIT_AUTHORIZATION" and q["limits"] == LIMITS and
            q["scope"] == SCOPE and Path(q["python"]).resolve() == Path(sys.executable).resolve(),
            "frozen startup contract")
    out = Path(q["output"])
    require(out.is_absolute() and out.parent.resolve(strict=True) == out.parent and
            not os.path.lexists(out), "fresh attempt directory")
    require([r["case_id"] for r in q["cases"]] == q["order"] and len(set(q["order"])) == 50,
            "frozen case order")
    sources = Counter(row["source_id"] for row in q["cases"])
    require(len(sources) == 10 and set(sources.values()) == {5}, "ten sources of five")
    for source in sources:
        ids = [row["case_id"] for row in q["cases"] if row["source_id"] == source]
        require(ids == [source.replace(":", "__")+"__"+s for s in SUFFIXES], "source defect order")
    for row in q["cases"]:
        require(set(row) == {"case_id", "source_id", "visible", "scores"}, "visible-only case schema")
    for key, value in resources(out).items():
        require(value >= LIMITS[key], f"startup {key}: {value} < {LIMITS[key]}")
    for rec in q["assets"]:
        checked(rec)
    for row in q["cases"]:
        for key in ("visible","scores"):
            checked(row[key])
    return out


def launch(job, out, deadline):
    env = os.environ | {key:"1" for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS",
                                         "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")}
    prefix = out/job["case_id"]
    stdout = prefix.with_suffix(".stdout")
    peak = 0
    require(time.monotonic() < deadline, "CA50 wall limit")
    with stdout.open("xb") as so, prefix.with_suffix(".stderr").open("xb") as se:
        with subprocess.Popen([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--worker"],
                              stdin=subprocess.PIPE, stdout=so, stderr=se, env=env) as child:
            try:
                child.stdin.write(json_bytes(job))
                child.stdin.close()
                proc = psutil.Process(child.pid)
                while child.poll() is None:
                    require(time.monotonic() < deadline, "CA50 wall limit")
                    try:
                        peak = max(peak, proc.memory_info().rss)
                    except psutil.NoSuchProcess:
                        break
                    require(peak <= LIMITS["rss_bytes"], "CA50 RSS limit")
                    require(sum(x.stat().st_size for x in out.iterdir()) <= LIMITS["output_bytes"],
                            "CA50 output limit")
                    time.sleep(.10)
            finally:
                if child.poll() is None:
                    child.kill()
                child.wait(timeout=10)
            require(child.returncode == 0, "failed CA50 worker " + job["case_id"])
    result = json.loads(stdout.read_bytes())
    require(result["case_id"] == job["case_id"] and result["artifact"]["path"] == job["output"] and
            1 <= result["probe_states"] <= 3, "worker receipt identity")
    checked(result["artifact"])
    return result | {"sampled_peak_rss_bytes":peak}


def main(args):
    start = time.monotonic()
    raw = Path(args.request).read_bytes()
    require(digest(raw) == args.sha256, "request SHA256 mismatch")
    q = json.loads(raw)
    auth = json.loads(Path(args.authorization).read_bytes())
    require(auth == dict(request_sha256=args.sha256, authorize_once=True), "single-use authorization")
    out = condition(q)
    deadline = start + LIMITS["seconds"]
    require(time.monotonic() < deadline, "CA50 wall limit")
    out.mkdir()
    write(out/"attempt.json", json_bytes(dict(request_sha256=args.sha256, order=q["order"])))
    reports = []
    try:
        for row in q["cases"]:
            job = {k:row[k] for k in ("case_id","visible","scores")}
            job["output"] = str(out/(job["case_id"]+"_probe.npz"))
            reports.append(launch(job,out,deadline))
        require(time.monotonic() < deadline, "CA50 wall limit")
        require(sum(x.stat().st_size for x in out.iterdir()) <= LIMITS["output_bytes"],
                "CA50 output limit")
        write(out/"completion.json", json_bytes(dict(status="COMPLETE_AWAITING_VISIBLE_FREEZE_AUDIT",
             request_sha256=args.sha256, reports=reports, scope=SCOPE,
             probe_states=sum(x["probe_states"] for x in reports), wall_s=time.monotonic()-start)))
    except Exception as error:
        write(out/"failure.json", json_bytes(dict(status="FAILED_STOP_NO_RETRY",
              request_sha256=args.sha256, error=str(error), reports=reports)))
        raise


if __name__ == "__main__":
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "isolated -I -B")
    cli = argparse.ArgumentParser()
    cli.add_argument("--worker", action="store_true")
    cli.add_argument("--request")
    cli.add_argument("--sha256")
    cli.add_argument("--authorization")
    args = cli.parse_args()
    if args.worker:
        print(json.dumps(worker(json.load(sys.stdin)), allow_nan=False))
    else:
        main(args)
