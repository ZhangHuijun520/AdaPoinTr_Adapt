"""Freeze the request from local preparation and current read-only remote evidence."""
import json
from pathlib import Path
from types import SimpleNamespace

import pv_mq_p0_once as worker
from verify_pv_mq_p0_cpu import HERE, S0, inputs, record


def main():
    pins, native, batch = inputs()
    ready_path = HERE / "PV_MQ_P0_CUDA_way2lg_readonly_v1.json"
    ready = json.loads(ready_path.read_bytes())
    cpu_path = HERE / "PV_MQ_P0_CUDA_CPU_rehearsal_v2.json"
    cpu = json.loads(cpu_path.read_bytes())
    worker.need(cpu["status"] == "PRODUCTION_GLUE_CPU_PASS"
                and cpu["entry_sha256"] == record(HERE / "pv_mq_p0_once.py")["sha256"]
                and cpu["ordered_cases"] == ready["ordered_training_ids"]
                and pins["D/train_request"]["sha256"] == ready["training_request_sha256"]
                and ready["both_targets_absent"] and not ready["asset_errors"], "preparation evidence")
    stage = Path(ready["stage"]).as_posix().replace("\\", "/")
    payload = {name: dict(record(HERE / name), path=ready["stage"] + "/" + name) for name in
               ("pv_mq_p0_once.py", "attention_8k.py", "launch_pv_mq_p0_once.sh")}
    worker.need(payload["attention_8k.py"]["sha256"] == pins["T_adapter"]["sha256"], "T8 transport binding")
    worker.need(ready["stage"] == stage, "stage path spelling")
    batch.update(order=native["order"], point_manifest=native["point_manifest"], data_root=native["data_root"])
    for row in batch["cases"]:
        row["path"] = f'{batch["data_root"]}/points/{row["case_id"]}_8192.npz'
    historical = S0 / "formal_freeze_audit_v1/S0_formal_readonly_audit_receipt_v1.json"
    result = dict(schema="PV_MQ_P0_CUDA_ZERO_UPDATE_V1", status="PENDING_EXPLICIT_AUTHORIZATION",
                  hostname=ready["hostname"], uid=ready["uid"], device=ready["device"],
                  python=ready["python"], parent_devices=ready["parent_devices"],
                  stage=ready["stage"], output=ready["output"], fold="D", arms=["M8", "T8"],
                  main_seed=worker.SEED, t8_seed=2026120502, counts=worker.COUNTS, automatic_retry=False,
                  limits=dict(wall_s=1190, min_gpu_free_mib=20480, min_disk_bytes=8 * 2**30,
                              min_host_available_bytes=12 * 2**30, max_rss_bytes=8 * 2**30,
                              peak_reserved_bytes=20 * 2**30, max_output_bytes=128 * 2**20),
                  historical_train_request=dict(pins["D/train_request"], path=native["controls"]["request"]),
                  batch=batch, payload=payload, remote_readonly_receipt=record(ready_path)["sha256"],
                  cpu_rehearsal_receipt=record(cpu_path)["sha256"],
                  historical_8k_audit=record(historical)["sha256"],
                  comparison_scope="Original OASG directional Chamfer via torch.cdist, one native fixed batch per arm",
                  production_training_allowed=False, deployment_allowed=False)
    path = HERE / "PV_MQ_P0_CUDA_request_v1.json"
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(worker.digest(path.read_bytes()))


if __name__ == "__main__":
    main()
