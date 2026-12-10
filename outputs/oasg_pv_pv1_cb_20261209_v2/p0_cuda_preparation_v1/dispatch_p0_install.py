"""Non-overwriting installation and independent readback for the authorized payload."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath

from readonly_probe import HOST, MARK, TARGET, run_remote

HERE = Path(__file__).resolve().parent
TRANSPORT = HERE/"transport_mrb8dn_v1"
NAME = "PV1_CB_P0_CUDA_mrb8dn"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("stage",choices=("install","audit"))
    args = p.parse_args()
    mapping=HERE/(NAME+"_install_scope_v1.json")
    m=json.loads(mapping.read_bytes())
    upath=TRANSPORT/(NAME+"_upload_readonly_receipt_v1.json")
    u=json.loads(upath.read_bytes())
    assert u["status"]=="UPLOAD_READONLY_VERIFIED" and u["remote"]["host"]==HOST
    assert mapping==Path(u["mapping"]["path"]) and sha(mapping.read_bytes())==u["mapping"]["sha256"]
    root=PurePosixPath(TARGET)
    pins={PurePosixPath(x["remote_file"]).relative_to(root).as_posix():[x["local_file"]["bytes"],x["local_file"]["sha256"]]
          for x in m["files"]}
    assert len(pins)==len(m["files"])==17 and len(m["create_directories"])==8
    assert pins=={r["name"]:[r["bytes"],r["sha256"]] for r in u["remote"]["members"]}
    rq=json.loads(Path(m["request"]["path"]).read_bytes())
    assert rq["install_root"]==TARGET and m["request"]["sha256"]==u["request_sha256"]
    receipt=TRANSPORT/(NAME+f"_server_{args.stage}_receipt_v1.json")
    assert not receipt.exists()
    common=f"""import hashlib,json,os,socket
from pathlib import Path
assert socket.gethostname()=={HOST!r}
root=Path({TARGET!r})
def sig(b):return [len(b),hashlib.sha256(b).hexdigest()]
def emit(r):print({MARK!r}+json.dumps(dict(host=socket.gethostname(),rows=r)))
"""
    if args.stage=="install":
        arc=u["remote"]
        dirs=sorted([PurePosixPath(v).relative_to(root).as_posix() for v in m["create_directories"]],
                    key=lambda v:(len(PurePosixPath(v).parts),v))
        assert dirs[0]=="." and all(".." not in PurePosixPath(v).parts for v in dirs)
        req=NAME+"_request_v1.json"
        result=run_remote(common+f"""
import io,shutil,subprocess,tarfile
p=Path({arc['path']!r})
assert p.resolve(strict=True)==p and p.is_file()
b=p.read_bytes()
assert sig(b)=={[arc['bytes'],arc['sha256']]!r}
assert subprocess.check_output(["nvidia-smi","--query-gpu=uuid","--format=csv,noheader"],text=True).strip()=={rq['readiness']['environment']['gpu'][0]!r}
assert root.parent.resolve(strict=True)==root.parent and not os.path.lexists(root)
assert shutil.disk_usage(root.parent).free>={rq['limits']['disk_min_bytes']!r}
with tarfile.open(fileobj=io.BytesIO(b),mode="r:gz") as t:
 ms=t.getmembers()
 assert len(ms)==len({{m.name for m in ms}})==17 and all(m.isfile() for m in ms)
 data={{m.name:t.extractfile(m).read() for m in ms}}
q=json.loads(data[{req!r}])
assert q["install_root"]==str(root)
e={{str(Path(r["path"]).relative_to(root)):[r["bytes"],r["sha256"]] for r in q["payload"]}}
e[{req!r}]={pins[req]!r}
assert {{k:sig(v) for k,v in data.items()}}==e
ds={dirs!r}
assert {{str(a.relative_to(root)) for n in e for a in (root/n).parents if a==root or root in a.parents}}==set(ds)
for d in ds:(root/d).mkdir()
for n,b in sorted(data.items()):
 with (root/n).open("xb") as f:
  f.write(b)
  f.flush()
  os.fsync(f.fileno())
emit(sorted(data))
""",timeout=18)
        assert result["rows"]==sorted(pins)
    else:
        result=run_remote(common+"""
assert root.resolve(strict=True)==root and root.is_dir()
rows={}
dirs=[]
for base,sub,files in os.walk(root,followlinks=False):
 b=Path(base)
 assert b.resolve(strict=True)==b
 dirs.append(str(b))
 for name in sub:
  assert not (b/name).is_symlink()
 for name in files:
  p=b/name
  assert p.resolve(strict=True)==p and p.is_file()
  rows[str(p.relative_to(root))]=sig(p.read_bytes())
assert not os.path.lexists(root/"run")
emit(dict(files=rows,dirs=sorted(dirs),run_absent=True))
""",timeout=18)
        assert result["rows"]==dict(files=pins,dirs=sorted(m["create_directories"]),run_absent=True)
    with receipt.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(status="INSTALL_COMPLETE" if args.stage=="install" else "INDEPENDENT_READONLY_AUDIT_PASS",
                       request_sha256=m["request"]["sha256"],upload_receipt_sha256=sha(upath.read_bytes()),
                       file_count=17,directory_count=8,remote=result,cuda_calls=0),f,indent=2)
    print(receipt)


if __name__=="__main__":
    main()
