"""Run the fixed CPR-P1 a2 pilot under a single authorization and shared budget."""

import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import sys
import time


GIB = 2**30
COUNTS = {
    "reference": dict(cases=5, S_native=0, S_cached_FC=0, reference_pairs=5,
                      loss=0, backward=0, optimizer_steps=0),
    "visible": dict(cases=5, S_native=5, S_cached_FC=5, reference_pairs=0,
                    loss=0, backward=0, optimizer_steps=0),
}
THREAD_ENV = {key: "1" for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS",
                                  "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else stream_digest(stream)


def stream_digest(stream):
    value = hashlib.sha256()
    for block in iter(lambda: stream.read(2**20), b""):
        value.update(block)
    return value.hexdigest()


def exact(record):
    path = Path(record["path"])
    require(path.is_absolute() and path.resolve(strict=True) == path and path.is_file()
            and path.stat().st_size == record["bytes"] and digest(path) == record["sha256"],
            f"asset identity: {path.name}")
    return path


def read_bound(path, sha):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path and path.is_file()
            and path.stat().st_size <= 2**20 and digest(path) == sha, "control hash or path")
    return json.loads(path.read_bytes())


def fresh(path):
    path = Path(path)
    require(path.is_absolute() and path.parent.resolve(strict=True) == path.parent
            and not os.path.lexists(path), f"fresh output: {path.name}")
    return path


def exclusive_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def remaining(deadline, now=time.monotonic):
    seconds = math.floor(deadline - now())
    require(seconds > 0, "shared wall clock exhausted")
    return seconds


def validate_limits(limits):
    require(limits == dict(wall_seconds=1200, rss_bytes=8*GIB, output_bytes=8*GIB,
                           phase_output_bytes=4*GIB-2**20, start_disk_bytes=16*GIB,
                           gpu_allocated_bytes=12*GIB), "frozen shared limits")


def supervise(command, seconds, rss_limit, env, stdin_text=None):
    import psutil
    import tempfile
    deadline = time.monotonic() + seconds
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        with subprocess.Popen(command, stdin=subprocess.PIPE if stdin_text else subprocess.DEVNULL,
                              stdout=stdout, stderr=stderr, env=env) as child:
            process = psutil.Process(child.pid)
            try:
                if stdin_text:
                    child.stdin.write(stdin_text.encode())
                    child.stdin.close()
                while child.poll() is None:
                    require(time.monotonic() < deadline, "subprocess wall limit")
                    try:
                        rss = process.memory_info().rss
                    except psutil.NoSuchProcess:
                        rss = 0
                    require(rss <= rss_limit, "subprocess CPU RSS limit")
                    require(stdout.tell() <= 2**18 and stderr.tell() <= 2**18, "subprocess log limit")
                    time.sleep(.1)
            except BaseException:
                child.kill()
                child.wait()
                raise
        require(stdout.tell() <= 2**18 and stderr.tell() <= 2**18, "subprocess log limit")
        stderr.seek(0)
        if child.returncode:
            raise RuntimeError(stderr.read().decode("utf-8", errors="replace")[-12000:])
        stdout.seek(0)
        return stdout.read().decode("utf-8", errors="replace")


def worker_tree(output, phase, rows, final_sha):
    done = output / "completion.json"
    report = json.loads(done.read_bytes())
    require(report["counts"] == COUNTS[phase] and report["status"] == "COMPLETE_AWAITING_FREEZE" and report["request_sha256"] == final_sha
            and [r["case_id"] for r in report["reports"]] == [r["case_id"] for r in rows],
            "incomplete phase")
    names = {row["artifact"]["name"] for row in report["reports"]}
    require(len(names) == 5 and {p.name for p in output.iterdir()} == names | {done.name},
            "phase member count")
    size = done.stat().st_size
    for row in report["reports"]:
        atom = row["artifact"]
        require(atom["name"] == row["case_id"] + ".npz", "phase member name")
        exact(dict(atom, path=str(output / atom["name"])))
        size += atom["bytes"]
    return dict(phase=phase, counts=report["counts"], bytes=size,
                completion_sha256=digest(done), worker_seconds=report["elapsed_s"])


def add_data_boundary(q):
    phase = q["phase"]
    fields = ("defective", "implant") if phase == "reference" else ("point", "cache")
    allowed = {Path(row[key]["path"]) for row in q["rows"] for key in fields}
    if phase == "visible":
        allowed.update(Path(rec["path"]) for rec in q["native_scope"]["checkpoints"].values())
    roots = tuple(Path(root) for root in q["protected_data_roots"])
    output = Path(q["output"])
    data_types = {".nrrd", ".nhdr", ".npz", ".npy", ".nii", ".pth", ".pt"}

    def audit(event, args):
        if event != "open" or isinstance(args[0], int):
            return
        path = Path(os.fsdecode(args[0])).resolve()
        if path == output or output in path.parents:
            return
        if path.suffix.lower() in data_types or any(root == path or root in path.parents for root in roots):
            flags = args[2]
            require(path in allowed and not flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC),
                    f"blocked out-of-phase data access: {path.name}")

    sys.addaudithook(audit)


def worker(q):
    phase = q["phase"]
    output = fresh(q["output"])
    path = exact(q["entry"])
    spec = importlib.util.spec_from_file_location("cpr_p1_a2_core", path)
    core = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(core)
    rows = q["rows"]
    fields = ({"case_id", "source_id", "defective", "implant", "reference_expectation"}
              if phase == "reference" else
              {"case_id", "source_id", "point", "cache", "partial_sha256",
               "array_hashes", "provenance", "S_sha256"})
    require(all(set(row) == fields for row in rows), "isolated phase row fields")
    add_data_boundary(q)
    core.run(q, q["final_sha"], phase, core.model_worker if phase == "visible" else None)
    print("CPR_A2_RESULT " + json.dumps(worker_tree(output, phase, rows, q["final_sha"]), allow_nan=False), flush=True)


def result(stdout, phase, phase_cap):
    rows = [line.removeprefix("CPR_A2_RESULT ") for line in stdout.splitlines()
            if line.startswith("CPR_A2_RESULT ")]
    require(len(rows) == 1, "one phase receipt")
    row = json.loads(rows[0])
    require(row["phase"] == phase and row["counts"] == COUNTS[phase]
            and 0 < row["bytes"] <= phase_cap, "phase receipt budget/count")
    return row


def runtime_limits(limits, seconds):
    return dict(seconds=seconds, rss_bytes=limits["rss_bytes"],
                output_bytes=limits["phase_output_bytes"], gpu_allocated_bytes=limits["gpu_allocated_bytes"])


def visible(args):
    q = read_bound(args.visible, args.visible_sha)
    require(q["schema"] == "bcsp-cpr-p1-a2-visible-v1" and q["phase"] == "visible"
            and q["execution_authorized"] is False and 0 < args.seconds <= 1200, "visible envelope")
    validate_limits(q["budget"])
    require(exact(q["controller"]) == Path(__file__).resolve(), "remote controller identity")
    require(socket.gethostname() == q["device"]["hostname"] and os.getuid() == q["device"]["uid"]
            and Path(sys.executable).resolve() == Path(q["device"]["python"])
            and os.environ.get("CUDA_VISIBLE_DEVICES") == q["device"]["gpu_uuid"], "remote identity")
    deadline = time.monotonic() + args.seconds
    out = fresh(q["output"])
    control = fresh(q["remote_attempt"])
    for rec in [q["entry"], *q["runtime_assets"]]:
        exact(rec)
    check = subprocess.check_output(
        ["nvidia-smi", "-i", q["device"]["gpu_uuid"], "--query-gpu=uuid,driver_version,memory.total,memory.free",
         "--format=csv,noheader,nounits"], text=True, timeout=min(8, remaining(deadline)))
    uuid, driver, total, free = [part.strip() for part in check.strip().split(",")]
    require(uuid == q["device"]["gpu_uuid"] and driver == q["device"]["driver"]
            and int(total) == q["device"]["total_mib"]
            and int(free)*2**20*.8 >= q["budget"]["gpu_allocated_bytes"], "GPU driver/memory binding")
    require(shutil.disk_usage(out.parent).free >= q["budget"]["start_disk_bytes"], "remote disk floor")
    exclusive_json(control, dict(final_sha=args.final_sha, authorization_sha=args.authorization_sha,
                                 visible_sha=args.visible_sha))
    q["final_sha"] = args.final_sha
    seconds = remaining(deadline)
    q["limits"] = runtime_limits(q["budget"], seconds)
    env = dict(os.environ, **THREAD_ENV)
    command = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker"]
    stdout = supervise(command, seconds, q["budget"]["rss_bytes"], env, json.dumps(q))
    print("CPR_A2_RESULT " + json.dumps(result(stdout, "visible", q["budget"]["phase_output_bytes"])),
          flush=True)


def execute(args):
    started = time.monotonic()
    q = read_bound(args.request, args.request_sha)
    auth = read_bound(args.authorization, args.authorization_sha)
    require(q["schema"] == "bcsp-cpr-p1-a2-final-v1" and q["status"] == "AWAITING_EXPLICIT_AUTHORIZATION"
            and q["execution_authorized"] is False and q["single_attempt"] is True, "final request schema")
    require(auth == dict(request_sha256=args.request_sha, explicit_user_authorization=True),
            "separate final authorization")
    require(exact(q["controller"]) == Path(__file__).resolve(), "local controller identity")
    require(Path(q["local_python"]).resolve(strict=True) == Path(sys.executable).resolve(strict=True),
            "local Python identity")
    limits = q["budget"]
    validate_limits(limits)
    deadline = started + limits["wall_seconds"]
    journal = fresh(q["attempt_root"])
    out = fresh(q["reference"]["output"])
    require(shutil.disk_usage(out.parent).free >= limits["start_disk_bytes"], "local disk floor")
    journal.mkdir()
    exclusive_json(journal / "attempt.json", dict(request_sha256=args.request_sha,
                   authorization_sha256=args.authorization_sha, attempt_utc=time.time()))
    evidence = []
    try:
        reference = dict(q["reference"], final_sha=args.request_sha, phase="reference",
                         limits=runtime_limits(limits, remaining(deadline)))
        command = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker"]
        stdout = supervise(command, remaining(deadline), limits["rss_bytes"],
                           dict(os.environ, **THREAD_ENV), json.dumps(reference))
        evidence.append(result(stdout, "reference", limits["phase_output_bytes"]))
        seconds = remaining(deadline)
        remote = q["visible"]
        # One remote invocation. GNU timeout also stops the remote subprocess if the link drops.
        command = shlex.join(["timeout", "-k", "1", str(max(1, seconds-1)), "env",
                              "CUDA_VISIBLE_DEVICES="+remote["gpu_uuid"],
                              "CUBLAS_WORKSPACE_CONFIG=:4096:8", "CUDA_CACHE_DISABLE=1",
                              "HF_HUB_OFFLINE=1", "TRANSFORMERS_OFFLINE=1", "MPLBACKEND=Agg",
                              remote["python"], "-I", "-B", remote["controller"], "--visible", remote["path"],
                              "--visible-sha", remote["sha256"], "--seconds", str(seconds),
                              "--final-sha", args.request_sha, "--authorization-sha", args.authorization_sha])
        stdout = supervise(q["hpc_command"] + ["--timeout", str(seconds), "--", command],
                           seconds, limits["rss_bytes"], os.environ)
        evidence.append(result(stdout, "visible", limits["phase_output_bytes"]))
        require(sum(row["bytes"] for row in evidence) <= limits["output_bytes"] and
                time.monotonic() < deadline, "combined phase budget")
        exclusive_json(journal / "completion.json", dict(phases=evidence,
                       wall_s=time.monotonic()-started, status="COMPLETE_AWAITING_FREEZE"))
    except BaseException as error:
        exclusive_json(journal / "failure.json", dict(phases=evidence, wall_s=time.monotonic()-started,
                       status="FAILED_STOP_NO_RETRY", error=str(error)[-12000:]))
        raise


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--request")
    modes.add_argument("--visible")
    modes.add_argument("--worker", action="store_true")
    for field in ("request-sha", "authorization", "authorization-sha", "visible-sha", "final-sha"):
        parser.add_argument("--"+field)
    parser.add_argument("--seconds", type=int)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode, "run with -I -B")
    if args.worker:
        worker(json.load(sys.stdin))
    elif args.visible:
        visible(args)
    else:
        execute(args)


if __name__ == "__main__":
    main()

