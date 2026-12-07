"""Launch the existing SAP resume request using independently bounded calls."""
import importlib.util
import json
from pathlib import Path
import shlex
import sys
import time

HERE = Path(__file__).resolve().parent
EXPECTED = "ee5cb841f766fd340ce0dad0c2fd9293d5d6578ab209ba6b4e53c4d3de727b00"
MAX_REMOTE_BYTES = 1024

spec = importlib.util.spec_from_file_location("sap_transport", HERE.parents[1]/"transport_sap_offline_once_v1.py")
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)


def plan(req, request, pinned):
    q = shlex.quote
    prefix = f'set -eu; test "$(hostname)" = {q(req["hostname"])}; '
    stage = q(req["recovery_root"])
    def check(path, record):
        p = q(path)
        return (f'test -f {p}; test ! -L {p}; '
                f'test "$(stat -c %s -- {p})" = {record["bytes"]}; '
                f'test "$(sha256sum -- {p} | cut -d " " -f 1)" = {record["sha256"]}; ')
    controls = [
        (prefix + 'test "$(id -u)" = 1000; '
         f'test "$(nvidia-smi --query-gpu=uuid --format=csv,noheader)" = {q(req["gpu_uuid"])}; ', "GPU_OK"),
        (prefix + 'test "$(stat -c %d /home/jovyan)" = 197; test "$(stat -c %d /tmp)" = 210; '
         'test "$(df -B1 --output=avail /home/jovyan | tail -1)" -ge 19327352832; '
         'test "$(df -B1 --output=avail /tmp | tail -1)" -ge 12884901888; '
         f'test ! -e {stage}; test ! -L {stage}; test ! -e /home/jovyan/pv_scale_sap; '
         'test ! -L /home/jovyan/pv_scale_sap; ', "PATH_SPACE_OK"),
        *[(prefix + check(x["target"], x["identity"]), f"CONTROL_{i}_OK")
          for i, x in enumerate(req["reused_files"], 1)],
        (prefix + check(req["target"], req["prefix"]), "PREFIX_OK"),
    ]
    start = prefix + f'test ! -e {stage}; test ! -L {stage}; umask 077; mkdir -- {stage}; '
    rows = [*req["chunks"], dict(local=req["finalizer_local"], target=req["finalizer_target"], identity=req["finalizer"]),
            dict(local=str(request), target=req["request_remote"], identity=pinned)]
    staged_checks = [(prefix + check(row["target"], row["identity"]), "STAGED_FILE_OK") for row in rows]
    finalize = prefix + f'/opt/conda/bin/python -I -B {q(req["finalizer_target"])} {EXPECTED}; '
    finish_checks = [
        (prefix + check(req["target"], req["complete"]), "FINAL_WHEEL_OK"),
        (prefix + check(req["recovery_root"]+"/original_prefix.whl.partial", req["prefix"]), "PREFIX_BACKUP_OK"),
        (prefix + f'test -f {stage}/completion.json; test ! -e /home/jovyan/pv_scale_sap; ', "FINAL_RECEIPT_OK"),
    ]
    lengths = [len((a+"echo "+b).encode()) for a,b in
               [*controls, (start,"RECOVERY_CREATED"), *staged_checks, (finalize,"ASSEMBLY_OK"), *finish_checks]]
    if len(rows) != 17 or len(req["reused_files"]) != 3 or max(lengths) > MAX_REMOTE_BYTES:
        raise ValueError("frozen scope or command bound exceeded")
    return controls, start, rows, staged_checks, finalize, finish_checks, max(lengths)


def run(req, request, pinned):
    checks, start, rows, staged_checks, finalize, finish_checks, _ = plan(req, request, pinned)
    for row in rows:
        if client.file_identity(Path(row["local"])) != row["identity"]:
            raise ValueError("local payload changed")
    seen = []
    steps = []
    error = None
    t0 = time.monotonic()
    with (HERE/"resume_short_attempt_v3.log").open("x", encoding="utf-8") as log:
        def remote(cmd, marker, timeout=25):
            client.invoke_remote(cmd + "echo " + marker, log, (marker,), seconds=timeout)
            steps.append(marker)
        try:
            for cmd, marker in checks:
                remote(cmd, marker)
            remote(start, "RECOVERY_CREATED")
            for row, (cmd, marker) in zip(rows, staged_checks):
                path = Path(row["local"])
                client.invoke(["put", "--timeout", "150", client.wsl_path(path), row["target"]], log, 165)
                remote(cmd, marker, 40)
                seen.append(row["target"])
                print(f"{len(seen)}/17 verified {path.name}", flush=True)
            remote(finalize, "ASSEMBLY_OK", 150)
            for cmd, marker in finish_checks:
                remote(cmd, marker, 45)
        except BaseException as exc:
            error = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            with (HERE/"resume_short_attempt_v3_receipt.json").open("x", encoding="utf-8") as f:
                json.dump(dict(status="TORCH_RESUME_VERIFIED" if not error else "FAILED_STOP",
                               request=pinned, steps=steps, staged_verified=seen,
                               error=error, elapsed_seconds=time.monotonic()-t0, installation_calls=0), f, indent=2)
                f.write("\n")


def main():
    request = HERE / "torch_resume_request.json"
    pinned = client.file_identity(request)
    if pinned["sha256"] != EXPECTED:
        raise SystemExit("request SHA256 mismatch")
    req = json.loads(request.read_bytes())
    if sys.argv[1:] == ["--check"]:
        print("MAX_REMOTE_COMMAND_BYTES", plan(req, request, pinned)[-1])
    elif sys.argv[1:] == ["run", EXPECTED]:
        run(req, request, pinned)
    else:
        raise SystemExit("new single execution authorization required")


if __name__ == "__main__":
    main()
