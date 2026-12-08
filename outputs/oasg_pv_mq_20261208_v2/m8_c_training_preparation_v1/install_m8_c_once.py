"""Install the four M8_C files after verifying the frozen server assets."""

import base64
import json
from pathlib import Path
import sys
import zlib

from freeze_m8_c_request import frozen, remote
import pv_mq_m8_c_train as w

HERE = Path(__file__).resolve().parent / "transport_way2lg_v1"
PREFIX = "PV_MQ_M8_C_way2lg_"
MAP_SHA = "b06b94b6e53b1b2bf06031a91836a052ccf6a581dc5bdecd200829bfdf59af31"
UPLOAD_SHA = "4e0efbc116541f15af487d12176b8a56b7a4045a204d1d85dd04f596bc5f5c54"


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
 rr=t.getmembers()
 assert [r.name for r in rr]=={[r['member'] for r in m['members']]!r}
 assert all(r.isfile() and r.mode==(0o700 if r.name.endswith('.sh') else 0o600) for r in rr)
 d={{r.name:t.extractfile(r).read() for r in rr}}
q=json.loads(d[rr[-1].name]);s=Path(q['stage']);o=Path(q['output'])
assert [str(s)]=={m['create_directories']!r}
g={{'__name__':'m8_c_install'}}
exec(compile(d[rr[0].name],rr[0].name,'exec'),g)
c=g['load_c'](q['t8_c_entry'])
p0=c.load_exact(q['p0_worker'],'p0_install')
e=p0.exact
old=json.loads(e(q['p0_request']).read_bytes())
assert e(q['python'])==Path(sys.executable).resolve()
e(q['lifecycle_source']);e(q['m8_initial'])
controls={{k:e(r) for k,r in q['controls'].items()}}
assert all(p.parent==Path(c.STAGE) for p in controls.values())
rows=json.loads(controls['rows'].read_bytes())
assert len(rows)==315
n,assets=p0.collect_native_assets(q)
for r in assets+[old['payload']['attention_8k.py'],n['point_manifest']]+[dict(path=x['remote_path'],bytes=x['bytes'],sha256=x['sha256']) for x in rows]:e(r)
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
  f.write(d[r.name]);f.flush();os.fsync(f.fileno())
 b=p.read_bytes()
 assert b==d[r.name] and stat.S_IMODE(p.stat().st_mode)==r.mode
 result.append(dict(member=r.name,destination=str(p),bytes=len(b),sha256=sha(b),mode=oct(r.mode)))
assert not os.path.lexists(o)
print(json.dumps(dict(members=result,installed_directory=str(s),output_absent=True,
 training_inputs_verified=len(rows),reused_controls=len(controls),dependency_rows=len(assets),
 mother_sha256=q['m8_initial']['sha256'])))
"""


def main():
    m = frozen(HERE / (PREFIX + "install_mapping_v1.json"), MAP_SHA)
    a = frozen(HERE / (PREFIX + "upload_readonly_receipt_v1.json"), UPLOAD_SHA)
    w.need(a["mapping_sha256"] == MAP_SHA and a["members"] == m["members"] and a["archive_sha256"] == m["archive_sha256"]
           and a["stage_absent"] and a["output_absent"], "upload receipt lineage")
    archive = HERE / Path(m["upload_source"]).name
    w.need(w.digest(archive.read_bytes()) == m["archive_sha256"] and m["overwrite"] is False
           and m["install_starts_training"] is False and len(m["members"]) == 4
           and m["members"][0]["member"] == w.ENTRY and len(m["create_directories"]) == 1, "frozen install scope")
    script = code(m)
    compile(script, "<m8-c-install>", "exec")
    if sys.argv[1:] == ["--static-only"]:
        print("Syntax passed; compressed payload bytes:", len(base64.b64encode(zlib.compress(script.encode(), 9))))
        return
    w.need(not sys.argv[1:], "unknown arguments")
    out = HERE / (PREFIX + "install_immediate_readback_v1.json")
    w.need(not out.exists(), "existing installation receipt")
    r = remote(script)
    w.need(r["members"] == m["members"] and [r["installed_directory"]] == m["create_directories"]
           and r["output_absent"] and r["training_inputs_verified"] == 315 and r["reused_controls"] == 6
           and r["mother_sha256"] == m["reused_asset_pins"]["m8_initial"]["sha256"], "verified installed files")
    with out.open("x", encoding="utf8", newline="\n") as f:
        json.dump(dict(status="INSTALLED_IMMEDIATE_READBACK_PASS", mapping_sha256=MAP_SHA,
                       upload_receipt_sha256=UPLOAD_SHA, request_sha256=m["request_sha256"], training_started=False, **r),
                  f, sort_keys=True, allow_nan=False)
        f.write("\n")
    print(json.dumps(dict(receipt_sha256=w.digest(out.read_bytes()), files=len(r["members"]),
                          training_inputs=r["training_inputs_verified"], reused_controls=r["reused_controls"],
                          dependency_rows=r["dependency_rows"])))

if __name__ == "__main__":
    main()
