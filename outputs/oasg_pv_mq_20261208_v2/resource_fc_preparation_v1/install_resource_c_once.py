"""Install the exact Fold C resource files without replacing existing paths."""

import base64
import json
from pathlib import Path
import sys
import zlib

from freeze_resource_c_transport import PREFIX, REQUEST_SHA
from freeze_resource_c_request import HERE, STAGE, OUTPUT, encode
from verify_resource_c_readiness import frozen, remote
from pv_mq_resource_c_once import need, sha

FOLDER = HERE / "transport_way2lg_v1"
MAP_SHA = "c2c679b68451dfd2dd6a698f9bd0912ee4339a2a13536a4c933f229e604be322"
UPLOAD_SHA = "e13967b47c4fbb71ac5430fb347d67b979ec898b2ba59a17730bdf9f13be82be"


def install_code(m):
    return f"""
import hashlib,io,json,os,shutil,stat,sys,tarfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
p=Path({m["upload_source"]!r})
assert p.resolve(strict=True)==p and p.is_file()
with p.open('rb') as f:b=f.read({m["archive_bytes"]+1})
assert len(b)=={m["archive_bytes"]} and sha(b)=={m["archive_sha256"]!r}
with tarfile.open(fileobj=io.BytesIO(b),mode='r:gz') as t:
 rows=t.getmembers()
 assert [r.name for r in rows]=={[r["member"] for r in m["members"]]!r}
 assert all(r.isfile() and r.mode==(0o700 if r.name.endswith('.sh') else 0o600) for r in rows)
 files={{r.name:t.extractfile(r).read() for r in rows}}
assert sha(files[rows[-1].name])=={REQUEST_SHA!r}
q=json.loads(files[rows[-1].name])
s,o=Path(q['stage']),Path(q['output'])
assert str(s)=={STAGE!r} and str(o)=={OUTPUT!r}
for n,r in q['payload'].items():
 assert r['path']==str(s/n) and r['bytes']==len(files[n]) and r['sha256']==sha(files[n])
g={{'__name__':'resource_install_preflight'}}
exec(compile(files[rows[0].name],rows[0].name,'exec'),g)
e=g['exact']
p0=g['source']('p0_install',q['p0_worker'])
old=json.loads(e(q['p0_request']).read_bytes())
assert e(q['python'])==Path(sys.executable).resolve()
native,pins=p0.collect_native_assets(q)
assert native['run']['fold']=='C' and native['implementation']['oasg_entry']==q['foldc_constructor']
assert all(native[k]==q['batch'][k] for k in ('data_root','order','point_manifest'))
pins += [q['foldc_adapter'],old['payload']['attention_8k.py'],q['historical_train_request'],q['batch']['order'],q['batch']['point_manifest'],*q['batch']['cases'],*q['inputs'],*q['checkpoints'].values()]
for r in pins:e(r)
gpu=p0.device(q)
mem=g['available_host']()
assert mem>=q['limits']['min_host_available_bytes']
for p in (s.parent,o.parent):
 assert p.resolve(strict=True)==p and p.stat().st_dev==q['parent_devices'][str(p)]
 assert shutil.disk_usage(p).free>=q['limits']['min_disk_bytes']
assert not os.path.lexists(s) and not os.path.lexists(o)
os.umask(0o077)
s.mkdir(mode=0o700)
result=[]
for r in rows:
 p=s/r.name
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,r.mode),'wb') as f:
  f.write(files[r.name]);f.flush();os.fsync(f.fileno())
 d=p.read_bytes()
 assert d==files[r.name] and stat.S_IMODE(p.stat().st_mode)==r.mode
 result.append(dict(member=r.name,destination=str(p),mode=oct(r.mode),bytes=len(d),sha256=sha(d)))
assert not os.path.lexists(o)
print(json.dumps(dict(members=result,gpu=gpu,host_available_bytes=mem,installed_directory=str(s),output_absent=True,reused_assets=len({{x['path'] for x in pins}})+3)))
"""


def main():
    m = frozen(FOLDER / (PREFIX + "_install_mapping_v1.json"), MAP_SHA)
    u = frozen(FOLDER / (PREFIX + "_upload_readonly_receipt_v1.json"), UPLOAD_SHA)
    verified = u["verified_upload"]
    need(u["mapping_sha256"] == MAP_SHA and u["request_sha256"] == m["request_sha256"] == REQUEST_SHA
         and verified["sha256"] == m["archive_sha256"] and all(verified["targets_absent"].values())
         and verified["members"] == [{k:v for k,v in r.items() if k != "destination"} for r in m["members"]]
         and not m["overwrite"] and not m["install_starts_measurement"]
         and m["create_directories"] == [STAGE] and len(m["members"]) == 3, "install lineage")
    script = install_code(m)
    compile(script, "<resource-c-install>", "exec")
    packed = base64.b64encode(zlib.compress(script.encode(), 9))
    need(len(packed) < 1920, "bounded remote call")
    if sys.argv[1:] == ["--static-only"]:
        print(f"syntax passed, packed bytes {len(packed)}")
        return
    need(not sys.argv[1:], "unsupported option")
    receipt = FOLDER / (PREFIX + "_install_immediate_readback_v1.json")
    need(not receipt.exists(), "previous install receipt exists")
    observed = remote(script)
    need(observed["members"] == m["members"] and observed["output_absent"]
         and observed["installed_directory"] == STAGE, "installation readback")
    result = dict(status="INSTALLED_IMMEDIATE_READBACK_PASS",mapping_sha256=MAP_SHA,upload_receipt_sha256=UPLOAD_SHA,
                  request_sha256=REQUEST_SHA,measurement_started=False,**observed)
    with receipt.open("xb") as f:
        f.write(encode(result))
    print(json.dumps(dict(receipt_sha256=sha(receipt.read_bytes()), **observed)))


if __name__ == "__main__":
    main()
