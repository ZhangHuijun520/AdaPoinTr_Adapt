"""Commit one complete split payload without replacing any canonical file."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

STAGE = Path("/tmp/pv_scale_sap_nv0dr7_v1")
REC = STAGE / "recovery_transport_v4"
GIB = 2**30
PIECE = 32*2**20


def consume(path, sink=None):
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"unsafe input path: {path}")
    n = 0
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(2**20), b""):
            n += len(block)
            h.update(block)
            if sink is not None:
                sink.write(block)
    return dict(bytes=n, sha256=h.hexdigest())


def enforce_space(extra=0):
    used = int(subprocess.check_output(["du", "-sB1", str(STAGE)], timeout=30).split()[0])
    if (used+extra > 8*GIB or shutil.disk_usage(STAGE).free < 12*GIB+extra
            or shutil.disk_usage("/home/jovyan").free < 18*GIB):
        raise RuntimeError("space guard")


def assemble(row, workspace):
    target = Path(row["target"])
    candidate = workspace/"candidate"
    parts = []
    offset = 0
    for i, piece in enumerate(row["parts"]):
        part = Path(piece["target"])
        size = piece["identity"]["bytes"]
        if part != workspace/f"part-{i:03d}" or not 0 < size <= PIECE or piece["offset"] != offset:
            raise ValueError("fragment layout mismatch")
        offset += size
        parts.append((part, piece["identity"]))
    if offset != row["identity"]["bytes"] or os.path.lexists(target):
        raise ValueError("target or total length mismatch")
    with candidate.open("xb") as out:
        for part, expected in parts:
            if consume(part, out) != expected:
                raise ValueError("fragment hash mismatch")
        out.flush()
        os.fsync(out.fileno())
    if consume(candidate) != row["identity"]:
        raise ValueError("candidate hash mismatch")
    os.link(candidate, target, follow_symlinks=False)
    if consume(target) != row["identity"]:
        raise ValueError("published wheel hash mismatch")
    # These paths are exact entries of this authorized item; the canonical file
    # and previously frozen Torch evidence are outside this cleanup.
    candidate.unlink()
    for part, _ in parts:
        part.unlink()
    workspace.rmdir()


def guard(req):
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"],
                                  encoding="ascii", timeout=15).strip()
    if (platform.node() != req["hostname"] or gpu != req["gpu_uuid"] or os.getuid() != 1000
            or STAGE.resolve() != STAGE or REC.resolve() != REC or STAGE.stat().st_dev != 210
            or Path("/home/jovyan").stat().st_dev != 197 or os.path.lexists("/home/jovyan/pv_scale_sap")):
        raise RuntimeError("target identity changed")


def main():
    digest, action = sys.argv[1:3]
    f = REC/"remaining150_request.json"
    if consume(f)["sha256"] != digest:
        raise ValueError("authorized request SHA256 differs")
    req = json.loads(f.read_bytes())
    if (req["schema"] != "PV_SCALE_G1_SAP_REMAINING150_v4" or len(req["rows"]) != 150
            or len(req["reused"]) != 4 or consume(Path(__file__)) != req["assembly_entry"]):
        raise ValueError("request scope or code differs")
    guard(req)
    if action == "assemble" and len(sys.argv) == 4:
        i = int(sys.argv[3])
        if not 0 <= i < len(req["rows"]):
            raise ValueError("item index")
        row = req["rows"][i]
        target = Path(row["target"])
        if (not row["parts"] or target.parent.resolve() != target.parent
                or target.parent.parent != STAGE or target.parent.name not in req["canonical_subdirs"]):
            raise ValueError("unsafe target")
        enforce_space(row["identity"]["bytes"])
        assemble(row, REC/f"item-{i:03d}")
        print("SAP_ITEM_PUBLISHED", flush=True)
    elif action == "audit" and len(sys.argv) == 3:
        enforce_space()
        all_rows = req["reused"]+req["rows"]
        expected = {row["target"] for row in all_rows}
        found = {str(p) for group in req["canonical_subdirs"] for p in (STAGE/group).iterdir()}
        if len(expected) != 154 or found != expected:
            raise ValueError("canonical inventory differs")
        audited = []
        for row in all_rows:
            actual = consume(Path(row["target"]))
            if actual != row["identity"]:
                raise ValueError(f"final inventory hash mismatch: {row['target']}")
            audited.append(dict(target=row["target"], identity=actual))
        with (REC/"canonical_inventory_receipt.json").open("x", encoding="utf-8") as out:
            json.dump(dict(status="CANONICAL_154_SHA256_PASS", request_sha256=digest,
                           files=audited, installs=0), out, indent=2)
            out.write("\n")
        print("SAP_CANONICAL_154_VERIFIED", flush=True)
    else:
        raise ValueError("unsupported action")


if __name__ == "__main__":
    main()
