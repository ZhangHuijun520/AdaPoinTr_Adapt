"""Install only the nine frozen Fold C T8 training members."""

import base64
import json
from pathlib import Path
import sys
import zlib

from freeze_t8_c_request import remote, frozen
import pv_mq_t8_c_train as worker

HERE = Path(__file__).resolve().parent / "transport_way2lg_v1"
PREFIX = "PV_MQ_T8_C_way2lg_"
MAP_SHA = "7eb3986ebbbc34f71d980cce2d180217f6842aeba54658a16774e302251cf19a"
UPLOAD_SHA = "d0586fbfbdbc9cb3158fb6ab6d8ae10926d1343e168566184f1c9fe46b617943"


def source(m):
    return f"""
import hashlib,io,json,os,shutil,stat,sys,tarfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
p=Path({m['upload_source']!r})
assert p.resolve(strict=True)==p and p.is_file()
with p.open('rb') as f:b=f.read({m['archive_bytes']+1})
assert len(b)=={m['archive_bytes']} and sha(b)=={m['archive_sha256']!r}
with tarfile.open(fileobj=io.BytesIO(b),mode='r:gz') as t:
 rr=t.getmembers()
 assert [r.name for r in rr]=={[r['member'] for r in m['members']]!r}
 assert all(r.isfile() and r.mode==(0o700 if r.name.endswith('.sh') else 0o600) for r in rr)
 data={{r.name:t.extractfile(r).read() for r in rr}}
q=json.loads(data[rr[-1].name]);s=Path(q['stage']);o=Path(q['output'])
assert [str(s)]=={m['create_directories']!r}
for n,r in list(q['payload'].items())+[(Path(r['path']).name,r) for r in q['controls'].values()]:
 assert r['path']==str(s/n) and len(data[n])==r['bytes'] and sha(data[n])==r['sha256']
g={{'__name__':'t8_c_install'}}
exec(compile(data[rr[0].name],rr[0].name,'exec'),g)
p0=g['load_exact'](q['p0_worker'],'p0_install')
old=json.loads(p0.exact(q['p0_request']).read_bytes())
p0.exact(q['lifecycle_source'])
assert p0.exact(q['python'])==Path(sys.executable).resolve()
n,assets=p0.collect_native_assets(q)
rows=json.loads(data[Path(q['controls']['rows']['path']).name])
assert len(rows)==len({{x['case_id'] for x in rows}})==315
pins=assets+[old['payload']['attention_8k.py'],n['point_manifest']]+[dict(path=x['remote_path'],bytes=x['bytes'],sha256=x['sha256']) for x in rows]
for r in pins:p0.exact(r)
gpu=p0.device(q)
mem=Path('/sys/fs/cgroup/memory')
avail=int((mem/'memory.limit_in_bytes').read_text())-int((mem/'memory.usage_in_bytes').read_text())
assert avail>=q['limits']['min_host_available_bytes']
for p in (s.parent,o.parent):
 assert p.resolve(strict=True)==p and p.stat().st_dev==q['parent_devices'][str(p)]
 assert shutil.disk_usage(p).free>=q['limits']['min_disk_bytes']
assert not os.path.lexists(s) and not os.path.lexists(o)
os.umask(0o077)
s.mkdir(mode=0o700)
assert stat.S_IMODE(s.stat().st_mode)==0o700
result=[]
for r in rr:
 p=s/r.name
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,r.mode),'wb') as f:
  f.write(data[r.name]);f.flush();os.fsync(f.fileno())
 b=p.read_bytes()
 assert b==data[r.name] and stat.S_IMODE(p.stat().st_mode)==r.mode
 result.append(dict(member=r.name,destination=str(p),bytes=len(b),sha256=sha(b),mode=oct(r.mode)))
assert not os.path.lexists(o)
print(json.dumps(dict(members=result,gpu=gpu,host_available_bytes=avail,installed_directory=str(s),
 output_absent=True,training_inputs_verified=len(rows),dependency_rows=len(assets))))
"""


def main():
    m = frozen(HERE / (PREFIX + "install_mapping_v1.json"), MAP_SHA)
    upload = frozen(HERE / (PREFIX + "upload_readonly_receipt_v1.json"), UPLOAD_SHA)
    worker.need(upload["mapping_sha256"] == MAP_SHA and upload["members"] == m["members"]
                and upload["archive_sha256"] == m["archive_sha256"] and upload["stage_absent"] and upload["output_absent"],
                "prior upload receipt")
    archive = HERE / Path(m["upload_source"]).name
    worker.need(worker.digest(archive.read_bytes()) == m["archive_sha256"] and m["overwrite"] is False
                and m["install_starts_training"] is False and len(m["create_directories"]) == 1 and len(m["members"]) == 9
                and m["members"][0]["member"] == worker.ENTRY, "exact install scope")
    code = source(m)
    compile(code, "<t8-c-install>", "exec")
    if sys.argv[1:] == ["--static-only"]:
        print("Syntax passed, compressed payload bytes", len(base64.b64encode(zlib.compress(code.encode(), 9))))
        return
    worker.need(not sys.argv[1:], "unexpected arguments")
    out = HERE / (PREFIX + "install_immediate_readback_v1.json")
    worker.need(not out.exists(), "install receipt already exists")
    observed = remote(code)
    worker.need(observed["members"] == m["members"] and observed["output_absent"]
                and [observed["installed_directory"]] == m["create_directories"]
                and observed["training_inputs_verified"] == m["reused_training_point_files"], "immediate readback")
    record = dict(status="INSTALLED_IMMEDIATE_READBACK_PASS", mapping_sha256=MAP_SHA,
                  upload_receipt_sha256=UPLOAD_SHA, request_sha256=m["request_sha256"], training_started=False, **observed)
    with out.open("x", encoding="utf8", newline="\n") as f:
        json.dump(record, f, sort_keys=True, allow_nan=False)
        f.write("\n")
    print(json.dumps(dict(receipt_sha256=worker.digest(out.read_bytes()), files=len(observed["members"]),
                          directories=1, training_inputs=observed["training_inputs_verified"],
                          dependency_rows=observed["dependency_rows"])))


if __name__ == "__main__":
    main()
