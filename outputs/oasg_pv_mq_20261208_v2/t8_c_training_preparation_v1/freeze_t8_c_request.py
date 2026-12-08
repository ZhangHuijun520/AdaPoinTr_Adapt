"""Bind Fold C's first training request to passing CPU and read-only receipts."""

from collections import Counter
import json
from pathlib import Path, PurePosixPath
import sys
from tempfile import TemporaryDirectory

import pv_mq_t8_c_train as c

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PAIR = ROOT / "foldc_pair_contract_v1"
sys.path.insert(0, str(ROOT / "native_mt210_preparation_v1"))
from freeze_native210_request import frozen, record, remote

C_PAIR_SHA = "fa527d4a08fcac809eb7329fbafc0e274e70189081a4cab230382bd6a7c2ce28"
C_READY_SHA = "a4682404cfaae9604598f2526880ac90836b9135ac29d1b0b3c71833673aed54"
D_REQ_SHA = "f21989ee11888b9d3c60e21f44533e7d5615d849e2e187f4226b57ec432d12f7"
D_RNG_SHA = "a8e641bc32bdb6344f4ba57248698f25cb32c010ff688832efb60d6a9a1e3252"


def main():
    pair = frozen(PAIR / "PV_MQ_FOLDC_pair_contract_v1.json", C_PAIR_SHA)
    ready = frozen(PAIR / "PV_MQ_FOLDC_way2lg_readiness_v1.json", C_READY_SHA)
    d_dir = ROOT / "t8_d_training_preparation_v1"
    d_request = frozen(d_dir / "PV_MQ_T8_D_request_v1.json", D_REQ_SHA)
    rng = frozen(d_dir / "post_training_freeze_audit_v1/training_start_rng.json", D_RNG_SHA)
    cpu_path = HERE / "PV_MQ_T8_C_CPU_regression_v1.json"
    actual_path = HERE / "PV_MQ_T8_C_native_CPU_initialization_readonly_v1.json"
    cpu, actual = (json.loads(p.read_bytes()) for p in (cpu_path, actual_path))
    d_source = "pv_mq_t8_d_train.py"
    lifecycle = record(d_dir / d_source, PurePosixPath(d_request["stage"]) / d_source)
    c.need(lifecycle == d_request["payload"][d_source] and lifecycle["sha256"] == cpu["lifecycle_sha256"]
           and cpu["entry_sha256"] == c.digest((HERE / c.ENTRY).read_bytes())
           and cpu["status"] == "T8_C_CPU_CONTRACT_PASS" and cpu["strict_M8_checkpoint_readback"]
           and cpu["actual_file_guard_tested"] and cpu["rng_CPU_matches"]
           and actual["status"] == "NATIVE_CPU_CONSTRUCTION_VERIFIED" and actual["new_forward"] == actual["updates"] == 0
           and actual["readiness_sha256"] == C_READY_SHA and ready["pair_contract_sha256"] == C_PAIR_SHA
           and ready["training_rows_verified"] == 315 and ready["development_rows_verified"] == 105,
           "CPU, installation and pair lineage")
    cpu_rng = pair["planned_paired_start_rng"]["cpu_reference"]
    c.need(all(rng[k] == v for k, v in cpu_rng.items()), "same starting RNG seed")
    stage = PurePosixPath(c.STAGE)
    paths = dict(pair=PAIR / "PV_MQ_FOLDC_pair_contract_v1.json", readonly=PAIR / "PV_MQ_FOLDC_way2lg_readiness_v1.json")
    for name in ("rows", "order", "exposure", "role"):
        row = pair["rows"][name]
        frozen(PAIR / row["path"], row["sha256"])
        paths[name] = PAIR / row["path"]
    limits = dict(wall_s=7200, min_disk_bytes=8 * 2**30,
                  min_gpu_free_mib=d_request["limits"]["min_gpu_free_mib"],
                  min_host_available_bytes=d_request["limits"]["min_host_available_bytes"],
                  peak_reserved_bytes=d_request["limits"]["peak_reserved_bytes"],
                  max_rss_bytes=d_request["limits"]["max_rss_bytes"])
    remote_ready = remote(f"""
import hashlib,json,os,shutil,socket,subprocess
from pathlib import Path
pin={lifecycle!r}
p=Path(pin['path'])
assert p.resolve(strict=True)==p and p.stat().st_size==pin['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==pin['sha256']
paths={[c.STAGE, c.OUTPUT, '/tmp/pv_mq_m8_c_way2lg_v1', '/home/jovyan/pv_mq_m8_c_way2lg_v1']!r}
assert not any(os.path.lexists(x) for x in paths)
gpu=subprocess.check_output(['/usr/bin/nvidia-smi','--query-gpu=uuid,name,driver_version,memory.total,memory.free','--format=csv,noheader,nounits'],text=True).strip().split(',')
uuid,name,driver,total,free=[x.strip() for x in gpu]
mem=Path('/sys/fs/cgroup/memory')
available=int((mem/'memory.limit_in_bytes').read_text())-int((mem/'memory.usage_in_bytes').read_text())
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),gpu=dict(uuid=uuid,name=name,driver=driver,total_mib=int(total)),
 free_mib=int(free),targets_absent=paths,parents={{x:[Path(x).stat().st_dev,shutil.disk_usage(x).free] for x in ('/tmp','/home/jovyan')}},
 host_available_bytes=available,lifecycle_sha256=pin['sha256'])))
""")
    c.need(remote_ready["hostname"] == d_request["hostname"] and remote_ready["uid"] == d_request["uid"]
           and remote_ready["gpu"] == d_request["device"]
           and {k: v[0] for k, v in remote_ready["parents"].items()} == d_request["parent_devices"]
           and min(v[1] for v in remote_ready["parents"].values()) >= limits["min_disk_bytes"]
           and remote_ready["free_mib"] >= limits["min_gpu_free_mib"]
           and remote_ready["host_available_bytes"] >= limits["min_host_available_bytes"], "T8_C current readiness")
    q = dict(schema="PV_MQ_T8_C_FC_NATIVE_3900_ONCE_V1", status="PENDING_EXPLICIT_AUTHORIZATION",
             stage=c.STAGE, output=c.OUTPUT, run_identity=c.IDENTITY, ordered_arms=pair["arms_in_execution_order"],
             steps=3900, epochs=100, batch_size=8, training_exposures=31200, dropped_positions=300, automatic_retry=False,
             controls={name: record(path, stage / path.name) for name, path in paths.items()},
             payload={name: record(HERE / name, stage / name) for name in (c.ENTRY, c.LAUNCH)},
             **{k: d_request[k] for k in ("device", "hostname", "uid", "python", "parent_devices", "p0_worker", "p0_request")},
             lifecycle_source=lifecycle, historical_train_request=ready["server"]["historical_request"], limits=limits,
             initial_state=dict(construction=actual["construction"], common_ledger_sha256=actual["common"],
                                expected_per_arm_sha256=actual["state"]),
             first_step_rng_source_sha256=D_RNG_SHA, cpu_rng_reference=cpu_rng, expected_start_rng=rng,
             first_step_rng_requires_live_equality=True,
             mother_policy=dict(save_before_replacement=True, run_identity=c.MOTHER,
                                path=c.OUTPUT + "/shared_m8_initial.pth", use_only_after_T8_C_freeze_audit=True),
             cpu_evidence=dict(guarded_fixture=record(cpu_path), native_real_CPU=record(actual_path)),
             resource_contract=dict(fold_C_combined_cap_s=18000, each_arm_wall_s=7200,
                 prediction_and_resource_cap_s=3600, booking_status="PENDING_USER_CONFIRMATION_BEFORE_EXECUTION",
                 live_readiness=remote_ready))
    order = frozen(paths["order"], pair["rows"]["order"]["sha256"])
    exposures = frozen(paths["exposure"], pair["rows"]["exposure"]["sha256"])["per_arm"]
    flat = Counter(cid for epoch in order["epochs"] for batch in epoch["batches"] for cid in batch)
    c.need(dict(flat) == exposures["by_case"] and sum(flat.values()) == q["training_exposures"],
           "independent case exposure recount")
    with TemporaryDirectory(dir=HERE) as folder:
        path = Path(folder).resolve() / c.REQUEST
        mutable = dict(q, stage=str(path.parent))
        blob = (json.dumps(mutable, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
        path.write_bytes(blob)
        c.need(c.read_request(path, c.digest(blob), str(path.parent)) == mutable, "request schema through real loader")
    path = HERE / c.REQUEST
    blob = (json.dumps(q, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with path.open("xb") as out:
        out.write(blob)
    c.need(path.read_bytes() == blob, "request readback")
    digest = c.digest(blob)
    with (HERE / (c.REQUEST + ".sha256")).open("x", encoding="ascii", newline="\n") as out:
        out.write(f"{digest}  {c.REQUEST}\n")
    print(json.dumps(dict(request_sha256=digest, remote_readonly=remote_ready,
                          controls=len(q["controls"]), payload=len(q["payload"]))))


if __name__ == "__main__":
    main()
