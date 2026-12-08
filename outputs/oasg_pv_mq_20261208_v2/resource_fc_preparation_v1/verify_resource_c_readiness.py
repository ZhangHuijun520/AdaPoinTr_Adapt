"""Recheck Fold C measurement inputs without running a model on the server."""

from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
MQ = HERE.parent
sys.path.insert(0, str(MQ / "native_mt210_preparation_v1"))
from freeze_native210_request import frozen, record, remote

SCOPE = HERE / "PV_MQ_MT_C_resource_input_scope_v1.json"
SCOPE_SHA = "e3f039207823730d2f86ccba0dcc613078abaee24f4c05578a3bfd4b3b96a692"
STAGE = "/tmp/pv_mq_resource_c_way2lg_v1"
OUTPUT = "/home/jovyan/pv_mq_resource_c_way2lg_v1"
WALL = 3300


def read(path):
    return json.loads(path.read_bytes())


def local():
    scope = frozen(SCOPE, SCOPE_SHA)
    budget_pin = scope["evidence"]["scope"]
    budget = frozen(Path(budget_pin["path"]), budget_pin["sha256"])
    audits = {arm: frozen(Path(budget["evidence"][arm.lower()]["path"]), budget["evidence"][arm.lower()]["sha256"])
              for arm in ("M8", "T8")}
    requests = {}
    prior_confirmations = {}
    for arm in audits:
        folder = MQ / f"{arm.lower()}_c_training_preparation_v1"
        name = f"PV_MQ_{arm}_C"
        request_path = folder / (name + "_request_v1.json")
        requests[arm] = frozen(request_path, audits[arm]["request_sha256"])
        auth_path = folder / "transport_way2lg_v1" / (name + "_way2lg_execution_authorization_v1.json")
        auth = read(auth_path)
        assert auth["request_sha256"] == audits[arm]["request_sha256"] and auth["authorized_steps"] == 3900
        assert auth["same_GPU_window_user_confirmed"] and auth["gpu_uuid"] == requests[arm]["device"]["uuid"]
        prior_confirmations[arm] = record(auth_path)
        if arm == "T8":
            assert auth["planned_fold_C_combined_window_seconds"] == budget["budget_seconds"]["fold_c_cap"]
        else:
            assert auth["resumes_prior_fold_C_GPU_window"]
    assert all(requests["M8"][k] == requests["T8"][k] for k in ("hostname", "uid", "device", "python"))
    checkpoints = {"M8": {k:audits["M8"]["final_checkpoint"][k] for k in ("path", "bytes", "sha256")},
                   "T8": {k:audits["T8"]["t8_final"][k] for k in ("path", "bytes", "sha256")}}
    return scope, budget, audits, requests, checkpoints, prior_confirmations


def assets(records, point_data, target_data=False):
    rows = remote(f"""
import hashlib,json,sys
from pathlib import Path
if {point_data!r}:
 sys.path.append('/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages')
 import numpy as np
out=[]
for r in {records!r}:
 p=Path(r['path']);n=p.stat().st_size
 assert p.resolve(strict=True)==p and p.is_file() and n==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 result=dict(path=str(p),bytes=n,sha256=h.hexdigest())
 if {point_data!r}:
  with np.load(p,allow_pickle=False) as z:
   for key in (('partial','implant') if {target_data!r} else ('partial',)):
    x=z[key];assert x.shape==(8192,3) and x.dtype==np.dtype('<f4') and np.isfinite(x).all(),str(p)
    d=hashlib.sha256(x.tobytes(order='C')).hexdigest()
    assert d==r[key],str(p)
    result[key]=d
   if not {target_data!r}:
    c=np.array(r['center']);s=r['scale'];x=z['partial']
    assert np.array_equal(x,((x.astype(np.float64)*s+c-c)/s).astype(np.float32)),str(p)
 out.append(result)
print(json.dumps(out))
""")
    for result, expected in zip(rows, records, strict=True):
        assert all(value == expected[k] for k, value in result.items())
    return rows


def core(q):
    return remote(f"""
import json,os,shutil,socket,subprocess
from pathlib import Path
gpu='/usr/bin/nvidia-smi'
def query(s):
 return subprocess.check_output([gpu,s,'--format=csv,noheader,nounits'],text=True,timeout=10).strip()
u,n,d,t,f,p=(x.strip() for x in query('--query-gpu=uuid,name,driver_version,memory.total,memory.free,utilization.gpu').split(','))
parents={{p:[Path(p).stat().st_dev,shutil.disk_usage(p).free] for p in ('/tmp','/home/jovyan')}}
assert all(Path(p).resolve(strict=True)==Path(p) for p in parents)
mem=Path('/sys/fs/cgroup/memory')
avail=int((mem/'memory.limit_in_bytes').read_text())-int((mem/'memory.usage_in_bytes').read_text())
targets={{x:os.path.lexists(x) for x in {[STAGE, OUTPUT]!r}}}
apps=query('--query-compute-apps=pid,used_memory')
print(json.dumps(dict(host=socket.gethostname(),uid=os.getuid(),gpu=dict(uuid=u,name=n,driver=d,total_mib=int(t)),
 gpu_free_mib=int(f),gpu_utilization_percent=int(p),compute_apps=apps.splitlines(),parents=parents,
 host_available_bytes=avail,targets_present=targets)))
""")


def main():
    scope, budget, _, req, ckp, prior = local()
    q = req["T8"]
    observed = core(q)
    assert observed["host"] == q["hostname"] and observed["uid"] == q["uid"] and observed["gpu"] == q["device"]
    assert observed["gpu_free_mib"] >= 20480 and not observed["compute_apps"]
    assert not any(observed["targets_present"].values())
    assert observed["host_available_bytes"] >= 12 * 2**30
    assert {k:v[0] for k,v in observed["parents"].items()} == q["parent_devices"]
    assert min(v[1] for v in observed["parents"].values()) >= 2 * 2**30
    inference = [{k:x[k] for k in ("path","bytes","sha256")} | dict(partial=x["partial_sha256"], **x["normalization"])
                 for x in scope["inference"]["inputs"]]
    train = [dict(path=x["remote_path"],bytes=x["bytes"],sha256=x["sha256"],
                  partial=x["d8_row_bytes_sha256"],implant=x["g8_row_bytes_sha256"]) for x in scope["training"]["cases"]]
    checks = {"inference": assets(inference, True), "training": []}
    for i in range(0, 8, 2):
        checks["training"].extend(assets(train[i:i+2], True, True))
    checks["checkpoints"] = {arm:assets([row], False)[0] for arm,row in ckp.items()}
    assert len({r["path"] for key in ("inference","training") for r in checks[key]}) == 11
    final = core(q)
    assert final["host"] == observed["host"] and final["gpu"] == observed["gpu"]
    assert not final["compute_apps"] and final["gpu_free_mib"] >= 20480 and not any(final["targets_present"].values())
    b = budget["budget_seconds"]
    assert WALL + 20 <= min(b["remaining_in_prediction_and_resource_operating_cap"], b["fold_c_headroom_on_accounted_worker_wall"])
    result = dict(status="FOLD_C_RESOURCE_READONLY_READY", scope_sha256=SCOPE_SHA, before=observed, after=final, **checks,
                  window=dict(prior_user_confirmations=prior, fold_C_original_window_seconds=b["fold_c_cap"],
                              prediction_resource_remaining_seconds=b["remaining_in_prediction_and_resource_operating_cap"],
                              hard_timeout_seconds=WALL, forced_termination_grace_seconds=20,
                              observed_idle=True, fresh_scheduler_reservation_verified=False),
                  remote_writes=0, model_calls=0, execution_authorized=False)
    out = HERE / "PV_MQ_MT_C_resource_readiness_v1.json"
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True); f.write("\n")
    print(json.dumps(dict(path=str(out),sha256=sha256(out.read_bytes()).hexdigest(),server=final,
                          inputs=11, checkpoints=checks["checkpoints"])))


if __name__ == "__main__":
    main()
