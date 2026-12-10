"""Rehash Fold D's exact 315 training inputs and reused runtime, without writes."""
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p0_cuda_preparation_v1"))
from readonly_probe import HOST,MARK,run_remote

ROOT="/home/jovyan/pv1_cb_pcn8_d_mrb8dn_v1"
CASE_ROOT="/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points"


def digest_rows(rows):
    return hashlib.sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest()


def main():
    q=json.loads((HERE.parent/"p0_cuda_guard_revision_v2/PV1_CB_P0_CUDA_mrb8dn_request_v2.json").read_bytes())
    j0=json.loads((HERE.parent/"j0_readonly_freeze_v1/PV1_CB_J0_local_freeze_receipt_v1.json").read_bytes())
    roster=json.loads(Path(j0["folds"]["D"]["training"]["training_rows"]["path"]).read_bytes())
    leads=sorted({r["source_id"].replace(":", "__") for r in roster})
    defects=["bilateral","frontoorbital","parietotemporal","random_1","random_2"]
    by_id={r["case_id"]:r for r in roster}
    assert len(leads)==63 and {s+"__"+k for s in leads for k in defects}==set(by_id)
    base=f"""import hashlib,json,os,socket
from pathlib import Path
assert socket.gethostname()=={HOST!r}
def emit(v):print({MARK!r}+json.dumps(v))
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
 p=Path(p)
 assert p.resolve()==p and p.is_file()
 b=p.read_bytes()
 return [len(b),sha(b)]
"""
    batches=[]
    for start in range(0,63,21):
        part=leads[start:start+21]
        ids=[s+"__"+k for s in part for k in defects]
        want=[]
        for cid in ids:
            x=by_id[cid]
            assert x["remote_path"]==f"{CASE_ROOT}/{cid}_8192.npz"
            want.append([cid,x["bytes"],x["sha256"],x["d8_row_bytes_sha256"],x["g8_row_bytes_sha256"]])
        result=run_remote(base+f"""
import io,numpy as np
root=Path({CASE_ROOT!r});out=[]
for src in {part!r}:
 for typ in {defects!r}:
  c=src+"__"+typ;p=root/(c+"_8192.npz")
  assert p.resolve()==p and p.is_file()
  b=p.read_bytes()
  with np.load(io.BytesIO(b),allow_pickle=False) as z:
   assert set(z.files)=={{"partial","implant"}}
   x,y=z["partial"],z["implant"]
   assert x.shape==y.shape==(8192,3) and x.dtype==y.dtype==np.float32
   assert np.isfinite(x).all() and np.isfinite(y).all()
  out.append([c,len(b),sha(b),sha(x.tobytes()),sha(y.tobytes())])
emit(dict(rows=len(out),sha256=sha(json.dumps(out,separators=(",",":")).encode())))
""",timeout=32)
        assert result==dict(rows=len(want),sha256=digest_rows(want))
        batches.append(result|dict(first=ids[0],last=ids[-1]))
    old="/home/jovyan/pv1_cb_p0_mrb8dn_v1"
    runtime=[old+x for x in ("/pcn_port.py","/cb_adapter.py","/extensions/__init__.py","/extensions/chamfer_dist/__init__.py")]
    runtime.append("/home/jovyan/pv1_cb_p0_mrb8dn_v2/gradient_guard.py")
    env=q["readiness"]["environment"]
    items={x["path"]:[x["bytes"],x["sha256"]] for x in q["reused_assets"]+q["payload"]}
    remote=run_remote(base+f"""
import shutil,subprocess
from datetime import datetime,timezone
root=Path({ROOT!r})
assert not os.path.lexists(root)
gpu=subprocess.check_output(["nvidia-smi","--query-gpu=uuid,name,driver_version,memory.total,memory.free","--format=csv,noheader,nounits"],text=True).strip().split(", ")
assert not subprocess.check_output(["nvidia-smi","--query-compute-apps=pid","--format=csv,noheader,nounits"],text=True).strip()
paths={runtime!r}
emit(dict(runtime={{p:pin(p) for p in paths}},gpu=gpu,disk_free=shutil.disk_usage(root.parent).free,
           host=socket.gethostname(),read_at=datetime.now(timezone.utc).isoformat(),target_absent=True))
""",timeout=18)
    assert remote["gpu"][:4]==env["gpu"][:4] and remote["runtime"]=={k:items[k] for k in runtime}
    assert remote["disk_free"]>=5*(1<<30) and sum(x["rows"] for x in batches)==315
    print(json.dumps(dict(status="PCN8_D_REMOTE_READONLY_PASS",runtime=remote,cohort=batches,
                          cases=315,held_out_asset_reads=0,server_writes=0)))


if __name__=="__main__":
    main()
