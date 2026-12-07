"""Freeze a portable authorization request and the minimal no-overwrite transport."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import tarfile

from run_attribution_once_v1 import COUNTS, LIMITS, PREV_SHA, COMPLETION_SHA, OUT, STAGE

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def main():
    base = HERE.parent
    req = base / "pending_execution_v1/request.json"
    receipt = base / "formal_freeze_audit_v1/completion.json"
    audit = base / "formal_freeze_audit_v1/S0_formal_readonly_audit_receipt_v1.json"
    cpu = HERE / "cpu_contract_receipt_v1.json"
    assert sha(req) == PREV_SHA and sha(receipt) == COMPLETION_SHA
    assert json.loads(cpu.read_bytes())["status"] == "PASS"
    assert json.loads(audit.read_bytes())["gradient_root_cause"] == "UNRESOLVED"
    previous = json.loads(req.read_bytes())
    stage, output = STAGE.as_posix(), OUT.as_posix()
    assert stage == "/tmp/pv_scale_s0_grad_attr_nv0dr7_v1" and output == "/home/jovyan/pv_scale_s0_grad_attr_v1"
    paths = {name: HERE / name for name in ("run_attribution_once_v1.py", "attribution_math_v1.py",
                                          "launch_attribution_v1.sh")}
    for name, path in paths.items():
        if name.endswith(".py"):
            compile(path.read_bytes(), str(path), "exec")
    delivery = HERE / "transport_v1"
    delivery.mkdir()
    request = delivery / "request.json"
    write(request, dict(schema="PV_SCALE_S0_GRAD_ATTR_ONCE_V1", status="PENDING_EXPLICIT_AUTHORIZATION",
                        hostname=previous["hostname"], gpu_uuid=previous["gpu_uuid"], gpu_driver="570.190",
                        stage=stage, output=output, previous_request_sha256=PREV_SHA,
                        previous_completion_sha256=COMPLETION_SHA, counts=COUNTS, limits=LIMITS, automatic_retry=False,
                        payload={name: sha(p) for name, p in paths.items()},
                        evidence={cpu.name: sha(cpu), audit.name: sha(audit)},
                        training_case_order=list(previous["training"]),
                        comparison=["old_cdist", "direct_norm_fixed_historical_index", "direct_norm_candidate_index"],
                        scientific_status="AT_RISK_GRADIENT_EQUIVALENCE_NOT_REOPENED"))
    paths["request.json"] = request
    archive = delivery / "PV_SCALE_S0_grad_attr_nv0dr7_transport_v1.tar.gz"
    with tarfile.open(archive, "x:gz") as tar:
        for name, path in paths.items():
            tar.add(path, arcname=name)
    with tarfile.open(archive, "r:gz") as tar:
        assert tar.getnames() == list(paths)
        for member in tar:
            assert member.isfile() and hashlib.sha256(tar.extractfile(member).read()).hexdigest() == sha(paths[member.name])
    write(delivery / "transport_mapping.json", dict(
        hostname=previous["hostname"], request_sha256=sha(request), upload_source="/home/jovyan/" + archive.name,
        archive_sha256=sha(archive), archive_bytes=archive.stat().st_size, create_directories=[stage],
        overwrite=False, members=[dict(member=name, destination=str(PurePosixPath(stage) / name),
                                      bytes=p.stat().st_size, sha256=sha(p)) for name, p in paths.items()]))
    print(json.dumps(dict(request_sha256=sha(request), archive_sha256=sha(archive), members=len(paths))))


if __name__ == "__main__":
    main()
