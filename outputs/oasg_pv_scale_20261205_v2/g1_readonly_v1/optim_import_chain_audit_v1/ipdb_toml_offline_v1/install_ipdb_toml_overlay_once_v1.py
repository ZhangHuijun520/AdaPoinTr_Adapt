"""Install two hash-bound wheels into a new SAP-only Python supplement."""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path("/home/jovyan/pv_scale_sap")
STAGE = Path("/tmp/pv_scale_sap_nv0dr7_v1/ipdb_toml_transport_v1")
OUTPUT = ROOT/"ipdb_toml_v1"
PYTHON = ROOT/"env/bin/python"
VERSIONS = {"ipdb": "0.13.7", "toml": "0.10.2"}


def identity(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"not a regular file: {path}")
    h = hashlib.sha256()
    n = 0
    with path.open("rb") as f:
        for b in iter(lambda: f.read(2**20), b""):
            h.update(b)
            n += len(b)
    return dict(bytes=n, sha256=h.hexdigest())


def save(path, record):
    with path.open("x", encoding="utf-8") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")


def preflight(req):
    if (req["schema"] != "PV_SCALE_G1_SAP_IPDB_TOML_INSTALL_V1"
            or req["output"] != str(OUTPUT) or req["stage"] != str(STAGE)
            or req["versions"] != VERSIONS or len(req["wheels"]) != 2
            or req["automatic_retry"] is not False):
        raise ValueError("request scope changed")
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"],
                                  encoding="ascii", timeout=15).strip()
    if (platform.node() != req["hostname"] or os.getuid() != 1000 or gpu != req["gpu_uuid"]
            or STAGE.resolve() != STAGE or ROOT.resolve() != ROOT
            or STAGE.stat().st_dev != 210 or ROOT.stat().st_dev != 197
            or min(shutil.disk_usage(STAGE).free, shutil.disk_usage(ROOT).free) < 8*2**30):
        raise RuntimeError("host, mount or disk condition changed")
    if identity(Path(__file__)) != req["entry"] or os.path.lexists(OUTPUT):
        raise ValueError("entry identity or destination changed")
    for relative, digest in req["retained_sha256"].items():
        if identity(ROOT/relative)["sha256"] != digest:
            raise ValueError(f"retained asset changed: {relative}")
    for row in req["wheels"]:
        target = STAGE/row["filename"]
        if target.parent != STAGE or identity(target) != row["identity"]:
            raise ValueError("wheel identity differs")
    check = ("import importlib.metadata as m, sys,json; "
             "print(json.dumps([sys.version.split()[0],m.version('ipython'),m.version('setuptools')]))")
    found = json.loads(subprocess.check_output([str(PYTHON),"-I","-B","-c",check],timeout=20))
    if found != ["3.10.20","8.39.0","75.6.0"]:
        raise ValueError("base runtime versions changed")


def run(req, digest):
    preflight(req)
    OUTPUT.mkdir()
    error = None
    installed = {}
    try:
        lock = OUTPUT/"requirements.sha256.txt"
        with lock.open("x", encoding="ascii") as f:
            for row in req["wheels"]:
                name = row["name"]
                f.write(f'{name}=={VERSIONS[name]} --hash=sha256:{row["identity"]["sha256"]}\n')
        target = OUTPUT/"site"
        tmp = OUTPUT/"tmp"
        tmp.mkdir()
        clean = os.environ.copy()
        for name in ("PYTHONPATH","PYTHONHOME","PIP_FIND_LINKS","PIP_EXTRA_INDEX_URL","PIP_INDEX_URL"):
            clean.pop(name, None)
        clean.update(PIP_NO_INDEX="1", PIP_CONFIG_FILE="/dev/null", TMPDIR=str(tmp))
        with (OUTPUT/"install.log").open("xb") as log:
            subprocess.run([str(PYTHON),"-I","-B","-m","pip","--disable-pip-version-check","install",
                            "--no-index","--no-deps","--only-binary=:all:","--no-cache-dir","--no-compile",
                            "--require-hashes","--find-links",str(STAGE),"--target",str(target),"-r",str(lock)],
                           check=True,env=clean,stdout=log,stderr=subprocess.STDOUT,timeout=90)
        installed = {x.metadata["Name"].lower():x.version for x in importlib.metadata.distributions(path=[str(target)])}
        if installed != VERSIONS:
            raise ValueError("installed wheel scope differs")
    except BaseException as exc:
        error = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        save(OUTPUT/"completion.json", dict(status="PYTHON_SUPPLEMENT_READY" if error is None else "FAILED_STOP",
             error=error, request_sha256=digest, distributions=installed,
             base_environment=str(ROOT/"env"), open3d_overlay=str(ROOT/"open3d_abi_v1"),
             import_attempts=0, demo_calls=0, automatic_retry=False))


if __name__ == "__main__":
    path = STAGE/"ipdb_toml_install_request.json"
    digest = identity(path)["sha256"]
    if sys.argv[1:] != [digest]:
        raise SystemExit("complete authorized installation SHA256 required")
    run(json.loads(path.read_bytes()),digest)
