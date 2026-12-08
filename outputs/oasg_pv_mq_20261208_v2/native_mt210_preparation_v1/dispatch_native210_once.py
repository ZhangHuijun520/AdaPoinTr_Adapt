"""Recheck installation, then dispatch the authorized Native210 request once."""

import json

import audit_native210_post_install as audit
import freeze_native210_request as freeze
import install_native210_once as install
import pv_mq_native210_once as worker

AUDIT_SHA = "b645c928da718e0fbe5a37c1513cff78e0f076eb341e39ca7f64246348d6868a"
REQUEST_SHA = "b81a40523b921e60f2680e6673c9afc32536c03643e4bab650089dd66a2b12f6"
LOG = "/tmp/pv_mq_native210_way2lg_v1_launch.log"


def main():
    folder, prefix = install.HERE, install.PREFIX
    mapping = freeze.frozen(folder / (prefix + "install_mapping_v1.json"), install.MAP_SHA)
    receipt = freeze.frozen(folder / (prefix + "independent_post_install_audit_v1.json"), AUDIT_SHA)
    worker.need(mapping["request_sha256"] == receipt["request_sha256"] == REQUEST_SHA
                and receipt["status"] == "INDEPENDENT_READONLY_POST_INSTALL_AUDIT_PASS"
                and receipt["prediction_started"] is False, "launch authorization lineage")
    installed = audit.audit(mapping)
    preflight = audit.preflight(mapping)
    started = freeze.remote(f"""
import hashlib,json,os,socket,stat,subprocess
from pathlib import Path
p=Path({installed['directory']!r})
pins={ [(r["member"], r["sha256"], r["mode"]) for r in mapping["members"]]!r}
assert socket.gethostname()=={mapping['hostname']!r} and os.getuid()=={mapping['uid']}
assert set(os.listdir(p))=={{e[0] for e in pins}} and p.resolve(strict=True)==p
for name,sha,mode in pins:
 f=p/name
 assert f.is_file() and f.resolve(strict=True)==f and oct(stat.S_IMODE(f.stat().st_mode))==mode
 assert hashlib.sha256(f.read_bytes()).hexdigest()==sha
out={mapping['output_must_be_absent_and_is_created_only_by_worker']!r}
log={LOG!r}
assert not os.path.lexists(out)
fd=os.open(log,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'wb') as stream:
 proc=subprocess.Popen(['/bin/bash',str(p/'launch_pv_mq_native210_once.sh'),{REQUEST_SHA!r}],
                       stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
print(json.dumps(dict(pid=proc.pid,log=log,output=out)))
""")
    local = folder / (prefix + "single_launch_receipt_v1.json")
    worker.emit(local, dict(status="SINGLE_LAUNCH_DISPATCHED", attempts_started=1, automatic_retry=False,
                            authorized_forwards=210, optimizer_steps_authorized=0, preflight=preflight,
                            independent_post_install_audit_sha256=AUDIT_SHA, request_sha256=REQUEST_SHA, **started))
    print(json.dumps(started, sort_keys=True))


if __name__ == "__main__":
    main()
