"""Install the three frozen resource measurement files at their absent destinations."""

import base64
import json
from pathlib import Path
import zlib

from freeze_resource_d_request import native
import pv_mq_resource_d_once as worker

HERE = Path(__file__).resolve().parent / "transport_way2lg_v1"
PREFIX = "PV_MQ_MT_D_resource_way2lg_"
MAP_SHA = "9ea602bba840d3b93eea7f7f9b1b924833a79f2efa908bfb4726878f04834884"
UPLOAD_SHA = "d5b85e16d446bc3c6b08f87ef37d9eea05850c2133dbc928d033d0fa2cd95550"


def code(m):
    return f"""
import hashlib,io,json,os,shutil,stat,sys,tarfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
p=Path({m['upload_source']!r})
assert p.resolve(strict=True)==p and p.is_file()
with p.open('rb') as f:b=f.read({m['archive_bytes']+1})
assert len(b)=={m['archive_bytes']} and sha(b)=={m['archive_sha256']!r}
with tarfile.open(fileobj=io.BytesIO(b),mode='r:gz') as t:
 rows=t.getmembers()
 assert [r.name for r in rows]=={[r['member'] for r in m['members']]!r}
 assert all(r.isfile() and r.mode==(0o700 if r.name.endswith('.sh') else 0o600) for r in rows)
 files={{r.name:t.extractfile(r).read() for r in rows}}
q=json.loads(files[rows[-1].name])
s=Path(q['stage'])
o=Path(q['output'])
assert [str(s)]=={m['create_directories']!r}
for n,r in q['payload'].items():assert r['path']==str(s/n) and r['bytes']==len(files[n]) and r['sha256']==sha(files[n])
g={{'__name__':'resource_install_preflight'}}
exec(compile(files[rows[0].name],rows[0].name,'exec'),g)
exact=g['exact']
p0=g['source']('p0_install',q['p0_worker'])
old=json.loads(exact(q['p0_request']).read_bytes())
assert exact(q['python'])==Path(sys.executable).resolve()
assert old['batch']==q['batch']
_,assets=p0.collect_native_assets(old)
pins=assets+[old['payload']['attention_8k.py'],q['historical_train_request'],q['batch']['order'],q['batch']['point_manifest']]+q['batch']['cases']+q['inputs']+list(q['checkpoints'].values())
for r in pins:exact(r)
gpu=p0.device(q)
mem=g['available_host']()
assert mem>=q['limits']['min_host_available_bytes']
for p in (s.parent,o.parent):
 assert p.resolve(strict=True)==p and p.stat().st_dev==q['parent_devices'][str(p)]
 assert shutil.disk_usage(p).free>=q['limits']['min_disk_bytes']
assert not os.path.lexists(s) and not os.path.lexists(o)
os.umask(0o077)
s.mkdir(mode=0o700)
assert stat.S_IMODE(s.stat().st_mode)==0o700
result=[]
for r in rows:
 p=s/r.name
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,r.mode),'wb') as f:
  f.write(files[r.name]);f.flush();os.fsync(f.fileno())
 d=p.read_bytes()
 assert d==files[r.name] and stat.S_IMODE(p.stat().st_mode)==r.mode
 result.append(dict(member=r.name,destination=str(p),mode=oct(r.mode),bytes=len(d),sha256=sha(d)))
assert not os.path.lexists(o)
print(json.dumps(dict(members=result,gpu=gpu,host_available_bytes=mem,installed_directory=str(s),output_absent=True,reused_assets=len({{x['path'] for x in pins}})+3,resource_cases=len(q['inputs']),training_batch=len(q['batch']['cases']))))
"""


def main():
    import sys

    mapping = native.frozen(HERE / (PREFIX + "install_mapping_v1.json"), MAP_SHA)
    upload = native.frozen(HERE / (PREFIX + "upload_readonly_receipt_v1.json"), UPLOAD_SHA)
    worker.need(upload["mapping_sha256"] == MAP_SHA and upload["members"] == mapping["members"]
                and upload["archive_sha256"] == mapping["archive_sha256"]
                and upload["output_absent"] is True and upload["stage_absent"] is True, "upload lineage")
    local_archive = HERE / Path(mapping["upload_source"]).name
    worker.need(worker.sha(local_archive.read_bytes()) == mapping["archive_sha256"]
                and mapping["overwrite"] is False and mapping["install_starts_measurement"] is False
                and len(mapping["create_directories"]) == 1 and len(mapping["members"]) == 3,
                "local archive and installation scope")
    script = code(mapping)
    compile(script, "<resource-install>", "exec")
    if sys.argv[1:] == ["--static-only"]:
        print("syntax passed; compressed payload bytes:", len(base64.b64encode(zlib.compress(script.encode(), 9))))
        return
    worker.need(not sys.argv[1:], "unsupported option")
    observed = native.remote(script)
    worker.need(observed["members"] == mapping["members"] and observed["output_absent"]
                and [observed["installed_directory"]] == mapping["create_directories"]
                and observed["resource_cases"] == 3 and observed["training_batch"] == 8, "installation readback")
    out = HERE / (PREFIX + "install_immediate_readback_v1.json")
    worker.emit(out, dict(status="INSTALLED_IMMEDIATE_READBACK_PASS", mapping_sha256=MAP_SHA,
                          upload_receipt_sha256=UPLOAD_SHA, request_sha256=mapping["request_sha256"],
                          measurement_started=False, **observed))
    print(json.dumps(dict(receipt_sha256=worker.sha(out.read_bytes()), files=len(observed["members"]),
                          directories=len(mapping["create_directories"]), reused_assets=observed["reused_assets"])))


if __name__ == "__main__":
    main()
