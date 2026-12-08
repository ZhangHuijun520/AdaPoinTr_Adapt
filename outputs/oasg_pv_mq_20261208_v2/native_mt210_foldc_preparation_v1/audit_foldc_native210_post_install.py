"""Independently audit the installed Native210 files and run read-only preflight."""

import json

import freeze_foldc_native210_request as freeze
import install_foldc_native210_once as install
import pv_mq_foldc_native210_once as worker

IMMEDIATE_SHA = "2fe299f3847d5cb9fff595af44b2770c96c8b15b37dc9c68f7888284e51c2f94"


def audit(mapping):
    stage, = mapping["create_directories"]
    result = freeze.remote(f"""
import hashlib,json,os,socket,stat
from pathlib import Path
s=Path({stage!r})
o=Path({mapping['output_must_be_absent_and_is_created_only_by_worker']!r})
uid=os.getuid()
assert s.resolve(strict=True)==s and o.parent.resolve(strict=True)==o.parent
d=s.lstat()
assert stat.S_ISDIR(d.st_mode) and stat.S_IMODE(d.st_mode)==0o700 and d.st_uid==uid
names={list(row["member"] for row in mapping["members"])!r}
assert set(os.listdir(s))==set(names)
res=[]
for name in names:
 p=s/name
 t=p.lstat()
 assert stat.S_ISREG(t.st_mode) and t.st_uid==uid and t.st_nlink==1 and t.st_size<65536
 data=p.read_bytes()
 res.append(dict(member=name,destination=str(p),bytes=len(data),mode=oct(stat.S_IMODE(t.st_mode)),sha256=hashlib.sha256(data).hexdigest()))
print(json.dumps(dict(hostname=socket.gethostname(),uid=uid,directory=str(s),directory_mode=oct(stat.S_IMODE(d.st_mode)),members=res,output_absent=not os.path.lexists(o),parent_devices={{str(p):p.stat().st_dev for p in (s.parent,o.parent)}})))
""")
    for key in ("hostname", "uid", "parent_devices", "members"):
        worker.need(result[key] == mapping[key], f"independent readback: {key}")
    worker.need(result["output_absent"] and result["directory"] == stage
                and result["directory_mode"] == mapping["install_directory_mode"], "stage/output state")
    return result


def preflight(mapping):
    stage, = mapping["create_directories"]
    req = stage + "/" + worker.REQUEST
    script = stage + "/pv_mq_foldc_native210_once.py"
    result = freeze.remote(f"""
import subprocess
args={ [mapping["reused_asset_pins"]["python"]["path"], "-I", "-S", "-B", "-u", script, req, mapping["request_sha256"], "--preflight-only"]!r}
subprocess.run(args,check=True,timeout=35)
""")
    gpu = result["gpu"]
    worker.need(all(gpu[k] == value for k, value in mapping["device"].items())
                and gpu["free_mib"] >= mapping["minimum_gpu_free_mib"]
                and result["host_available_bytes"] >= mapping["minimum_host_available_bytes"]
                and result["input_count"] == mapping["reused_development_point_files"]
                and result["dependency_count"] == mapping["reused_native_dependency_rows"],
                "installed read-only preflight evidence")
    return result


def main():
    folder, prefix = install.HERE, install.PREFIX
    mapping = freeze.frozen(folder / (prefix + "install_mapping_v1.json"), install.MAP_SHA)
    immediate = freeze.frozen(folder / (prefix + "install_immediate_readback_v1.json"), IMMEDIATE_SHA)
    worker.need(immediate["request_sha256"] == mapping["request_sha256"]
                and immediate["mapping_sha256"] == install.MAP_SHA, "immediate receipt lineage")
    observed = audit(mapping)
    checks = preflight(mapping)
    after = audit(mapping)
    worker.need(after == observed, "post-preflight file or destination drift")
    receipt = folder / (prefix + "independent_post_install_audit_v1.json")
    worker.emit(receipt, dict(status="INDEPENDENT_READONLY_POST_INSTALL_AUDIT_PASS",
                              request_sha256=mapping["request_sha256"], mapping_sha256=install.MAP_SHA,
                              installation_immediate_receipt_sha256=IMMEDIATE_SHA, independent_readback=after,
                              production_preflight_only=checks, remote_writes=0, forward_calls=0,
                              prediction_started=False))
    print(json.dumps(dict(receipt_sha256=worker.file_hash(receipt), request_sha256=mapping["request_sha256"],
                          input_count=checks["input_count"], files=len(after["members"]))))


if __name__ == "__main__":
    main()
