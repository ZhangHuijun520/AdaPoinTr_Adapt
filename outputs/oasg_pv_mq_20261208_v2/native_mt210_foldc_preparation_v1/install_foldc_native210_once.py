"""Install the four approved Fold C prediction files without replacement."""

import base64
import json
from pathlib import Path
import sys
import zlib

from freeze_foldc_native210_request import remote, frozen
import pv_mq_foldc_native210_once as worker

HERE = Path(__file__).resolve().parent / "transport_way2lg_v1"
PREFIX = "PV_MQ_MT_C_native210_way2lg_"
MAP_SHA = "5f729a58e4d8b388fbb63a1365622e9692a1c24925e90b6ac5254081c85a545c"
UPLOAD_SHA = "f5a712604ad9ab7274d1ac4272ef35b19fa227e799c293f531f8ea8cbcdd2bcd"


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
s=Path(q['stage']);o=Path(q['output'])
assert [str(s)]=={m['create_directories']!r}
g={{'__name__':'native_c_install'}}
exec(compile(files[rows[0].name],rows[0].name,'exec'),g)
e=g['exact']
p0=g['source']('p0_install',q['p0_worker'])
old=json.loads(e(q['p0_request']).read_bytes())
n,assets=p0.collect_native_assets(q)
assert e(q['python'])==Path(sys.executable).resolve() and n['implementation']['oasg_entry']==q['foldc_constructor']
inputs=g['read_scope'](json.loads(files[rows[2].name]),Path(q['input_root']))
pins=assets+[old['payload']['attention_8k.py'],q['foldc_adapter'],q['observer'],*q['checkpoints'].values()]+[r['input'] for r in inputs]
for r in pins:e(r)
gpu=p0.device(q)
mem=g['memory_available']()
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
print(json.dumps(dict(members=result,gpu=gpu,host_available_bytes=mem,installed_directory=str(s),
 output_absent=True,inputs=len(inputs),dependencies=len(assets),foldc_adapter_verified=True)))
"""


def main():
    mapping = frozen(HERE / (PREFIX + "install_mapping_v1.json"), MAP_SHA)
    upload = frozen(HERE / (PREFIX + "upload_readonly_receipt_v1.json"), UPLOAD_SHA)
    worker.need(upload["mapping_sha256"] == MAP_SHA and upload["members"] == mapping["members"]
                and upload["archive_sha256"] == mapping["archive_sha256"] and upload["stage_absent"] and upload["output_absent"],
                "upload receipt lineage")
    archive = HERE / Path(mapping["upload_source"]).name
    worker.need(worker.file_hash(archive) == mapping["archive_sha256"] and mapping["overwrite"] is False
                and mapping["install_starts_prediction"] is False and len(mapping["members"]) == 4
                and len(mapping["create_directories"]) == 1, "only the frozen installation")
    script = code(mapping)
    compile(script, "<fold-c-native-install>", "exec")
    if sys.argv[1:] == ["--static-only"]:
        print("Syntax passed; compressed payload bytes:", len(base64.b64encode(zlib.compress(script.encode(), 9))))
        return
    worker.need(not sys.argv[1:], "unknown arguments")
    out = HERE / (PREFIX + "install_immediate_readback_v1.json")
    worker.need(not out.exists(), "existing installation receipt")
    r = remote(script)
    worker.need(r["members"] == mapping["members"] and [r["installed_directory"]] == mapping["create_directories"]
                and r["output_absent"] and r["inputs"] == mapping["reused_development_point_files"]
                and r["dependencies"] == mapping["reused_native_dependency_rows"], "immediate readback")
    worker.emit(out, dict(status="INSTALLED_IMMEDIATE_READBACK_PASS", mapping_sha256=MAP_SHA,
                          upload_receipt_sha256=UPLOAD_SHA, request_sha256=mapping["request_sha256"],
                          prediction_started=False, **r))
    print(json.dumps(dict(receipt_sha256=worker.file_hash(out),files=len(r["members"]),inputs=r["inputs"],
                          dependencies=r["dependencies"])))


if __name__ == "__main__":
    main()
