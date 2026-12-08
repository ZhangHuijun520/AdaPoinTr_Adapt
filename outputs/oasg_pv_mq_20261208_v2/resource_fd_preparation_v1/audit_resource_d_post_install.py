"""Independently recompute the installed resource payload hashes and readiness."""

import json

from freeze_resource_d_request import native
import install_resource_d_once as install
import pv_mq_resource_d_once as worker

INSTALL_SHA = "1c0920c836d7446c515603085a84838aae996a208e5a0199308c23d50902e957"


def inventory(mapping):
    stage, = mapping["create_directories"]
    result = native.remote(f"""
import hashlib,json,os,socket,stat
from pathlib import Path
s=Path({stage!r})
o=Path({mapping['output_must_be_absent_and_is_created_only_by_worker']!r})
uid=os.getuid()
d=s.lstat()
assert s.resolve(strict=True)==s and o.parent.resolve(strict=True)==o.parent
assert stat.S_ISDIR(d.st_mode) and stat.S_IMODE(d.st_mode)==0o700 and d.st_uid==uid
names={ [r["member"] for r in mapping["members"]]!r}
assert set(os.listdir(s))==set(names)
rows=[]
for n in names:
 p=s/n
 st=p.lstat()
 assert stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and 0<st.st_size<65536
 b=p.read_bytes()
 rows.append(dict(member=n,destination=str(p),bytes=len(b),mode=oct(stat.S_IMODE(st.st_mode)),sha256=hashlib.sha256(b).hexdigest()))
print(json.dumps(dict(hostname=socket.gethostname(),uid=uid,directory=str(s),directory_mode=oct(stat.S_IMODE(d.st_mode)),
 members=rows,output_absent=not os.path.lexists(o),parent_devices={{str(p):p.stat().st_dev for p in (s.parent,o.parent)}})))
""")
    worker.need(all(result[k] == mapping[k] for k in ("hostname", "uid", "members", "parent_devices"))
                and result["directory"] == stage and result["directory_mode"] == mapping["install_directory_mode"]
                and result["output_absent"], "independent server inventory")
    return result


def preflight(mapping):
    stage, = mapping["create_directories"]
    args = [mapping["reused_asset_pins"]["python"]["path"], "-I", "-S", "-B", "-u",
            stage + "/" + worker.ENTRY, stage + "/" + worker.REQUEST, mapping["request_sha256"], "--preflight-only"]
    evidence = native.remote(f"import subprocess\nsubprocess.run({args!r},check=True,timeout=35)")
    worker.need(all(evidence["gpu"][k] == v for k, v in mapping["device"].items())
                and evidence["gpu"]["free_mib"] >= mapping["minimum_gpu_free_mib"]
                and evidence["host_available_bytes"] >= mapping["minimum_host_available_bytes"],
                "running environment")
    return evidence


def main():
    prefix, folder = install.PREFIX, install.HERE
    mapping = native.frozen(folder / (prefix + "install_mapping_v1.json"), install.MAP_SHA)
    immediate = native.frozen(folder / (prefix + "install_immediate_readback_v1.json"), INSTALL_SHA)
    worker.need(immediate["mapping_sha256"] == install.MAP_SHA
                and immediate["request_sha256"] == mapping["request_sha256"] and immediate["measurement_started"] is False,
                "installation evidence lineage")
    before = inventory(mapping)
    checks = preflight(mapping)
    after = inventory(mapping)
    worker.need(before == after and checks["reused_assets"] == immediate["reused_assets"] == 72, "stable preflight")
    path = folder / (prefix + "independent_post_install_audit_v1.json")
    worker.emit(path, dict(status="INDEPENDENT_READONLY_POST_INSTALL_AUDIT_PASS", mapping_sha256=install.MAP_SHA,
                           immediate_receipt_sha256=INSTALL_SHA, request_sha256=mapping["request_sha256"],
                           independent_readback=after, production_preflight_only=checks, remote_writes=0, forward_calls=0,
                           optimizer_steps=0, measurement_started=False))
    print(json.dumps(dict(receipt_sha256=worker.sha(path.read_bytes()), files=len(after["members"]), **checks)))


if __name__ == "__main__":
    main()
