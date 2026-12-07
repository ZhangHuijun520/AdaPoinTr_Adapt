"""Freeze the current-container S0 request without running or transporting it."""
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import tarfile

from s0_assets_v1 import ARCHIVE, MEMBER, MEMBER_SHA, SCOPE
from s0_regression_once_v1 import COUNTS, FILES, GPU, GRADIENTS, HOST, LIMITS, OLD_SHA, OUT, REPLAY, STAGE, TRAIN


HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, obj):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(obj, out, indent=2, allow_nan=False)
        out.write("\n")


def main():
    remote = read(HERE / "remote_readonly_receipt_v1.json")
    assets = read(HERE / "asset_receipt_v1.json")
    verification = read(HERE / "artificial_cpu_receipt_v2.json")
    scope = read(SCOPE)
    assert remote["status"] == "READ_ONLY_READY_NO_CUDA_INITIALIZATION" and remote["gpu_uuid"] == GPU
    assert remote["stage_absent"] and remote["output_absent"] and verification["status"] == assets["status"] == "PASS"
    assert sha(SCOPE) == assets["scope_sha256"] and assets["BR_HO_payload_reads"] == 0
    old = HERE.parent.parent / "bcsp_oasg_20261124_v1/seed2_prediction_v1"
    old_req = old / "OASG_seed2_BA_D_native_execution_request_v1.json"
    old_worker = old / "oasg_native_seed2_ba_d_v1.py"
    assert sha(old_req) == OLD_SHA and sha(old_worker) == read(old_req)["worker"]["sha256"]
    native = ast.parse(old_worker.read_bytes())
    signatures = {n.name: [a.arg for a in n.args.args] for n in native.body if isinstance(n, ast.FunctionDef)}
    assert signatures["prepare_models"] == ["q", "support"] and signatures["identity"] == ["arm"]
    for src in HERE.glob("*.py"):
        compile(src.read_bytes(), str(src), "exec")
    assert set(REPLAY + TRAIN) == set(remote["inputs"]) == set(assets["inputs"])

    def rows(ids, include_target):
        result = {}
        for case_id in ids:
            x = remote["inputs"][case_id]
            y = assets["inputs"][case_id]
            path = PurePosixPath(x["path"])
            assert x["sha256"] == y["file_sha256"] and path.is_absolute() and "\\" not in str(path)
            row = dict(path=str(path), sha256=x["sha256"], partial_sha256=y["partial_sha256"])
            if include_target:
                row["target_sha256"] = y["training_target_sha256"]
            result[case_id] = row
        return result

    work = HERE / "pending_execution_v1"
    work.mkdir()
    history = work / "s0_004_native_A.npz"
    with tarfile.open(ARCHIVE, "r:gz") as tar:
        data = tar.extractfile(MEMBER).read()
    assert hashlib.sha256(data).hexdigest() == MEMBER_SHA
    with history.open("xb") as out:
        out.write(data)
    stage, output = STAGE.as_posix(), OUT.as_posix()
    assert stage.startswith("/tmp/") and output.startswith("/home/jovyan/") and "\\" not in stage + output
    payload = {n: sha(history if n == history.name else HERE / n) for n in FILES}
    request = work / "request.json"
    write(request, {
        "schema": "PV_SCALE_S0_8K_CUDA_ONCE_V1", "launch_status": "PENDING_EXPLICIT_AUTHORIZATION",
        "hostname": HOST, "gpu_uuid": GPU, "stage": stage, "output": output, "automatic_retry": False,
        "limits": LIMITS, "call_budget": COUNTS, "gradient_parameters": GRADIENTS,
        "historical_gpu_uuid": remote["historical_gpu_uuid"], "cross_device_history_replay": True,
        "python_sha256": remote["python_sha256"], "old_worker_sha256": sha(old_worker),
        "original_chamfer_source_sha256": remote["original_chamfer_source_sha256"],
        "replay": rows(REPLAY, False), "training": rows(TRAIN, True), "payload": payload,
        "local_evidence": {n: sha(HERE / n) for n in ("asset_receipt_v1.json", "artificial_cpu_receipt_v2.json",
                                                     "remote_readonly_receipt_v1.json")},
        "contract": {"historical_case": REPLAY[0], "history_source": "frozen D2 A Native",
            "same_device_pair_cases": REPLAY[1:], "num_points": 8192, "batch": 8,
            "amp": False, "tf32": False, "no_weight_or_batchnorm_buffer_updates": True,
            "historical_backend": "torch.cdist on CUDA", "candidate": "blocked bidirectional Euclidean CD",
            "historical_millimetre_metrics_if_nonidentical": "offline audit required",
            "training_order_role": scope["role"], "protected_holdout_payload_reads": 0}
    })
    saved = read(request)
    assert saved["stage"] == "/tmp/pv_scale_s0_8k_nv0dr7_v1"
    assert saved["output"] == "/home/jovyan/pv_scale_s0_8k_v1"
    assert len(saved["payload"]) == 6 and set(saved["replay"]) == set(REPLAY) and set(saved["training"]) == set(TRAIN)
    print(json.dumps(dict(status="PENDING_EXPLICIT_AUTHORIZATION", request_sha256=sha(request),
                          staged_payload_count=len(payload), matrix=COUNTS)))


if __name__ == "__main__":
    main()
