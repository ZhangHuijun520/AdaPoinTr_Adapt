"""Install one hash-authorized SAP environment from already audited local files."""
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

GIB = 2**30
STAGING = Path("/tmp/pv_scale_sap_nv0dr7_v1")
ROOT = Path("/home/jovyan/pv_scale_sap")
ENV = ROOT / "env"
EVIDENCE = ROOT / "evidence"
HERE = STAGING / "control"
LIMITS = dict(persistent=9*GIB, temporary=8*GIB, combined=17*GIB,
              persistent_start=18*GIB, temporary_start=12*GIB,
              persistent_floor=8*GIB, temporary_floor=4*GIB, wall_seconds=7200)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def identity(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected regular file: {path}")
    return dict(bytes=path.stat().st_size, sha256=sha(path))


def dump(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write("\n")


def output(command, env=None):
    return subprocess.check_output(command, text=True, timeout=45, env=env).strip()


def preflight(req):
    if (req["schema"] != "PV_SCALE_G1_SAP_OFFLINE_INSTALL_v1" or req["limits"] != LIMITS
            or req["root"] != str(ROOT) or req["stage"] != str(STAGING)
            or req["automatic_retry"] is not False):
        raise ValueError("request scope changed")
    expected_gpu = req["gpu_uuid"]
    gpus = output(["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"]).splitlines()
    if (platform.node() != req["hostname"] or os.getuid() != req["uid"]
            or gpus != [expected_gpu] or platform.machine() != "x86_64"
            or output(["getconf", "GNU_LIBC_VERSION"]) != "glibc 2.31"
            or "V11.8.89" not in output(["/usr/local/cuda/bin/nvcc", "--version"])
            or output(["gcc", "-dumpfullversion"]) != "9.4.0"
            or output(["g++", "-dumpfullversion"]) != "9.4.0"):
        raise RuntimeError("target host, ABI or toolchain changed")
    if ROOT.exists() or ROOT.is_symlink() or STAGING.resolve() != STAGING:
        raise FileExistsError("unapproved output path")
    if (ROOT.parent.stat().st_dev == STAGING.stat().st_dev
            or ROOT.parent.stat().st_dev != req["mount_devices"]["persistent"]
            or STAGING.stat().st_dev != req["mount_devices"]["temporary"]):
        raise RuntimeError("mount identity changed")
    if (shutil.disk_usage(ROOT.parent).free < LIMITS["persistent_start"]
            or shutil.disk_usage(STAGING).free < LIMITS["temporary_start"]
            or int(output(["du", "-sB1", str(STAGING)]).split()[0]) > LIMITS["temporary"]):
        raise RuntimeError("startup disk floor")
    if identity(Path(__file__)) != req["entry"]:
        raise ValueError("installer bytes changed")
    plan_path = HERE / "transport_mapping.json"
    if identity(plan_path) != req["transport_mapping"]:
        raise ValueError("transport mapping bytes changed")
    plan = json.loads(plan_path.read_bytes())
    rows = [row for batch in plan["batches"] for row in batch["files"]]
    if len(rows) != 152 or len({r["target"] for r in rows}) != len(rows):
        raise ValueError("transport count changed")
    for row in rows:
        p = Path(row["target"])
        if p.resolve() != p or STAGING not in p.parents or identity(p) != row["identity"]:
            raise ValueError(f"staged artifact mismatch: {p}")
    return plan, rows


def space(start):
    used = {}
    for key, path in (("persistent", ROOT), ("temporary", STAGING)):
        used[key] = int(output(["du", "-sB1", str(path)]).split()[0])
        used[key + "_free"] = shutil.disk_usage(path).free
    used["seconds"] = time.monotonic() - start
    if (any(used[key] > LIMITS[key] or used[key + "_free"] < LIMITS[key + "_floor"]
            for key in ("persistent", "temporary"))
            or used["persistent"] + used["temporary"] > LIMITS["combined"]
            or used["seconds"] >= LIMITS["wall_seconds"]):
        raise RuntimeError(f"space or wall cap: {used}")
    return used


def step(label, command, env, start, ledger, cwd=None):
    with (EVIDENCE / (label + ".log")).open("xb") as log:
        process = subprocess.Popen(command, env=env, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                                   start_new_session=True)
        try:
            while process.poll() is None:
                ledger.append(dict(stage=label, **space(start)))
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    continue
            if process.returncode:
                raise RuntimeError(f"{label} failed with exit code {process.returncode}")
        finally:
            if process.poll() is None:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
    ledger.append(dict(stage=label, **space(start)))


def install(req, request_sha):
    start = time.monotonic()
    _, rows = preflight(req)
    ROOT.mkdir()
    EVIDENCE.mkdir()
    ledger = []
    error = None
    try:
        work = STAGING / "work"
        work.mkdir()
        for name in ("home", "tmp", "conda-cache", "compiled", "cuda-cache"):
            (work / name).mkdir()
        env = os.environ.copy()
        for key in ("PYTHONPATH", "PYTHONHOME", "LD_PRELOAD", "LD_LIBRARY_PATH", "CFLAGS", "CXXFLAGS",
                    "CUDAFLAGS", "PIP_INDEX_URL", "PIP_EXTRA_INDEX_URL", "PIP_FIND_LINKS"):
            env.pop(key, None)
        env.update(HOME=str(work/"home"), TMPDIR=str(work/"tmp"), MAMBA_ROOT_PREFIX=str(work/"mamba"),
                   CONDA_PKGS_DIRS=str(work/"conda-cache"), PIP_CONFIG_FILE="/dev/null", PIP_NO_INDEX="1",
                   PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1", MAX_JOBS="2", FORCE_CUDA="1",
                   CUDA_CACHE_PATH=str(work/"cuda-cache"), TORCH_CUDA_ARCH_LIST="8.9",
                   CUDA_HOME="/usr/local/cuda", CC="/usr/bin/gcc", CXX="/usr/bin/g++",
                   PATH=f"{ENV}/bin:/usr/local/cuda/bin:/usr/bin:/bin")
        by_name = {Path(r["target"]).name: Path(r["target"]) for r in rows}
        launcher = by_name["micromamba"]
        launcher.chmod(0o700)
        recipe = HERE / "conda_order.json"
        conda = json.loads(recipe.read_bytes())
        explicit = EVIDENCE / "conda_explicit.txt"
        with explicit.open("x", encoding="utf-8") as f:
            f.write("@EXPLICIT\n")
            for name in conda:
                f.write(by_name[name].as_uri() + "\n")
        step("01_conda", [str(launcher), "--no-rc", "create", "-y", "--offline", "-p", str(ENV),
                          "--file", str(explicit)], env, start, ledger)
        pip = [str(ENV/"bin/python"), "-I", "-B", "-m", "pip", "--disable-pip-version-check"]
        wheel_args = ["--no-index", "--no-cache-dir", "--only-binary=:all:"]
        step("02_wheels", pip + ["install", "--no-compile", "--require-hashes", *wheel_args,
             "--find-links", str(STAGING/"wheels"), "--find-links", str(STAGING/"built_wheels"),
             "-r", str(HERE/"pip_offline_exact.txt")], env, start, ledger)
        step("03_extract_sap", ["tar", "-xzf", str(by_name[req["sap_archive"]]), "--strip-components=1",
                                "-C", str(new_directory(ROOT/"shape_as_points"))], env, start, ledger)
        source = new_directory(work/"pytorch3d")
        step("04_extract_pytorch3d", ["tar", "-xzf", str(by_name[req["pytorch3d_archive"]]),
                                     "--strip-components=1", "-C", str(source)], env, start, ledger)
        mem = Path("/sys/fs/cgroup/memory")
        mem_limit = int((mem/"memory.limit_in_bytes").read_text())
        mem_used = int((mem/"memory.usage_in_bytes").read_text())
        if mem_limit < 40*GIB or mem_limit-mem_used < 12*GIB:
            raise RuntimeError("container memory unavailable for compilation")
        step("05_build_pytorch3d", pip + ["wheel", "--no-index", "--no-cache-dir", "--no-deps",
             "--no-build-isolation", "--wheel-dir", str(work/"compiled"), "."], env, start, ledger, cwd=source)
        builds = list((work/"compiled").glob("pytorch3d-0.7.8-*.whl"))
        if len(builds) != 1:
            raise ValueError("unexpected PyTorch3D wheel")
        dump(EVIDENCE/"pytorch3d_wheel_identity.json", identity(builds[0]))
        step("06_install_pytorch3d", pip + ["install", "--no-index", "--no-cache-dir", "--no-deps", "--no-compile",
                                            str(builds[0])], env, start, ledger)
        step("07_pip_check", pip + ["check"], env, start, ledger)
        step("08_environment_freeze", pip + ["freeze", "--all"], env, start, ledger)
        verify = (
            "import importlib.metadata as m, importlib.util as u, sys, torch, igl, "
            "pytorch3d._C, torch_scatter, open3d; "
            "assert sys.version.split()[0]=='3.10.20' and torch.version.cuda=='11.8'; "
            "assert m.version('torch')=='2.4.1+cu118' and m.version('pytorch3d')=='0.7.8'; "
            "assert m.version('torch-scatter')=='2.1.2+pt24cu118'; "
            "assert hasattr(igl,'adjacency_matrix') and hasattr(igl,'connected_components'); "
            f"sys.path.insert(0,{str(ROOT/'shape_as_points')!r}); import optim; "
            "print(torch.__version__, torch.version.cuda, pytorch3d._C.__file__, torch_scatter.__file__, "
            "open3d.__file__, igl.__file__, optim.__file__)"
        )
        step("09_import_abi", [str(ENV/"bin/python"), "-I", "-B", "-c", verify], env, start, ledger)
    except BaseException as exc:
        error = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        dump(EVIDENCE/"completion.json", dict(status="INSTALLED_IMPORT_VERIFIED" if error is None else "FAILED_STOP",
             error=error, request_sha256=request_sha, observations=ledger, wall_seconds=time.monotonic()-start,
             demo_calls=0, smoke_calls=0, automatic_retry=False))


def new_directory(path):
    path.mkdir()
    return path


def main():
    request = HERE / "install_request.json"
    digest = sha(request)
    if sys.argv[1:] != [digest]:
        raise SystemExit("supply the complete authorized installation SHA256")
    install(json.loads(request.read_bytes()), digest)


if __name__ == "__main__":
    main()
