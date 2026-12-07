"""Single headless SAP import using the frozen ELF and Python supplements."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path("/home/jovyan/pv_scale_sap")
STAGE = Path("/tmp/pv_scale_sap_nv0dr7_v1/open3d_import_transport_v2")
OUT = ROOT/"open3d_import_v2"
BASE = ROOT/"env"
SAP = ROOT/"shape_as_points"
SITE = ROOT/"ipdb_toml_v1/site"
ELF_ROOT = ROOT/"open3d_abi_v1"
LIB = ELF_ROOT/"usr/lib/x86_64-linux-gnu"
OPEN3D = BASE/"lib/python3.10/site-packages/open3d"


def sha(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"not regular file: {path}")
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(2**20), b""):
            h.update(b)
    return h.hexdigest()


def pin(path, digest):
    if sha(path) != digest:
        raise ValueError(f"identity changed: {path}")


def save(path, result):
    with path.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")


def preflight(request):
    if (request["schema"] != "PV_SCALE_G1_SAP_HEADLESS_IMPORT_V2" or request["output"] != str(OUT)
            or request["stage"] != str(STAGE) or request["timeout_seconds"] != 180
            or request["automatic_retry"] is not False or len(request["source_hashes"]) != 24
            or len(request["supplement_hashes"]) != 25):
        raise ValueError("request boundary changed")
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"],
                                  encoding="ascii", timeout=15).strip()
    if (platform.node() != request["hostname"] or os.getuid() != 1000 or gpu != request["gpu_uuid"]
            or ROOT.resolve() != ROOT or STAGE.resolve() != STAGE or ROOT.stat().st_dev != 197
            or STAGE.stat().st_dev != 210 or os.path.lexists(OUT)
            or min(shutil.disk_usage(ROOT).free, shutil.disk_usage(STAGE).free) < 8*2**30):
        raise RuntimeError("target, disk or output condition changed")
    pin(Path(__file__), request["entry_sha256"])
    for root, key in ((ROOT, "receipt_hashes"), (SAP, "source_hashes"), (SITE, "supplement_hashes")):
        for name, digest in request[key].items():
            p = root/name
            if not p.is_absolute() or p.resolve() != p or root not in p.parents:
                raise ValueError("unsafe bound path")
            pin(p,digest)
    pin(OPEN3D/"cpu/pybind.cpython-310-x86_64-linux-gnu.so", request["open3d_cpu_sha256"])
    pin(Path(request["pytorch3d_wheel_path"]), request["pytorch3d_wheel_sha256"])
    overlay = json.loads((ELF_ROOT/"completion.json").read_bytes())
    installed = json.loads((ROOT/"ipdb_toml_v1/completion.json").read_bytes())
    if (overlay["status"] != "OVERLAY_READY" or len(overlay["libraries"]) != 8
            or installed["status"] != "PYTHON_SUPPLEMENT_READY"
            or installed["distributions"] != {"ipdb":"0.13.7","toml":"0.10.2"}):
        raise ValueError("prior admit record changed")
    for name, record in overlay["libraries"].items():
        file = (LIB/name).resolve()
        if file != ELF_ROOT/record["path"] or ELF_ROOT not in file.parents:
            raise ValueError("overlay SONAME resolution changed")
        pin(file,record["sha256"])


def run(request, digest):
    preflight(request)
    OUT.mkdir()
    started = time.monotonic()
    issue = None
    try:
        save(OUT/"started.json",dict(request_sha256=digest))
        cache = OUT/"cache"
        cache.mkdir()
        env = os.environ.copy()
        for key in ("PYTHONPATH","PYTHONHOME","LD_PRELOAD","DISPLAY","WAYLAND_DISPLAY"):
            env.pop(key,None)
        env.update(LD_LIBRARY_PATH=str(LIB), CUDA_VISIBLE_DEVICES="", PYTHONNOUSERSITE="1",
                   PYTHONDONTWRITEBYTECODE="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
                   MPLCONFIGDIR=str(cache), XDG_CACHE_HOME=str(cache))
        ldd = subprocess.check_output(["ldd",str(OPEN3D/"cpu/pybind.cpython-310-x86_64-linux-gnu.so")],
                                     encoding="utf-8",timeout=25,
                                     env=dict(env,LD_LIBRARY_PATH=f"{LIB}:{OPEN3D}"))
        (OUT/"open3d_ldd.log").write_text(ldd,encoding="utf-8")
        if "not found" in ldd or any(f"{n} => {LIB}/" not in ldd for n in ("libGL.so.1","libX11.so.6")):
            raise RuntimeError("Open3D ELF closure differs")
        code = """
import importlib.metadata as md, json, sys
from pathlib import Path
site, sap, base, overlay = map(Path, sys.argv[1:])
sys.path.insert(0,str(site))
import ipdb, toml
from ipdb import set_trace
assert set_trace is ipdb.set_trace and callable(set_trace)
assert all(site in Path(m.__file__).resolve().parents for m in (ipdb,toml))
print("SUPPLEMENT_IMPORT_PASS", flush=True)
import torch, igl, open3d, pytorch3d._C, torch_scatter
assert sys.version.split()[0]=="3.10.20" and torch.version.cuda=="11.8"
pins={"ipdb":"0.13.7","toml":"0.10.2","ipython":"8.39.0","setuptools":"75.6.0",
      "torch":"2.4.1+cu118","pytorch3d":"0.7.8","torch-scatter":"2.1.2+pt24cu118","open3d":"0.19.0"}
assert {k:md.version(k) for k in pins}==pins
assert all(base in Path(m.__file__).resolve().parents for m in (torch,igl,open3d,pytorch3d._C,torch_scatter))
assert hasattr(igl,"adjacency_matrix") and hasattr(igl,"connected_components")
sys.path.insert(0,str(sap))
import optim
assert Path(optim.__file__).resolve()==sap/"optim.py" and callable(optim.main)
maps=Path("/proc/self/maps").read_text().splitlines()
for lib in ("libGL.so.1","libX11.so.6"):
    assert any(str(overlay)+"/" in l and lib in l for l in maps),lib
print("SAP_OPTIM_HEADLESS_IMPORT_PASS",json.dumps(pins,sort_keys=True),flush=True)
"""
        with (OUT/"import.log").open("xb") as f:
            subprocess.run([str(BASE/"bin/python"),"-I","-B","-c",code,
                            str(SITE),str(SAP),str(BASE),str(ELF_ROOT)],
                           cwd=SAP, env=env, check=True,timeout=180,stdout=f,stderr=subprocess.STDOUT)
        if "SAP_OPTIM_HEADLESS_IMPORT_PASS" not in (OUT/"import.log").read_text(encoding="utf-8"):
            raise RuntimeError("missing success marker")
    except BaseException as exc:
        issue=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        assets={name:sha(OUT/name) for name in ("started.json","open3d_ldd.log","import.log") if (OUT/name).is_file()}
        save(OUT/"completion.json",dict(
            status="HEADLESS_IMPORT_PASS" if issue is None else "FAILED_STOP", request_sha256=digest,
            error=issue, artifact_sha256=assets, wall_seconds=time.monotonic()-started,
            demo_calls=0,gpu_kernels_requested=0,automatic_retry=False))


if __name__ == "__main__":
    path = STAGE/"headless_import_request_v2.json"
    digest = sha(path)
    if sys.argv[1:] != [digest]:
        raise SystemExit("supply separately authorized complete SHA256")
    run(json.loads(path.read_bytes()),digest)
