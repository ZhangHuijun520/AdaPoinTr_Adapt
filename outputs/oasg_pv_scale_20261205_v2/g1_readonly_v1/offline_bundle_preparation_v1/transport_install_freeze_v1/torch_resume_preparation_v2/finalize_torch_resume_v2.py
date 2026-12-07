"""Reconstruct and verify one authorized Torch wheel from a frozen prefix and tail."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

STAGE = Path("/tmp/pv_scale_sap_nv0dr7_v1")
RECOVERY = STAGE / "recovery_torch_v2"
TARGET = STAGE / "wheels/torch-2.4.1+cu118-cp310-cp310-linux_x86_64.whl"
REQUEST = RECOVERY / "torch_resume_request.json"
GIB = 2**30
CHUNK_LIMIT = 32*2**20


def copy_exact(source, destination, count):
    h = hashlib.sha256()
    while count:
        chunk = source.read(min(count, 2**20))
        if not chunk:
            raise ValueError("source truncated")
        count -= len(chunk)
        h.update(chunk)
        if destination is not None:
            destination.write(chunk)
    return h.hexdigest()


def identity(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"not a regular file: {path}")
    n = path.stat().st_size
    with path.open("rb") as f:
        h = copy_exact(f, None, n)
    return dict(bytes=n, sha256=h)


def write_json(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def merge(prefix, candidate, chunks, expected_prefix, expected_full):
    if identity(prefix) != expected_prefix:
        raise ValueError("prefix changed")
    offset = expected_prefix["bytes"]
    with candidate.open("xb") as out:
        with prefix.open("rb") as f:
            if copy_exact(f, out, offset) != expected_prefix["sha256"]:
                raise ValueError("prefix changed during copy")
        for part in chunks:
            path = Path(part["target"])
            size = part["identity"]["bytes"]
            if (part["offset"] != offset or not 0 < size <= CHUNK_LIMIT
                    or identity(path) != part["identity"]):
                raise ValueError("tail chunk identity or offset changed")
            with path.open("rb") as f:
                if copy_exact(f, out, size) != part["identity"]["sha256"]:
                    raise ValueError("tail chunk changed during copy")
            offset += size
        out.flush()
        os.fsync(out.fileno())
    if offset != expected_full["bytes"] or identity(candidate) != expected_full:
        raise ValueError("reassembled wheel identity mismatch")


def finish(req, request_sha):
    if (req["schema"] != "PV_SCALE_G1_SAP_TORCH_RESUME_v2" or req["target"] != str(TARGET)
            or req["recovery_root"] != str(RECOVERY) or req["automatic_retry"] is not False
            or len(req["chunks"]) != 15):
        raise ValueError("request scope changed")
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"],
                                  encoding="ascii", timeout=15).strip()
    if (platform.node() != req["hostname"] or os.getuid() != 1000 or gpu != req["gpu_uuid"]
            or STAGE.resolve() != STAGE or RECOVERY.resolve() != RECOVERY
            or TARGET.parent.resolve() != TARGET.parent
            or STAGE.stat().st_dev != 210 or Path("/home/jovyan").stat().st_dev != 197):
        raise RuntimeError("execution identity changed")
    if (os.path.lexists("/home/jovyan/pv_scale_sap") or shutil.disk_usage(STAGE).free < 12*GIB
            or shutil.disk_usage("/home/jovyan").free < 18*GIB):
        raise RuntimeError("install root or disk state changed")
    if identity(Path(__file__)) != req["finalizer"]:
        raise ValueError("finalizer identity changed")
    for row in req["reused_files"]:
        if identity(Path(row["target"])) != row["identity"]:
            raise ValueError("reused control identity changed")
    for i, part in enumerate(req["chunks"]):
        path = RECOVERY / f"tail-{i:02d}.bin"
        if part["target"] != str(path) or identity(path) != part["identity"]:
            raise ValueError("staged tail identity changed")
    used = int(subprocess.check_output(["du", "-sB1", str(STAGE)], timeout=20).split()[0])
    if used + req["complete"]["bytes"] > 8*GIB:
        raise RuntimeError("temporary disk budget exceeded")
    candidate = RECOVERY / "candidate.whl"
    backup = RECOVERY / "original_prefix.whl.partial"
    receipt = RECOVERY / "completion.json"
    if any(os.path.lexists(p) for p in (candidate, backup, receipt, RECOVERY/"started.json")):
        raise FileExistsError("prior assembly evidence exists")
    write_json(RECOVERY/"started.json", dict(request_sha256=request_sha))
    problem = None
    try:
        merge(TARGET, candidate, req["chunks"], req["prefix"], req["complete"])
        if identity(TARGET) != req["prefix"]:
            raise ValueError("existing staged file changed")
        os.link(TARGET, backup, follow_symlinks=False)
        if identity(backup) != req["prefix"]:
            raise ValueError("prefix backup identity mismatch")
        os.replace(candidate, TARGET)
        if identity(TARGET) != req["complete"]:
            raise ValueError("final wheel identity mismatch")
    except BaseException as exc:
        problem = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        write_json(receipt, dict(status="TORCH_RESUME_VERIFIED" if problem is None else "FAILED_STOP",
                                request_sha256=request_sha, error=problem,
                                output=identity(TARGET) if problem is None else None,
                                preserved_prefix=identity(backup) if problem is None else None,
                                installation_calls=0, automatic_retry=False))


if __name__ == "__main__":
    digest = identity(REQUEST)["sha256"]
    if sys.argv[1:] != [digest]:
        raise SystemExit("supply complete authorized continuation SHA256")
    finish(json.loads(REQUEST.read_bytes()), digest)
