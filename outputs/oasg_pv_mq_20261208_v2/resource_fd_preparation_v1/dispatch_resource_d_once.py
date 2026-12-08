"""Preflight and start the explicitly authorized resource request once."""

import json

import audit_resource_d_post_install as audit
from freeze_resource_d_request import native
import install_resource_d_once as install
import pv_mq_resource_d_once as worker

AUDIT_SHA = "5982cd6b833dfe00a6cbbc4cfe7470c1d1605f7c8b539be72b0331615d152d0b"
REQUEST_SHA = "4c52fbdf73e21f1f537cf9a160e57e6ed3f63a45e4ac18eb5c112e13e18ec045"
LOG = "/tmp/pv_mq_resource_d_way2lg_v1_launch.log"


def main():
    folder, prefix = install.HERE, install.PREFIX
    dest = folder / (prefix + "single_launch_receipt_v1.json")
    worker.need(not dest.exists(), "local launch receipt already exists")
    mapping = native.frozen(folder / (prefix + "install_mapping_v1.json"), install.MAP_SHA)
    installed = native.frozen(folder / (prefix + "independent_post_install_audit_v1.json"), AUDIT_SHA)
    worker.need(mapping["request_sha256"] == installed["request_sha256"] == REQUEST_SHA
                and installed["status"] == "INDEPENDENT_READONLY_POST_INSTALL_AUDIT_PASS"
                and installed["measurement_started"] is False, "execution evidence chain")
    inventory = audit.inventory(mapping)
    check = audit.preflight(mapping)
    worker.need(inventory == installed["independent_readback"] and check["reused_assets"] == 72,
                "startup binding")
    started = native.remote(f"""
import hashlib,json,os,socket,stat,subprocess
from pathlib import Path
s=Path({inventory['directory']!r})
o=Path({mapping['output_must_be_absent_and_is_created_only_by_worker']!r})
pins={ [(r['member'],r['sha256'],r['mode']) for r in mapping['members']]!r}
assert socket.gethostname()=={mapping['hostname']!r} and os.getuid()=={mapping['uid']}
assert s.resolve(strict=True)==s and set(os.listdir(s))=={{r[0] for r in pins}}
for name,sha,mode in pins:
 f=s/name
 assert f.resolve(strict=True)==f and f.is_file() and oct(stat.S_IMODE(f.stat().st_mode))==mode
 assert hashlib.sha256(f.read_bytes()).hexdigest()==sha
assert not os.path.lexists(o)
log={LOG!r}
fd=os.open(log,os.O_CREAT|os.O_WRONLY|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'wb') as stream:
 p=subprocess.Popen(['/bin/bash',str(s/{worker.LAUNCH!r}),{REQUEST_SHA!r}],
  stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
print(json.dumps(dict(pid=p.pid,output=str(o),log=log)))
""")
    worker.emit(dest, dict(status="SINGLE_MEASUREMENT_LAUNCH_DISPATCHED", request_sha256=REQUEST_SHA,
                           post_install_audit_sha256=AUDIT_SHA, startup_preflight=check,
                           attempts_started=1, automatic_retry=False, **started))
    print(json.dumps(started))


if __name__ == "__main__":
    main()
