"""Start the authorized T8_C training exactly once after rechecking startup."""

import json

import audit_t8_c_post_install as audit
from freeze_t8_c_request import remote, frozen
from install_t8_c_once import HERE, MAP_SHA, PREFIX
import pv_mq_t8_c_train as worker

AUDIT_SHA = "e0d3c3d630203deb983e04e83488f7ef2bf02e5177c909ef8c62f1ea81708c8c"
REQUEST_SHA = "5cee3584394f74a55c20bc3019ee84b5c5c019317a97e938061a46dad8aaae6e"
LOG = "/tmp/pv_mq_t8_c_way2lg_v1_launch.log"


def write_new(path, data):
    with path.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(data, stream, sort_keys=True, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def main():
    mapping = frozen(HERE / (PREFIX + "install_mapping_v1.json"), MAP_SHA)
    installed = frozen(HERE / (PREFIX + "independent_post_install_audit_v1.json"), AUDIT_SHA)
    request = frozen(HERE.parent / worker.REQUEST, REQUEST_SHA)
    worker.need(mapping["request_sha256"] == installed["request_sha256"] == REQUEST_SHA
                and request["run_identity"] == worker.IDENTITY
                and installed["status"] == "INDEPENDENT_READONLY_POST_INSTALL_AUDIT_PASS"
                and installed["training_started"] is False, "request and installation lineage")
    launch = HERE / (PREFIX + "single_launch_receipt_v1.json")
    authorization = HERE / (PREFIX + "execution_authorization_v1.json")
    worker.need(not launch.exists() and not authorization.exists(), "existing execution control")
    observed = audit.inventory(mapping)
    check = audit.preflight(mapping)
    worker.need(observed == installed["independent_readback"]
                and check["training_input_count"] == 315 and check["dependency_rows"] == 52, "startup readiness")
    write_new(authorization, dict(request_sha256=REQUEST_SHA, post_install_audit_sha256=AUDIT_SHA,
                                 same_GPU_window_user_confirmed=True, gpu_uuid=request["device"]["uuid"],
                                 planned_fold_C_combined_window_seconds=18000, authorized_steps=3900,
                                 single_attempt=True, automatic_retry=False))
    started = remote(f"""
import hashlib,json,os,socket,stat,subprocess
from pathlib import Path
s=Path({observed['directory']!r})
o=Path({request['output']!r})
pins={[(r['member'],r['sha256'],r['mode']) for r in mapping['members']]!r}
assert socket.gethostname()=={mapping['hostname']!r} and os.getuid()=={mapping['uid']}
assert s.resolve(strict=True)==s and set(os.listdir(s))=={{r[0] for r in pins}}
for name,sha,mode in pins:
 f=s/name;t=f.lstat()
 assert stat.S_ISREG(t.st_mode) and t.st_uid==os.getuid() and oct(stat.S_IMODE(t.st_mode))==mode
 assert hashlib.sha256(f.read_bytes()).hexdigest()==sha
assert not os.path.lexists(o)
log={LOG!r}
fd=os.open(log,os.O_CREAT|os.O_WRONLY|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'wb') as stream:
 p=subprocess.Popen(['/bin/bash',str(s/{worker.LAUNCH!r}),{REQUEST_SHA!r}],stdin=subprocess.DEVNULL,
  stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
print(json.dumps(dict(pid=p.pid,output=str(o),log=log)))
""")
    write_new(launch, dict(status="SINGLE_T8_C_LAUNCH_DISPATCHED", request_sha256=REQUEST_SHA,
                           post_install_audit_sha256=AUDIT_SHA, startup_preflight=check,
                           authorization_sha256=worker.digest(authorization.read_bytes()), attempts_started=1,
                           automatic_retry=False, authorized_steps=3900, **started))
    print(json.dumps(started))


if __name__ == "__main__":
    main()
