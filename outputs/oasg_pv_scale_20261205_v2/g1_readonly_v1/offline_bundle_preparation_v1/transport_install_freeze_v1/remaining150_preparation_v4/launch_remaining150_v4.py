"""Transfer the separately authorized remainder, one verified final file at a time."""
import importlib.util
import json
from pathlib import Path
import shlex
import sys
import time

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sap_transport", HERE.parents[1]/"transport_sap_offline_once_v1.py")
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)
MAX_TRANSFER = 32*2**20


def commands(req, digest):
    q = shlex.quote
    root = req["recovery_root"]
    host = f'set -eu; test "$(hostname)" = {q(req["hostname"])}; '
    def verify(path, rec):
        p = q(path)
        return (f'test -f {p}; test ! -L {p}; test "$(stat -c %s -- {p})" = {rec["bytes"]}; '
                f'test "$(sha256sum -- {p} | cut -d " " -f 1)" = {rec["sha256"]}; ')
    space = ('test "$(df -B1 --output=avail /tmp | tail -1)" -ge 12884901888; '
             'test "$(df -B1 --output=avail /home/jovyan | tail -1)" -ge 19327352832; ')
    pre = [
        host + 'test "$(id -u)" = 1000; '
        f'test "$(nvidia-smi --query-gpu=uuid --format=csv,noheader)" = {q(req["gpu_uuid"])}; ',
        host + 'test "$(stat -c %d /home/jovyan)" = 197; test "$(stat -c %d /tmp)" = 210; '
        f'test ! -e {q(root)}; test ! -L {q(root)}; '
        'test ! -e /home/jovyan/pv_scale_sap; test ! -L /home/jovyan/pv_scale_sap; ' + space,
        *[host + verify(row["target"], row["identity"]) for row in req["reused"]],
    ]
    shell = f'/opt/conda/bin/python -I -B {q(root+"/assemble_sap_transport_v4.py")} {digest}'
    return host, space, verify, pre, shell


def main():
    request = HERE/"remaining150_request.json"
    request_id = client.file_identity(request)
    digest = request_id["sha256"]
    r = json.loads(request.read_bytes())
    if sys.argv[1:] != ["run", digest]:
        raise SystemExit("authorize and supply the complete request SHA256")
    if (r["schema"] != "PV_SCALE_G1_SAP_REMAINING150_v4"
            or client.file_identity(Path(__file__)) != r["launcher"]
            or len(r["reused"]) != 4 or len(r["rows"]) != 150):
        raise ValueError("scope mismatch")
    root = r["recovery_root"]
    host, space, verify, preflight, shell = commands(r, digest)
    entry = HERE/"assemble_sap_transport_v4.py"
    controls = [(entry, root+"/"+entry.name, r["assembly_entry"]),
                (request, root+"/"+request.name, request_id)]
    for path, _, expect in controls:
        if client.file_identity(path) != expect:
            raise ValueError("control hash differs")
    for row in r["rows"]:
        for item in row["parts"] or [row]:
            if item["identity"]["bytes"] > MAX_TRANSFER or client.file_identity(Path(item["local"])) != item["identity"]:
                raise ValueError("file identity or capacity differs")
    started = time.monotonic()
    verified, uploaded = [], []
    error = None
    with (HERE/"remaining150_execution_v4.log").open("x", encoding="utf-8") as log:
        def remote(cmd, marker="SAP_OK", seconds=40):
            cmd += "echo "+marker
            if len(cmd.encode()) > 1024:
                raise ValueError("remote call length bound")
            client.invoke_remote(cmd, log, (marker,), seconds=seconds)
        def put(local, target, ident):
            p = shlex.quote(target)
            remote(host+f'test ! -e {p}; test ! -L {p}; '+space)
            client.invoke(["put","--timeout","150",client.wsl_path(Path(local)),target],log,165)
            remote(host+verify(target,ident),seconds=60)
            uploaded.append(target)
        try:
            for cmd in preflight:
                remote(cmd)
            rootq = shlex.quote(root)
            remote(host+f'test ! -e {rootq}; test ! -L {rootq}; umask 077; mkdir -- {rootq}; ')
            for local,target,record in controls:
                put(local,target,record)
            for i, row in enumerate(r["rows"]):
                if row["parts"]:
                    work = shlex.quote(f'{root}/item-{i:03d}')
                    remote(host+space+f'umask 077; mkdir -- {work}; ')
                    for part in row["parts"]:
                        put(part["local"],part["target"],part["identity"])
                    remote(host+f'{shell} assemble {i}; ',marker="ASSEMBLY_OK",seconds=120)
                else:
                    put(row["local"],row["target"],row["identity"])
                verified.append(row["target"])
                print(f'{len(verified)}/150 canonical files verified',flush=True)
            remote(host+f'{shell} audit; ',marker="AUDIT_OK",seconds=180)
        except BaseException as exc:
            error = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            with (HERE/"remaining150_execution_receipt_v4.json").open("x", encoding="utf-8") as out:
                json.dump(dict(status="COMPLETE" if error is None else "FAILED_STOP",
                               request=request_id, uploaded=uploaded, verified=verified, error=error,
                               installation_calls=0, elapsed_seconds=time.monotonic()-started),out,indent=2)
                out.write("\n")


if __name__ == "__main__":
    main()
