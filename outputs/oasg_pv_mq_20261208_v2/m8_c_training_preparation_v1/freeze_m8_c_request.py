"""Freeze the first and only M8_C paired training request."""

import json
from pathlib import Path, PurePosixPath
import sys
from tempfile import TemporaryDirectory

import pv_mq_m8_c_train as w

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
T = ROOT / "t8_c_training_preparation_v1"
sys.path.insert(0, str(ROOT / "native_mt210_preparation_v1"))
from freeze_native210_request import frozen, record, remote

T_REQ = "5cee3584394f74a55c20bc3019ee84b5c5c019317a97e938061a46dad8aaae6e"
T_AUDIT = "12317eeddacc66b207437d461c1b9f7634310871ed382ba53f0c64debd59e08c"
AUDIT_NAME = "PV_MQ_T8_C_formal_freeze_audit_v1.json"


def main():
    t = frozen(T/"PV_MQ_T8_C_request_v1.json", T_REQ)
    audit_file = T/"post_training_freeze_audit_v1"/AUDIT_NAME
    a = frozen(audit_file, T_AUDIT)
    p = HERE/"PV_MQ_M8_C_CPU_regression_v1.json"
    cpu = json.loads(p.read_bytes())
    w.need(a["status"] == "T8_C_FORMAL_READONLY_FREEZE_AUDIT_PASS" and a["request_sha256"] == T_REQ
           and a["rng_start"] == t["expected_start_rng"] and a["full_batches_matched"] == 3900
           and a["exposures"] == 31200 and a["dropped"] == 300
           and a["pair_contract_sha256"] == t["controls"]["pair"]["sha256"]
           and a["order_file_sha256"] == t["controls"]["order"]["sha256"]
           and a["common_ledger_sha256"] == t["initial_state"]["common_ledger_sha256"]
           and cpu["status"] == "M8_C_PAIR_CPU_CONTRACT_PASS" and cpu["strict_guarded_mother_replay"]
           and cpu["source_sha256"] == w.digest((HERE/w.ENTRY).read_bytes())
           and cpu["t8_entry_sha256"] == t["payload"]["pv_mq_t8_c_train.py"]["sha256"]
           and cpu["lifecycle_sha256"] == t["lifecycle_source"]["sha256"], "frozen pairing and regression")
    entry_pin = t["payload"]["pv_mq_t8_c_train.py"]
    readiness = remote(f"""
import hashlib,json,os,shutil,socket,subprocess
from pathlib import Path
pins={ [a["shared_m8_initial"], a["t8_initial"], a["t8_final"], entry_pin]!r}
for r in pins:
 p=Path(r['path'])
 assert p.resolve(strict=True)==p and p.stat().st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
targets={[w.STAGE,w.OUTPUT]!r}
assert not any(os.path.lexists(p) for p in targets)
raw=subprocess.check_output(['/usr/bin/nvidia-smi','--query-gpu=uuid,name,driver_version,memory.total,memory.free','--format=csv,noheader,nounits'],text=True)
uuid,name,driver,total,free=[x.strip() for x in raw.strip().split(',')]
mem=Path('/sys/fs/cgroup/memory')
avail=int((mem/'memory.limit_in_bytes').read_text())-int((mem/'memory.usage_in_bytes').read_text())
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),device=dict(uuid=uuid,name=name,driver=driver,total_mib=int(total)),
 free_mib=int(free),host_available_bytes=avail,targets=targets,
 parents={{p:[Path(p).stat().st_dev,shutil.disk_usage(p).free] for p in ('/tmp','/home/jovyan')}},verified_paired_pins=len(pins))))
""")
    w.need(readiness["device"] == t["device"] and readiness["hostname"] == t["hostname"] and readiness["uid"] == t["uid"]
           and {p:r[0] for p,r in readiness["parents"].items()} == t["parent_devices"]
           and min(x[1] for x in readiness["parents"].values()) >= t["limits"]["min_disk_bytes"]
           and readiness["host_available_bytes"] >= t["limits"]["min_host_available_bytes"]
           and readiness["free_mib"] >= t["limits"]["min_gpu_free_mib"], "same-card paired readiness")
    stage = PurePosixPath(w.STAGE)
    q = {k:t[k] for k in ("status","ordered_arms","steps","epochs","batch_size","training_exposures","dropped_positions",
         "automatic_retry","controls","device","hostname","uid","python","parent_devices","p0_worker","p0_request",
         "lifecycle_source","historical_train_request","limits","initial_state","cpu_rng_reference")}
    q.update(schema="PV_MQ_M8_C_NATIVE_3900_ONCE_V1",stage=w.STAGE,output=w.OUTPUT,run_identity=w.IDENTITY,
             payload={name:record(HERE/name,stage/name) for name in (w.ENTRY,w.LAUNCH)},
             t8_c_entry=entry_pin,t8_pair_receipt=record(audit_file,stage/AUDIT_NAME),
             t8_training_request_sha256=T_REQ,m8_initial=a["shared_m8_initial"],
             expected_start_rng=a["rng_start"],expected_start_rng_file_sha256=a["rng_start_file_sha256"],
             cpu_regression=record(p),preparation_readiness=readiness,
             resource_contract=dict(fold_C_combined_cap_s=18000,each_arm_wall_s=7200,
                 prediction_and_resource_cap_s=3600,prior_T8_C_wall_s=a["terminal"]["elapsed_seconds"],
                 existing_same_GPU_window_confirmed=True))
    with TemporaryDirectory(dir=HERE) as folder:
        path=Path(folder).resolve()/w.REQUEST
        copy=dict(q,stage=str(path.parent))
        data=json.dumps(copy,sort_keys=True,allow_nan=False).encode()
        path.write_bytes(data)
        w.need(w.read_request(path,w.digest(data),str(path.parent))==copy,"real request parser")
    path=HERE/w.REQUEST
    blob=(json.dumps(q,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as f:
        f.write(blob)
    result=w.digest(path.read_bytes())
    with (HERE/(w.REQUEST+".sha256")).open("x",encoding="ascii",newline="\n") as f:
        f.write(f"{result}  {w.REQUEST}\n")
    print(json.dumps(dict(request_sha256=result,server_readonly=readiness,controls_reused=len(q["controls"]))))


if __name__ == "__main__":
    main()
