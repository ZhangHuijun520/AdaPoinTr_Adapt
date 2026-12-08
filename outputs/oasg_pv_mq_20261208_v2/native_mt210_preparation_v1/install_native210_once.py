"""Install exactly the frozen four members after server-side preflight."""

from pathlib import Path
import json

import freeze_native210_request as freeze
import pv_mq_native210_once as worker

HERE = Path(__file__).resolve().parent / "transport_way2lg_v1"
PREFIX = "PV_MQ_MT_D_native210_way2lg_"
MAP_SHA = "bc700a186770cacce467b3547eb2c224eb99b4c85d6abf248e068be07aa106f5"
UPLOAD_SHA = "8345e6f9fcb0a959967d4383f3909e87fd144e259f71fe5fd9f0d1cf2d7af80d"


def installation_code(mapping):
    return f"""
import hashlib,io,json,os,shutil,stat,sys,tarfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
p=Path({mapping['upload_source']!r})
assert p.resolve(strict=True)==p and p.is_file()
with p.open('rb') as f:b=f.read({mapping['archive_bytes']+1})
assert len(b)=={mapping['archive_bytes']} and sha(b)=={mapping['archive_sha256']!r}
with tarfile.open(fileobj=io.BytesIO(b),mode='r:gz') as t:
 rows=t.getmembers()
 assert [r.name for r in rows]=={[r['member'] for r in mapping['members']]!r}
 assert all(r.isfile() and r.mode==(0o700 if r.name.endswith('.sh') else 0o600) for r in rows)
 files={{r.name:t.extractfile(r).read() for r in rows}}
q=json.loads(files[rows[-1].name])
s=Path(q['stage'])
o=Path(q['output'])
def exact(r):
 p=Path(r['path'])
 assert p.resolve(strict=True)==p and p.is_file() and p.stat().st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 return p
a=exact(q['p0_worker'])
g={{'__name__':'p0_reused'}}
exec(compile(a.read_bytes(),str(a),'exec'),g)
old=json.loads(exact(q['p0_request']).read_bytes())
_,assets=g['collect_native_assets'](old)
assets+=[old['payload']['attention_8k.py']]
assert len(assets)=={mapping['reused_native_dependency_rows']} and exact(q['python'])==Path(sys.executable).resolve()
scope=json.loads(files[rows[2].name])
assert len(scope['inputs'])=={mapping['reused_development_point_files']}
for r in assets+[q['observer'],*q['checkpoints'].values()]+[r['input'] for r in scope['inputs']]:exact(r)
for n,r in q['payload'].items():assert r['path']==str(s/n) and r['bytes']==len(files[n]) and r['sha256']==sha(files[n])
gpu=g['device'](q)
c=Path('/sys/fs/cgroup/memory')
mem=int((c/'memory.limit_in_bytes').read_text())-int((c/'memory.usage_in_bytes').read_text())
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
 mode=0o700 if r.name.endswith('.sh') else 0o600
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode),'wb') as f:
  f.write(files[r.name]);f.flush();os.fsync(f.fileno())
 d=p.read_bytes()
 assert d==files[r.name] and stat.S_IMODE(p.stat().st_mode)==mode
 result.append(dict(member=r.name,destination=str(p),mode=oct(mode),bytes=len(d),sha256=sha(d)))
assert not os.path.lexists(o)
print(json.dumps(dict(members=result,gpu=gpu,host_available_bytes=mem,installed_directory=str(s),output_absent=True,inputs=len(scope['inputs']),dependencies=len(assets))))
"""


def main():
    mapping = freeze.frozen(HERE / (PREFIX + "install_mapping_v1.json"), MAP_SHA)
    upload = freeze.frozen(HERE / (PREFIX + "upload_readonly_receipt_v1.json"), UPLOAD_SHA)
    worker.need(upload["mapping_sha256"] == MAP_SHA and upload["members"] == mapping["members"]
                and upload["archive_sha256"] == mapping["archive_sha256"], "upload receipt mismatch")
    archive = HERE / Path(mapping["upload_source"]).name
    worker.need(worker.file_hash(archive) == mapping["archive_sha256"]
                and mapping["overwrite"] is False and mapping["install_starts_prediction"] is False,
                "local archive/scope drift")
    code = installation_code(mapping)
    compile(code, "<native210-install>", "exec")
    observed = freeze.remote(code)
    worker.need(observed["members"] == mapping["members"] and observed["output_absent"]
                and [observed["installed_directory"]] == mapping["create_directories"], "installation readback mismatch")
    out = HERE / (PREFIX + "install_immediate_readback_v1.json")
    worker.emit(out, dict(status="INSTALLED_IMMEDIATE_READBACK_PASS", mapping_sha256=MAP_SHA,
                          upload_receipt_sha256=UPLOAD_SHA, request_sha256=mapping["request_sha256"],
                          prediction_started=False, **observed))
    print(json.dumps(dict(receipt_sha256=worker.file_hash(out), files=len(observed["members"]),
                          directories=len(mapping["create_directories"])), sort_keys=True))


if __name__ == "__main__":
    main()
