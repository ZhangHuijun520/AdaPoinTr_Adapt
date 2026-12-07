"""One hash-authorized, bounded G1-Q run on the frozen SAP environment."""

import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import time

ROOT = Path("/home/jovyan/pv_scale_sap")
STAGE = Path("/tmp/pv_scale_sap_nv0dr7_v1/g1_geometry_q_transport_v1")
OUT = ROOT / "g1_geometry_q_v1"
SRC = ROOT / "shape_as_points"
LIB = ROOT / "open3d_abi_v1/usr/lib/x86_64-linux-gnu"
HOST = "shu-common-25721452-notebook-nv0dr7-0"
GPU = "GPU-8871928d-7504-c5fe-1c06-8c436f9e56d5"
COUNTS = (8192, 16384, 32768)
NAMES = ("old_shell", "old_plate", "old_boxes", "closed_shell", "curved_plate",
         "thickness_transition", "separated_boxes", "adjacent_layers")
LEVELS = (32, 64, 128)
LIMITS = {"wall_seconds": 14000, "per_level_seconds": 420, "per_score_seconds": 240,
          "disk_floor_bytes": 8 * 2**30, "output_bytes": 2 * 2**30,
          "gpu_free_start_mib": 20480, "gpu_used_ceiling_mib": 22528,
          "host_mem_available_start_kib": 12 * 2**20, "host_mem_floor_kib": 6 * 2**20}


def identity(path):
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"invalid bound path: {path}")
    with path.open("rb") as fd:
        digest = hashlib.file_digest(fd, "sha256") if hasattr(hashlib, "file_digest") else hashlib.sha256()
        if not hasattr(hashlib, "file_digest"):
            for block in iter(lambda: fd.read(1024 * 1024), b""):
                digest.update(block)
    return digest.hexdigest()


def save(path, value):
    temp = path.with_suffix(".tmp")
    with temp.open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.link(temp, path)
    temp.unlink()


def gpu():
    raw = subprocess.check_output(["nvidia-smi", "--query-gpu=uuid,driver_version,memory.used,memory.free",
                                   "--format=csv,noheader,nounits"], text=True, timeout=10)
    uuid, driver, used, free = [item.strip() for item in raw.strip().split(",")]
    if uuid != GPU or driver != "570.190":
        raise RuntimeError("GPU UUID or driver changed")
    return int(used), int(free)


def mem_available():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1])
    raise RuntimeError("host MemAvailable unavailable")


def preflight(request, digest):
    if request != STAGE / "request.json" or identity(request) != digest:
        raise ValueError("request hash or path differs")
    r = json.loads(request.read_bytes())
    jobs = [[name, n] for name in NAMES for n in COUNTS] + [[NAMES[0], COUNTS[0]]]
    if (r["schema"] != "PV_SCALE_G1Q_CUDA_ONCE_V1" or r["hostname"] != HOST or r["gpu"] != GPU
            or r["output"] != str(OUT) or r["stage"] != str(STAGE)
            or r["jobs"] != jobs or r["levels"] != list(LEVELS) or r["limits"] != LIMITS
            or r["automatic_retry"] is not False or Path(__file__) != STAGE / "g1q_cuda_once_v1.py"):
        raise ValueError("fixed matrix or runtime binding differs")
    if (platform.node() != HOST or os.getuid() != 1000 or ROOT.resolve() != ROOT
            or STAGE.resolve() != STAGE or ROOT.stat().st_dev != 197 or STAGE.stat().st_dev != 210
            or os.path.lexists(OUT) or gpu()[1] < LIMITS["gpu_free_start_mib"]
            or mem_available() < LIMITS["host_mem_available_start_kib"]
            or min(shutil.disk_usage(p).free for p in (ROOT, STAGE)) < LIMITS["disk_floor_bytes"]):
        raise RuntimeError("container, resource, mount or output preflight failed")
    for p, sha in r["pins"].items():
        if identity(Path(p)) != sha:
            raise ValueError(f"pinned file differs: {p}")
    for path, item in json.loads((ROOT / "open3d_abi_v1/completion.json").read_bytes())["libraries"].items():
        p = (LIB / path).resolve()
        if p != ROOT / "open3d_abi_v1" / item["path"] or identity(p) != item["sha256"]:
            raise ValueError("Open3D ELF overlay differs")
    manifest = json.loads((STAGE / "manifest.json").read_bytes())
    replay = json.loads((STAGE / "transform_receipt.json").read_bytes())
    if tuple(manifest["cases"]) != NAMES:
        raise ValueError("case order differs")
    if replay["status"] != "PASS" or replay["verified_files"] != 24:
        raise ValueError("incomplete frozen transform replay")
    for name, n in jobs:
        p = STAGE / f"{name}_{n}.ply"
        item = manifest["cases"][name]["inputs"][str(n)]
        if p.name != item["file"] or p.stat().st_size != item["bytes"] or identity(p) != item["sha256"]:
            raise ValueError(f"input differs: {p}")
        transform = replay["cases"][name]
        if (transform["center_mm"] != [0., 0., 0.]
                or abs(transform["scale_mm"] - manifest["cases"][name]["optimization_scale_mm_proposed"]) > 1e-6
                or len(transform["normalized_sha256"][str(n)]) != 64):
            raise ValueError(f"coordinate replay binding differs: {p}")
        item["normalized_sha256"] = transform["normalized_sha256"][str(n)]
    return manifest, jobs


def supervise(arguments, log, env, deadline):
    start = time.monotonic()
    peak, floor, output = 0, mem_available(), 0
    launcher = "import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); sys.argv.pop(0); runpy.run_path(sys.argv[0],run_name='__main__')"
    command = [str(ROOT / "env/bin/python"), "-I", "-B", "-u", "-c", launcher, str(STAGE),
               str(STAGE / "g1q_sap_worker_v1.py"), *map(str, arguments)]
    with log.open("xb") as fd:
        proc = subprocess.Popen(command, stdout=fd, stderr=subprocess.STDOUT, cwd=SRC,
                                env=env, start_new_session=True)
        try:
            while True:
                now = time.monotonic()
                peak = max(peak, gpu()[0])
                floor = min(floor, mem_available())
                output = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
                if (now >= deadline or peak >= LIMITS["gpu_used_ceiling_mib"]
                        or floor < LIMITS["host_mem_floor_kib"] or output > LIMITS["output_bytes"]
                        or shutil.disk_usage(ROOT).free < LIMITS["disk_floor_bytes"]):
                    raise RuntimeError(f"runtime resource cap: {log.name}")
                if proc.poll() is not None:
                    if proc.returncode:
                        raise RuntimeError(f"worker exited {proc.returncode}: {log.name}")
                    break
                time.sleep(2)
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait(timeout=8)
    return {"seconds": time.monotonic() - start, "peak_device_used_mib_sampled": peak,
            "min_host_available_kib_sampled": floor, "total_output_bytes_sampled": output,
            "log_sha256": identity(log)}


def run(request, digest):
    manifest, jobs = preflight(request, digest)
    OUT.mkdir(mode=0o700)
    start = time.monotonic()
    results, error = [], None
    try:
        save(OUT / "started.json", {"request_sha256": digest, "jobs": jobs})
        cache = OUT / "cache"
        cache.mkdir()
        env = {k: v for k, v in os.environ.items() if k not in (
            "PYTHONHOME", "PYTHONPATH", "LD_PRELOAD", "DISPLAY", "WAYLAND_DISPLAY")}
        env.update(LD_LIBRARY_PATH=str(LIB), CUDA_VISIBLE_DEVICES=GPU, MPLCONFIGDIR=str(cache),
                   XDG_CACHE_HOME=str(cache), CUDA_CACHE_PATH=str(cache), TMPDIR=str(cache),
                   OMP_NUM_THREADS="4", OPENBLAS_NUM_THREADS="1", MKL_SERVICE_FORCE_INTEL="1")
        deadline = start + LIMITS["wall_seconds"]
        for i, (name, n) in enumerate(jobs):
            cell = OUT / f"{i+1:02d}_{name}_{n}"
            cell.mkdir()
            record = {"name": name, "count": n, "status": "INCOMPLETE", "levels": []}
            results.append(record)
            scale = manifest["cases"][name]["optimization_scale_mm_proposed"]
            p, previous = STAGE / f"{name}_{n}.ply", None
            for res in LEVELS:
                level = cell / f"res_{res}"
                target_sha = manifest["cases"][name]["inputs"][str(n)]["normalized_sha256"]
                args = ["optimize", "--input", p, "--count", n, "--scale", scale,
                        "--expected-sha", target_sha, "--res", res, "--out", level]
                if previous is not None:
                    args += ["--previous", previous]
                resources = supervise(args, cell / f"res_{res}.log", env,
                                      min(deadline, time.monotonic() + LIMITS["per_level_seconds"]))
                ledger = json.loads((level / "ledger.json").read_bytes())
                if (ledger["full_target_losses"] != 1001 or ledger["target_rows"] != n
                        or ledger["normalized_xyz_sha256"] != target_sha):
                    raise ValueError("missing loss exposure ledger")
                previous = level / "vis/mesh/1000.ply"
                record["levels"].append({"resolution": res, "resources": resources,
                                         "ledger_sha256": identity(level / "ledger.json"),
                                         "mesh_sha256": identity(previous)})
            record["score_resources"] = supervise(
                ["score", "--name", name, "--mesh", previous, "--out", cell],
                cell / "score.log", dict(env, CUDA_VISIBLE_DEVICES=""),
                min(deadline, time.monotonic() + LIMITS["per_score_seconds"]))
            result = json.loads((cell / "geometry.json").read_bytes())
            record.update(status=result["status"], geometry_sha256=identity(cell / "geometry.json"),
                          occupancy_sha256=result.get("occupancy_sha256"))
            save(cell / "completion.json", record)
    except BaseException as exc:
        error = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        gates = {str(n): len([c for c in results[:24] if c["count"] == n and c["status"] == "PASS"]) == 8
                 for n in COUNTS}
        repeat = None
        if error is None:
            first, last = results[0], results[-1]
            repeat = {"same_status": first["status"] == last["status"],
                      "same_mesh_bytes": first["levels"][-1]["mesh_sha256"] == last["levels"][-1]["mesh_sha256"],
                      "same_occupancy": (first["occupancy_sha256"] == last["occupancy_sha256"]
                                         if first["occupancy_sha256"] is not None else None)}
        save(OUT / "completion.json", {"status": "COMPLETED" if error is None else "STOPPED",
             "error": error, "request_sha256": digest, "elapsed_seconds": time.monotonic() - start,
             "cases": results, "all_8_geometry_pass_by_count": gates, "fixed_repeat": repeat,
             "unstarted": jobs[len(results):]})


if __name__ == "__main__":
    if len(sys.argv) != 3 or len(sys.argv[2]) != 64:
        raise SystemExit("usage: python g1q_cuda_once_v1.py REQUEST APPROVED_FULL_SHA256")
    run(Path(sys.argv[1]), sys.argv[2])
