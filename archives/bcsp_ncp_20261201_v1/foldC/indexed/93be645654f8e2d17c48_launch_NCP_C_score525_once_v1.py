"""Foreground single-attempt CPU scoring using a separately supplied authorization."""
import argparse
from datetime import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


def launch(args):
    request_path = Path(args.request)
    raw = request_path.read_bytes()
    rid = hashlib.sha256(raw).hexdigest()
    if rid != args.request_sha256:
        raise ValueError("Request SHA256 mismatch")
    q = json.loads(raw)
    entry_path = Path(q["entry"]["path"])
    if hashlib.sha256(entry_path.read_bytes()).hexdigest() != q["entry"]["sha256"]:
        raise ValueError("Scoring entry SHA256 mismatch")
    spec = importlib.util.spec_from_file_location("ncp_cpu_scoring", entry_path)
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    import psutil

    entry.need(q["launcher"]["path"] == str(Path(__file__).resolve()), "bound launcher path")
    entry.need(q["interpreter"]["path"] == str(Path(sys.executable).resolve())
               and sys.flags.isolated and sys.dont_write_bytecode, "isolated bound launcher runtime")
    entry.need(request_path == Path(q["request_path"]), "final request path")
    auth_path = Path(args.authorization)
    auth_raw = entry.exact(dict(path=str(auth_path), bytes=auth_path.stat().st_size,
                                sha256=args.authorization_sha256))
    entry.authorize(q, rid, json.loads(auth_raw))
    entry.check_runtime(q)
    for record in q.values():
        if isinstance(record, dict) and set(record) == {"path", "bytes", "sha256"}:
            entry.exact(record)
    index = json.loads(entry.exact(q["case_index"]))
    for case in index["cases"]:
        entry.exact(case["reference"])
        entry.exact(case["point_file"])
    output = Path(q["output"])
    control = Path(q["control"])
    for path in (output, control):
        entry.need(path.is_absolute() and path.resolve() == path and path.parent.is_dir()
                   and not os.path.lexists(path), "fresh scoring and control paths")
    limits = q["limits"]
    deadline = datetime.fromisoformat(q["completion_deadline"])
    entry.need(datetime.now(deadline.tzinfo) < deadline, "frozen experiment deadline")
    entry.need(shutil.disk_usage(output.parent).free >= limits["output_bytes"], "scoring disk budget")

    control.mkdir()
    entry.save(control / "single_attempt_claim.json", dict(request_sha256=rid,
               authorization_sha256=args.authorization_sha256, reference_files_verified=210))
    command = [sys.executable, "-I", "-B", str(entry_path), "--request", str(request_path),
               "--request-sha256", rid, "--authorization", str(auth_path),
               "--authorization-sha256", args.authorization_sha256]
    start = time.monotonic()
    job = None
    try:
        with (control / "worker.log").open("xb", buffering=0) as log, \
             (control / "resources.jsonl").open("x", encoding="utf-8") as monitor:
            job = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            print(json.dumps(dict(status="CPU_SCORING_STARTED", pid=job.pid, request_sha256=rid)), flush=True)
            while job.poll() is None:
                elapsed = time.monotonic() - start
                try:
                    rss = psutil.Process(job.pid).memory_info().rss
                except psutil.NoSuchProcess:
                    if job.poll() is not None:
                        break
                    raise
                size = sum(p.stat().st_size for p in output.iterdir() if p.is_file()) if output.is_dir() else 0
                sample = dict(elapsed_seconds=elapsed, RSS_bytes=rss, output_bytes=size)
                monitor.write(json.dumps(sample) + "\n")
                monitor.flush()
                entry.need(elapsed <= limits["wall_seconds"] and rss <= limits["RSS_bytes"]
                           and size <= limits["output_bytes"] and datetime.now(deadline.tzinfo) < deadline,
                           "frozen scoring resource or time limit")
                try:
                    job.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    pass
            completion = json.loads((output / "completion.json").read_bytes()) if job.returncode == 0 else {}
            entry.need(job.returncode == 0 and completion.get("request_sha256") == rid
                       and completion.get("counts") == entry.COUNTS
                       and datetime.now(deadline.tzinfo) < deadline, "worker completion contract")
    except BaseException as error:
        if job is not None and job.poll() is None:
            job.terminate()
            try:
                job.wait(timeout=10)
            except subprocess.TimeoutExpired:
                job.kill()
                job.wait()
        entry.save(control / "execution_exit.json", dict(status="FAILED_STOP_NO_RETRY",
                   request_sha256=rid, error=repr(error), worker_exit=None if job is None else job.returncode))
        raise
    entry.save(control / "execution_exit.json", dict(status="CPU_SCORING_PROCESS_EXIT_ZERO_AWAITING_FREEZE",
               request_sha256=rid, worker_exit=0, elapsed_seconds=time.monotonic() - start))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ("request", "request-sha256", "authorization", "authorization-sha256"):
        parser.add_argument("--" + key, required=True)
    launch(parser.parse_args())
