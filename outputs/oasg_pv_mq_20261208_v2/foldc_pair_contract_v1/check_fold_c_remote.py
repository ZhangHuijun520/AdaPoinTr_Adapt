"""Read-only readiness audit for the frozen Fold C double-arm confirmation."""

from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "native_mt210_preparation_v1"))
from freeze_native210_request import frozen, remote

CONTRACT_SHA = "fa527d4a08fcac809eb7329fbafc0e274e70189081a4cab230382bd6a7c2ce28"
OUT = "PV_MQ_FOLDC_way2lg_readiness_v1.json"


def core(q, old_c):
    old_d = json.loads((ROOT / "p0_inference_preparation_v1/PV_MQ_P0_INFERENCE_request_v1.json").read_bytes())
    filename = PurePosixPath(old_c["worker"]["path"]).parent / Path(q["historical_training_request"]["path"]).name
    pin = {**q["historical_training_request"], "path": str(filename)}
    return remote(f"""
import json,os,socket,shutil
from pathlib import Path
pp={old_d["p0_worker"]!r}
p=Path(pp['path']);g={{'__name__':'p0_audit'}}
import hashlib
assert hashlib.sha256(p.read_bytes()).hexdigest()==pp['sha256']
exec(compile(p.read_bytes(),str(p),'exec'),g)
old=json.loads(g['exact']({old_d['p0_request']!r}).read_bytes())
native,assets=g['collect_native_assets']({{'historical_train_request':{pin!r}}})
extra=[old['payload']['attention_8k.py'],old['python'],native['point_manifest'],native['order']]
for row in assets+extra:g['exact'](row)
targets=[prefix+'pv_mq_'+arm+'_c_way2lg_v1' for prefix in ('/tmp/','/home/jovyan/') for arm in ('m8','t8')]
assert not any(os.path.lexists(t) for t in targets)
mounts={{x:[Path(x).stat().st_dev,shutil.disk_usage(x).free] for x in ('/tmp','/home/jovyan')}}
c=Path('/sys/fs/cgroup/memory')
mem=int((c/'memory.limit_in_bytes').read_text())-int((c/'memory.usage_in_bytes').read_text())
print(json.dumps(dict(host=socket.gethostname(),gpu=g['device'](old),mounts=mounts,host_available_bytes=mem,
 targets=targets,dependencies=len({{r['path'] for r in assets+extra}}),historical_request={pin!r},data_root=native['data_root'])))
""")


def verify_inputs(rows, root):
    receipts = []
    for start in range(0, len(rows), 25):
        part = rows[start:start+25]
        names = [PurePosixPath(r["remote_path"]).name for r in part]
        payload = remote(f"""
import hashlib,json
from pathlib import Path
root=Path({root!r})/'points'
rows=[]
for name in {names!r}:
 p=root/name
 assert p.resolve(strict=True)==p and p.is_file(),str(p)
 d=p.read_bytes()
 rows.append([name,len(d),hashlib.sha256(d).hexdigest()])
print(json.dumps(dict(count=len(rows),sha256=hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest())))
""")
        expected = [[n,r["bytes"],r["sha256"]] for n,r in zip(names,part,strict=True)]
        digest = sha256(json.dumps(expected,separators=(",",":")).encode()).hexdigest()
        if payload != dict(count=len(part),sha256=digest):
            raise ValueError(f"Fold C remote input binding, rows offset {start}")
        receipts.append(dict(offset=start, **payload))
    return receipts


def main():
    q = frozen(HERE / "PV_MQ_FOLDC_pair_contract_v1.json", CONTRACT_SHA)
    c = q["historical_training_request"]
    native = frozen(Path(c["path"]), c["sha256"])
    verified = core(q, native)
    if verified["data_root"] != q["C_data_root"] or verified["mounts"]["/home/jovyan"][1] < 8 * 2**30:
        raise ValueError("Fold C data root or space")
    train = q["rows"]["rows"]
    dev = q["rows"]["dev"]
    train_receipts = verify_inputs(frozen(HERE / train["path"], train["sha256"]), q["C_data_root"])
    dev_scope = frozen(HERE / dev["path"], dev["sha256"])
    dev_receipts = verify_inputs(dev_scope["rows"], q["C_development_root"])
    result = dict(status="FOLDC_SERVER_READONLY_ASSET_READY", pair_contract_sha256=CONTRACT_SHA,
                  training_rows_verified=sum(p["count"] for p in train_receipts),
                  development_rows_verified=sum(p["count"] for p in dev_receipts), server=verified,
                  training_chunks=train_receipts, development_chunks=dev_receipts, remote_writes=0,
                  new_model_calls=0, GPU_reservation_confirmed=False)
    out = HERE / OUT
    with out.open("x", encoding="utf8", newline="\n") as f:
        json.dump(result, f, allow_nan=False, sort_keys=True)
        f.write("\n")
    print(json.dumps(dict(sha256=sha256(out.read_bytes()).hexdigest(), server=verified,
                          train=result["training_rows_verified"], dev=result["development_rows_verified"])))


if __name__ == "__main__":
    main()
