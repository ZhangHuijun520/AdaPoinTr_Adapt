"""One offline Open3D ELF overlay extraction or one independent headless import."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path("/home/jovyan/pv_scale_sap")
STAGE = Path("/tmp/pv_scale_sap_nv0dr7_v1/open3d_abi_transport_v1")
OVERLAY = ROOT/"open3d_abi_v1"
IMPORT = ROOT/"open3d_import_v1"
LIB = Path("usr/lib/x86_64-linux-gnu")
ENV = ROOT/"env"
OPEN3D = ENV/"lib/python3.10/site-packages/open3d"
PYBIND = OPEN3D/"cpu/pybind.cpython-310-x86_64-linux-gnu.so"
TIMEOUT = 180


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(2**20), b""):
            h.update(b)
    return h.hexdigest()


def check(path, expected):
    if path.is_symlink() or not path.is_file() or sha(path) != expected:
        raise ValueError(f"identity changed: {path}")


def dump(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")


def preflight(req):
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"],
                                  encoding="ascii", timeout=15).strip()
    if (platform.node() != req["hostname"] or os.getuid() != 1000 or gpu != req["gpu_uuid"]
            or ROOT.resolve() != ROOT or STAGE.resolve() != STAGE
            or ROOT.stat().st_dev != 197 or STAGE.stat().st_dev != 210
            or min(shutil.disk_usage(ROOT).free, shutil.disk_usage(STAGE).free) < 8*2**30):
        raise RuntimeError("target identity or free space changed")
    check(Path(__file__), req["entry_sha256"])
    check(PYBIND, req["open3d_pybind_sha256"])
    check(Path(req["pytorch3d_wheel_path"]), req["pytorch3d_wheel_sha256"])
    for name, digest in req["failure_evidence"].items():
        check(ROOT/"evidence"/name, digest)


def libraries(req):
    result = {}
    for name in req["overlay_sonames"]:
        p = (OVERLAY/LIB/name).resolve()
        if OVERLAY not in p.parents or not p.is_file():
            raise ValueError(f"missing overlay soname: {name}")
        result[name] = dict(path=str(p.relative_to(OVERLAY)), sha256=sha(p))
    return result


def overlay(req, digest):
    if len(req["debs"]) != 8 or req["overlay"] != str(OVERLAY):
        raise ValueError("package scope differs")
    for rec in req["debs"]:
        p = STAGE/rec["filename"]
        check(p, rec["sha256"])
        if p.stat().st_size != rec["bytes"]:
            raise ValueError("package byte count differs")
    OVERLAY.mkdir()
    error = None
    libs = {}
    try:
        with (OVERLAY/"extract.log").open("xb") as out:
            for rec in req["debs"]:
                subprocess.run(["/usr/bin/dpkg-deb", "-x", str(STAGE/rec["filename"]), str(OVERLAY)],
                               stdout=out, stderr=subprocess.STDOUT, timeout=20, check=True)
        libs = libraries(req)
        used = int(subprocess.check_output(["du", "-sB1", str(OVERLAY)], timeout=15).split()[0])
        if used > 32*2**20:
            raise RuntimeError("overlay disk cap")
    except BaseException as exc:
        error = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        dump(OVERLAY/"completion.json", dict(status="OVERLAY_READY" if error is None else "FAILED_STOP",
             error=error, request_sha256=digest, libraries=libs, import_calls=0))


def import_only(req, digest):
    source = OVERLAY/"completion.json"
    ready = json.loads(source.read_bytes())
    if (req["output"] != str(IMPORT) or ready["status"] != "OVERLAY_READY"
            or ready["request_sha256"] != req["overlay_request_sha256"]
            or ready["libraries"] != libraries(req)):
        raise ValueError("overlay receipt differs")
    IMPORT.mkdir()
    error = None
    try:
        env = os.environ.copy()
        for k in ("PYTHONPATH", "PYTHONHOME", "LD_PRELOAD", "DISPLAY", "WAYLAND_DISPLAY"):
            env.pop(k, None)
        env.update(LD_LIBRARY_PATH=str(OVERLAY/LIB), CUDA_VISIBLE_DEVICES="", PYTHONNOUSERSITE="1",
                   PYTHONDONTWRITEBYTECODE="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
        ld_env = dict(env, LD_LIBRARY_PATH=str(OVERLAY/LIB)+":"+str(OPEN3D))
        ldd = subprocess.check_output(["ldd", str(PYBIND)], env=ld_env,
                                      encoding="utf-8", timeout=25)
        (IMPORT/"open3d_ldd.log").write_text(ldd, encoding="utf-8")
        if "not found" in ldd or any(f"{name} => {OVERLAY/LIB}/" not in ldd
                                    for name in ("libGL.so.1", "libX11.so.6")):
            raise RuntimeError("Open3D loader closure failed")
        test = (
            "import importlib.metadata as m, sys, torch, igl, pytorch3d._C, torch_scatter, open3d; "
            "assert sys.version.split()[0]=='3.10.20' and torch.version.cuda=='11.8'; "
            "assert m.version('torch')=='2.4.1+cu118' and m.version('pytorch3d')=='0.7.8'; "
            "assert m.version('torch-scatter')=='2.1.2+pt24cu118' and open3d.__version__=='0.19.0'; "
            "assert hasattr(igl,'adjacency_matrix') and hasattr(igl,'connected_components'); "
            f"sys.path.insert(0,{str(ROOT/'shape_as_points')!r}); import optim; "
            "print('OPEN3D_AND_SAP_IMPORT_PASS', torch.__version__, pytorch3d._C.__file__, open3d.__file__, optim.__file__)"
        )
        with (IMPORT/"import.log").open("xb") as out:
            subprocess.run([str(ENV/"bin/python"), "-I", "-B", "-c", test], env=env,
                           cwd=str(ROOT/"shape_as_points"), check=True, timeout=TIMEOUT,
                           stdout=out, stderr=subprocess.STDOUT)
    except BaseException as exc:
        error = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        dump(IMPORT/"completion.json", dict(status="HEADLESS_IMPORT_PASS" if error is None else "FAILED_STOP",
             error=error, request_sha256=digest, overlay_receipt_sha256=sha(source),
             demo_calls=0, gpu_kernels_requested=0))


def main():
    mode, digest = sys.argv[1:]
    targets = {"extract": ("overlay_install_request.json", "SAP_OPEN3D_ELF_OVERLAY_V1", overlay),
               "import": ("import_only_request.json", "SAP_OPEN3D_HEADLESS_IMPORT_V1", import_only)}
    file, schema, operation = targets[mode]
    request = STAGE/file
    check(request, digest)
    req = json.loads(request.read_bytes())
    if req["schema"] != schema:
        raise ValueError("mode mismatch")
    preflight(req)
    operation(req, digest)


if __name__ == "__main__":
    main()
