"""Transfer exactly the SHA-bound SAP payload using the active HPC connection."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import shlex
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parent / "transport_install_freeze_v1"
CLIENT = ["wsl.exe", "-e", "/home/zhj/.local/bin/hpc5000"]
GIB = 2**30


def file_identity(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(2**20), b""):
            h.update(b)
    return dict(bytes=path.stat().st_size, sha256=h.hexdigest())


def invoke(args, log, timeout, markers=()):
    ended = subprocess.run(CLIENT+args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    msg = ended.stdout.decode("utf-8", errors="replace").replace("\x00", "")
    log.write(msg)
    log.flush()
    if ended.returncode or any(marker not in msg for marker in markers):
        raise RuntimeError(f"HPC {args[0]} failed with code {ended.returncode}: {msg[-700:]}")


def invoke_remote(script, log, markers=(), seconds=60):
    invoke(["exec", "--timeout", str(seconds), "--", script], log, seconds+15, markers)


def wsl_path(path):
    return f"/mnt/{path.drive[0].lower()}/{path.as_posix()[3:]}"


def execute(req, digest):
    batches = req["batches"]
    dirs = req["create_directories"]
    stage = PurePosixPath(dirs[0])
    if (stage != PurePosixPath("/tmp/pv_scale_sap_nv0dr7_v1")
            or req["target_host"] != "shu-common-25721452-notebook-nv0dr7-0"
            or req["overwrite"] or not req["install_approval_separate"]
            or len(batches) != 9 or len(dirs) != 7):
        raise ValueError("authorization scope mismatch")
    q = shlex.quote
    rows = [row for batch in batches for row in batch["files"]]
    if (len(rows) != req["files_total"] or len({r["target"] for r in rows}) != len(rows)
            or sum(x["identity"]["bytes"] for x in rows) != req["bytes_total"]):
        raise ValueError("authorization count mismatch")
    for row in rows:
        p, target = Path(row["local"]), PurePosixPath(row["target"])
        if ".." in target.parts or target.parent.as_posix() not in dirs or stage not in target.parents:
            raise ValueError("outside authorized staging tree")
        if not p.is_file() or file_identity(p) != row["identity"]:
            raise ValueError(f"local identity mismatch: {p.name}")
    for i, batch in enumerate(batches, 1):
        if (batch["batch"] != i or batch["bytes"] > GIB or len(batch["files"]) > 40
                or batch["bytes"] != sum(x["identity"]["bytes"] for x in batch["files"])):
            raise ValueError("batch bound changed")
    gpu = q(req["gpu_uuid"])
    host = q(req["target_host"])
    guard = (f'set -eu; test "$(hostname)" = {host}; '
             f'test "$(nvidia-smi --query-gpu=uuid --format=csv,noheader)" = {gpu}; '
             'test "$(id -u)" = 1000; '
             'test "$(stat -c %d /home/jovyan)" = 197; test "$(stat -c %d /tmp)" = 210; '
             'test ! -e /home/jovyan/pv_scale_sap; test ! -L /home/jovyan/pv_scale_sap; '
             'test "$(df -B1 --output=avail /home/jovyan | tail -1)" -ge 19327352832; '
             'test "$(df -B1 --output=avail /tmp | tail -1)" -ge 12884901888; ')
    def save(path, obj):
        with path.open("x", encoding="utf-8") as file:
            json.dump(obj, file, indent=2)
            file.write("\n")
    with (BASE / "transport_session_v1.log").open("x", encoding="utf-8") as log:
        start = time.monotonic()
        verified = []
        error = None
        try:
            paths = " ".join(q(d) for d in dirs[1:])
            invoke_remote(guard + f'test ! -e {q(str(stage))}; test ! -L {q(str(stage))}; '
                          + f'umask 077; mkdir -- {q(str(stage))}; mkdir -- {paths}; echo SAP_STAGE_CREATED',
                          log, ("SAP_STAGE_CREATED",))
            for batch in batches:
                invoke_remote(guard + "echo SAP_BATCH_READY", log, ("SAP_BATCH_READY",))
                batch_start = time.monotonic()
                for row in batch["files"]:
                    target = row["target"]
                    path = Path(row["local"])
                    ident = row["identity"]
                    before = time.monotonic()
                    invoke(["put", "--timeout", "1800", wsl_path(path), target], log, 1830)
                    invoke_remote(
                        f'set -eu; test "$(hostname)" = {host}; test -f {q(target)}; test ! -L {q(target)}; '
                        f'test "$(stat -c %s -- {q(target)})" = {ident["bytes"]}; '
                        f'test "$(sha256sum -- {q(target)} | cut -d " " -f 1)" = {ident["sha256"]}; '
                        'echo SAP_FILE_VERIFIED', log, ("SAP_FILE_VERIFIED",), seconds=120)
                    verified.append(dict(batch=batch["batch"], target=target, identity=ident, seconds=time.monotonic()-before))
                    print(f'{len(verified)}/{len(rows)} verified {path.name}', flush=True)
                save(BASE / f'transport_batch_{batch["batch"]:02d}_receipt.json',
                     dict(status="COMPLETE", batch=batch["batch"], request_sha256=digest,
                          bytes=batch["bytes"], files=verified[-len(batch["files"]):],
                          wall_seconds=time.monotonic()-batch_start))
            invoke_remote(guard + f'test "$(find {q(str(stage))} -type f | wc -l)" = {len(rows)}; '
                          f'test "$(find {q(str(stage))} -type d | wc -l)" = {len(dirs)}; '
                          f'test "$(du -sB1 {q(str(stage))} | cut -f1)" -le {8*GIB}; '
                          'echo SAP_STAGE_INVENTORY_VERIFIED', log, ("SAP_STAGE_INVENTORY_VERIFIED",))
        except BaseException as exc:
            error = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            save(BASE / "transport_execution_receipt_v1.json",
                 dict(status="COMPLETE" if error is None else "STOPPED", request_sha256=digest,
                      verified_count=len(verified), files=verified, wall_seconds=time.monotonic()-start,
                      error=error, installation_calls=0))


def main():
    request = BASE / "transport_authorization_v1.json"
    raw = request.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if sys.argv[1:] != [digest]:
        raise SystemExit("authorized transport SHA256 required")
    execute(json.loads(raw), digest)


if __name__ == "__main__":
    main()
