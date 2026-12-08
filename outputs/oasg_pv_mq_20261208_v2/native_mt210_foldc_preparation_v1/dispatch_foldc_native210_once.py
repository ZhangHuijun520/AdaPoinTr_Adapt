"""Recheck installation, then dispatch the authorized Native210 request once."""

import json

import audit_foldc_native210_post_install as audit
import freeze_foldc_native210_request as freeze
import install_foldc_native210_once as install
import pv_mq_foldc_native210_once as worker

AUDIT_SHA = "be12f2c5d05f38278495886a33181f875656dda1ea2fc7fba256f5b607696d93"
REQUEST_SHA = "32a69b5523820ddf0d9afc45225d2200837934d60b4a9c7eb0237bdf0d1a5fc6"
LOG = "/tmp/pv_mq_native210_c_way2lg_v1_launch.log"


def main():
    folder, prefix = install.HERE, install.PREFIX
    mapping = freeze.frozen(folder / (prefix + "install_mapping_v1.json"), install.MAP_SHA)
    receipt = freeze.frozen(folder / (prefix + "independent_post_install_audit_v1.json"), AUDIT_SHA)
    worker.need(mapping["request_sha256"] == receipt["request_sha256"] == REQUEST_SHA
                and receipt["status"] == "INDEPENDENT_READONLY_POST_INSTALL_AUDIT_PASS"
                and receipt["prediction_started"] is False, "launch authorization lineage")
    local = folder / (prefix + "single_launch_receipt_v1.json")
    worker.need(not local.exists(), "existing launch receipt")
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
 proc=subprocess.Popen(['/bin/bash',str(p/'launch_pv_mq_foldc_native210_once.sh'),{REQUEST_SHA!r}],
                       stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
print(json.dumps(dict(pid=proc.pid,log=log,output=out)))
""")
    worker.emit(local, dict(status="SINGLE_LAUNCH_DISPATCHED", attempts_started=1, automatic_retry=False,
                            authorized_forwards=210, optimizer_steps_authorized=0, preflight=preflight,
                            independent_post_install_audit_sha256=AUDIT_SHA, request_sha256=REQUEST_SHA, **started))
    print(json.dumps(started, sort_keys=True))


if __name__ == "__main__":
    main()
