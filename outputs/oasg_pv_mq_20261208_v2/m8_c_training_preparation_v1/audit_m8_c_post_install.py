"""Independently audit M8_C installation before authorizing training."""

import json

from freeze_m8_c_request import remote, frozen
from install_m8_c_once import HERE, PREFIX, MAP_SHA
import pv_mq_m8_c_train as worker

IMMEDIATE_SHA = "f718bf48c25d9f75a388a26dd5efe0932f22d529ba1d269d337fe98ffa7020b8"


def inventory(mapping):
    stage, = mapping["create_directories"]
    answer = remote(f"""
import hashlib,json,os,socket,stat
from pathlib import Path
s=Path({stage!r})
o=Path({mapping['output_must_be_absent_and_is_created_only_by_worker']!r})
uid=os.getuid()
d=s.lstat()
assert s.resolve(strict=True)==s and o.parent.resolve(strict=True)==o.parent
assert stat.S_ISDIR(d.st_mode) and stat.S_IMODE(d.st_mode)==0o700 and d.st_uid==uid
names={ [r['member'] for r in mapping['members']]!r}
assert set(os.listdir(s))==set(names)
rows=[]
for n in names:
 p=s/n
 t=p.lstat()
 assert stat.S_ISREG(t.st_mode) and t.st_uid==uid and t.st_nlink==1 and 0<t.st_size<=65536
 b=p.read_bytes()
 rows.append(dict(member=n,destination=str(p),mode=oct(stat.S_IMODE(t.st_mode)),bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
print(json.dumps(dict(hostname=socket.gethostname(),uid=uid,directory=str(s),directory_mode=oct(stat.S_IMODE(d.st_mode)),
 members=rows,output_absent=not os.path.lexists(o),parent_devices={{str(p):p.stat().st_dev for p in (s.parent,o.parent)}})))
""")
    worker.need(all(answer[k] == mapping[k] for k in ("hostname", "uid", "parent_devices", "members"))
                and answer["directory"] == stage and answer["directory_mode"] == mapping["install_directory_mode"]
                and answer["output_absent"], "installed inventory and output")
    return answer


def preflight(mapping):
    stage, = mapping["create_directories"]
    args = [mapping["reused_asset_pins"]["python"]["path"], "-I", "-S", "-B", "-u",
            stage + "/" + worker.ENTRY, stage + "/" + worker.REQUEST, mapping["request_sha256"], "--preflight-only"]
    evidence = remote(f"import subprocess\nsubprocess.run({args!r},check=True,timeout=35)")
    worker.need(all(evidence["gpu"][k] == v for k, v in mapping["device"].items())
                and evidence["gpu"]["free_mib"] >= mapping["minimum_gpu_free_mib"]
                and evidence["host_available_bytes"] >= mapping["minimum_host_available_bytes"]
                and evidence["training_input_count"] == mapping["reused_training_point_files"], "production read-only scope")
    return evidence


def main():
    mapping = frozen(HERE / (PREFIX + "install_mapping_v1.json"), MAP_SHA)
    instant = frozen(HERE / (PREFIX + "install_immediate_readback_v1.json"), IMMEDIATE_SHA)
    worker.need(instant["mapping_sha256"] == MAP_SHA and instant["request_sha256"] == mapping["request_sha256"]
                and instant["training_started"] is False, "install receipt binding")
    before = inventory(mapping)
    checks = preflight(mapping)
    after = inventory(mapping)
    worker.need(before == after and checks["dependency_rows"] == instant["dependency_rows"] == 52
                and len(after["members"]) == 4 and len(mapping["reused_control_pins"]) == 6,
                "unchanged inventory after preflight")
    receipt = HERE / (PREFIX + "independent_post_install_audit_v1.json")
    data = dict(status="INDEPENDENT_READONLY_POST_INSTALL_AUDIT_PASS", mapping_sha256=MAP_SHA,
                immediate_receipt_sha256=IMMEDIATE_SHA, request_sha256=mapping["request_sha256"],
                independent_readback=after, production_preflight_only=checks,
                verified_shared_mother_sha256=mapping["reused_asset_pins"]["m8_initial"]["sha256"],
                remote_writes=0, forward_calls=0, optimizer_steps=0, training_started=False)
    with receipt.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(data, stream, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(json.dumps(dict(receipt_sha256=worker.digest(receipt.read_bytes()), files=len(after["members"]),
                          request_sha256=mapping["request_sha256"], **checks)))


if __name__ == "__main__":
    main()
