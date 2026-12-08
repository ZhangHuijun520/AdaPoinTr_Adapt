"""Freeze PV-MQ Fold D's paired resource request after CPU and remote checks."""

import io
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
MQ = HERE.parent
sys.path.insert(0, str(MQ / "native_mt210_preparation_v1"))
import freeze_native210_request as native
import pv_mq_resource_d_once as w

QUALITY_SHA = "62688d420844375f9f541a41c53cc8eeb28f40c0e91b9b5ba298f30998495b12"
PRED_SHA = "93cb55c6bcd386f12556f8f36baf28e5a74fd8f219b3a4e96e4413dd3bed4f1c"
PLAN_SHA = "da10c81ac612966b3d5da77dfcbbb8b8199f44666333ed4a7bbcb42f96438cf9"


def build():
    old_path = native.P0 / "PV_MQ_P0_CUDA_request_v1.json"
    prior = json.loads((native.INFER / "PV_MQ_P0_INFERENCE_request_v1.json").read_bytes())
    old = native.frozen(old_path, prior["p0_request"]["sha256"])
    pair, checkpoints = native.lineage()
    base = MQ / "native_mt210_preparation_v1"
    decision = native.frozen(base / "cpu_scoring_preparation_v1/PV_MQ_MT_D_preregistered_quality_decision_v1.json", QUALITY_SHA)
    pred = native.frozen(base / "PV_MQ_MT_D_native210_formal_freeze_audit_v1.json", PRED_SHA)
    plan, = MQ.glob("*正式实验计划书*v2.md")
    w.need(w.sha(plan.read_bytes()) == PLAN_SHA and decision["plan_sha256"] == PLAN_SHA
           and decision["directions"][0]["QNI"]["passed"] and not decision["directions"][0]["QWIN"]["passed"],
           "frozen plan and quality admission")
    jdir = MQ / "j0_readonly_v1"
    jreceipt = json.loads((jdir / "PV_MQ_J0_readonly_receipt_v1.json").read_bytes())
    j0 = native.frozen(jdir / "PV_MQ_J0_candidate_contract_v1.json",
                       jreceipt["outputs"]["PV_MQ_J0_candidate_contract_v1.json"])
    jassets = native.frozen(jdir / "PV_MQ_J0_asset_manifest_v1.json",
                            jreceipt["outputs"]["PV_MQ_J0_asset_manifest_v1.json"])
    w.need(j0["resource_cases"] == list(w.CASES) and j0["p0_batch"] == [r["case_id"] for r in old["batch"]["cases"]],
           "J0 exact case and batch identity")
    m = native.frozen(MQ / "m8_d_training_preparation_v1/post_training_freeze_audit_v1/PV_MQ_M8_D_formal_freeze_audit_v1.json", native.M8_HASH)
    m_request = native.frozen(MQ / "m8_d_training_preparation_v1/PV_MQ_M8_D_request_v1.json", m["request_sha256"])
    rows = native.frozen(MQ / "foldd_pair_contract_v1/PV_MQ_FOLDD_training_rows_v1.json",
                         m_request["controls"]["rows"]["sha256"])
    if not isinstance(rows, list):
        raise ValueError("unexpected frozen training row format")
    by_id = {r["case_id"]: r for r in rows}
    order_path = MQ / "foldd_pair_contract_v1/PV_MQ_FOLDD_order_v1.json"
    order = native.frozen(order_path, pair["inputs"]["order_sha256"])
    for pin in old["batch"]["cases"]:
        r = by_id[pin["case_id"]]
        w.need(not r["br_ho_overlap"] and pin["sha256"] == r["sha256"] and pin["path"] == r["remote_path"]
               and pin["partial_sha256"] == r["d8_row_bytes_sha256"] and pin["target_sha256"] == r["g8_row_bytes_sha256"],
               "fixed batch8 training assets")
    point_pin = jassets["D/point_manifest"]
    manifest = Path(point_pin["path"]).read_bytes()
    w.need(w.sha(manifest) == point_pin["sha256"], "J0 point manifest")
    point = {r["case_id"]: r for r in map(json.loads, manifest.splitlines())}
    inputs = []
    for cid in w.CASES:
        r = by_id[cid]
        w.need(cid in order["case_ids"] and not r["br_ho_overlap"] and r["source_id"] not in old["batch"]["sealed_sources"]
               and point[cid]["normalization_source"] == "defective_bbox", "resource case presence and role")
        inputs.append(dict(case_id=cid, path=r["remote_path"], bytes=r["bytes"], sha256=r["sha256"],
                           partial_sha256=r["d8_row_bytes_sha256"], normalization=point[cid]["normalization"]))
    t = native.frozen(MQ / "t8_d_training_preparation_v1/post_training_freeze_audit_v1/PV_MQ_T8_D_formal_freeze_audit_v1.json", native.T8_HASH)
    prediction_wall = pred["observation"]["completion"]["wall_seconds"]
    w.need(3300 + prediction_wall <= 3600, "existing Fold D inference plus resource budget")
    return dict(schema="PV_MQ_MT_D_RESOURCE_ONCE_V1", status="PENDING_EXPLICIT_AUTHORIZATION", automatic_retry=False,
                stage=w.STAGE, output=w.OUTPUT, fold="D", seed=w.SEED, arms=list(w.ARMS), cases=list(w.CASES),
                per_arm_calls=w.PER_ARM, updates_per_arm=25, schedule=w.expected_schedule(), input_precision="FP32",
                hostname=old["hostname"], uid=old["uid"], device=old["device"], python=old["python"],
                parent_devices=old["parent_devices"], batch=old["batch"], inputs=inputs,
                historical_train_request=old["historical_train_request"],
                p0_worker=prior["p0_worker"], p0_request=prior["p0_request"], checkpoints=checkpoints,
                construction=pair["initial_state"]["construction"], optimizer_slots=dict(
                    M8=m["final_checkpoint"]["optimizer_states"], T8=t["checkpoint_readback"]["optimizer_states"]),
                saved_train_wall_seconds=dict(M8=m["elapsed_seconds"], T8=t["elapsed_seconds"]),
                limits=dict(wall_s=3300, min_disk_bytes=2 * 2**30, min_gpu_free_mib=20480, max_rss_bytes=8 * 2**30,
                            min_host_available_bytes=12 * 2**30,
                            peak_reserved_bytes=math.floor(old["device"]["total_mib"] * .9) * 2**20),
                source_pins=dict(plan_sha256=PLAN_SHA, quality_sha256=QUALITY_SHA, prediction_sha256=PRED_SHA,
                                 m8_audit_sha256=native.M8_HASH, t8_audit_sha256=native.T8_HASH),
                cold_policy="fresh process with warm OS page cache after sequential checkpoint hash; no cache eviction",
                e2e_policy="CPU materialized world coordinate input, D-only FP64 normalization plus FP32 conversion, H2D, Native model, Q/P D2H",
                dispatch_policy="one separately logged eval diagnostic per arm; excluded from formal timings",
                prior_prediction_seconds=prediction_wall,
                payload={name: dict(native.record(HERE / name), path=w.STAGE + "/" + name) for name in (w.ENTRY, w.LAUNCH)})


def cpu(q):
    w.need(w.expected_schedule() == q["schedule"] and q["updates_per_arm"] * len(w.ARMS) == 50
           and sum(q["per_arm_calls"].values()) == 1074, "schedule/counts")
    event = type("FakeMem", (), {"ru_maxrss": 1})
    class Resource:
        RUSAGE_SELF = 0
        getrusage = staticmethod(lambda _: event)
    import time
    journal = w.Journal(io.StringIO(), q, Resource, time.monotonic())
    for arm in w.ARMS:
        for phase, count in w.PER_ARM.items():
            for _ in range(count):
                journal.claim(phase, arm)
            try:
                journal.claim(phase, arm)
            except ValueError as exc:
                w.need(str(exc) == "call budget", "intended overrun guard")
            else:
                raise ValueError("extra call accepted")
    with TemporaryDirectory(dir=HERE) as directory:
        path = Path(directory).resolve() / w.REQUEST
        sample = {**q, "stage": str(path.parent)}
        w.emit(path, sample)
        sha = w.sha(path.read_bytes())
        w.need(w.read_request(path, sha, str(path.parent)) == sample, "actual request parser")
        try:
            w.read_request(path, "0"*64, str(path.parent))
        except ValueError as exc:
            w.need("SHA256" in str(exc), "intended digest mismatch")
        else:
            raise ValueError("wrong digest accepted")
        data = path.parent / "data.npz"
        v = np.arange(8192 * 3, dtype=np.float32).reshape(-1, 3) / 8192
        np.savez(data, partial=v, implant=np.array([np.nan]))
        row = dict(path=str(data), partial_sha256=w.sha(v.tobytes()),
                   normalization=dict(center=[100., 120., 90.], scale=122.4))
        a, b, c, d = w.load_points(np, row)
        np.testing.assert_array_equal(a, w.normalize(np, b, c, d))
    return dict(status="CPU_CONTRACT_PASS", checked_slots=2 * sum(w.PER_ARM.values()),
                extra_slot_rejected=True, hash_mismatch_rejected=True, exact_cpu_input_replay=True, model_calls=0)


def remote(q):
    core = native.remote(f"""
import json,os,shutil,sys
from pathlib import Path
a=Path({q["p0_worker"]["path"]!r})
g={{'__name__':'p0_resource'}}
exec(compile(a.read_bytes(),str(a),'exec'),g)
pins={ [q[k] for k in ("p0_worker","p0_request","python")] + list(q["checkpoints"].values())!r}
for pin in pins:g['exact'](pin)
old=json.loads(Path(pins[1]['path']).read_bytes())
_,assets=g['collect_native_assets'](old)
assets+=[old['payload']['attention_8k.py'],old['batch']['order'],old['batch']['point_manifest']]
for r in assets:g['exact'](r)
targets={ [q["stage"],q["output"]]!r}
assert not any(os.path.lexists(t) for t in targets)
parents={{str(Path(t).parent):[Path(t).parent.stat().st_dev,shutil.disk_usage(Path(t).parent).free] for t in targets}}
p=Path('/sys/fs/cgroup/memory')
mem=int((p/'memory.limit_in_bytes').read_text())-int((p/'memory.usage_in_bytes').read_text())
print(json.dumps(dict(gpu=g['device'](old),parents=parents,host_available_bytes=mem,verified_core=len({{r['path'] for r in assets+pins}}),targets_absent=True)))
""")
    w.need(core["host_available_bytes"] >= q["limits"]["min_host_available_bytes"] and
           {p: a[0] for p, a in core["parents"].items()} == q["parent_devices"]
           and min(a[1] for a in core["parents"].values()) >= q["limits"]["min_disk_bytes"], "resource readiness")
    pts = []
    for records, batch in ((q["inputs"], False), (q["batch"]["cases"][:4], True), (q["batch"]["cases"][4:], True)):
        rows = native.remote(f"""
import hashlib,json,sys
from pathlib import Path
sys.path.append('/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages')
import numpy as np
cases={records!r}
batch={batch!r}
out=[]
for r in cases:
 p=Path(r['path']);b=p.read_bytes()
 assert p.resolve(strict=True)==p and len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
 with np.load(p,allow_pickle=False) as z:
  x=z['partial'];assert x.shape==(8192,3) and x.dtype==np.float32 and np.isfinite(x).all()
  assert hashlib.sha256(x.tobytes()).hexdigest()==r['partial_sha256']
  if batch:
   y=z['implant'];assert y.shape==(8192,3) and y.dtype==np.float32 and np.isfinite(y).all()
   assert hashlib.sha256(y.tobytes()).hexdigest()==r['target_sha256']
  else:
   c=np.array(r['normalization']['center']);s=r['normalization']['scale']
   assert np.array_equal(x,((x.astype(np.float64)*s+c-c)/s).astype(np.float32)),r['case_id']
 out.append(r['case_id'])
print(json.dumps(out))
""")
        w.need(rows == [r["case_id"] for r in records], "exact resource rows")
        pts.extend(rows)
    return dict(core=core, exact_d8_and_batch_rows=pts, technical_model_calls=0, remote_writes=0)


def main():
    q = build()
    receipt = cpu(q)
    ready = remote(q)
    for name, value in (("PV_MQ_MT_D_resource_CPU_contract_v1.json", receipt),
                        ("PV_MQ_MT_D_resource_readiness_v1.json", ready)):
        path = HERE / name
        w.emit(path, value)
        q[name[:-5] + "_sha256"] = w.sha(path.read_bytes())
    request = HERE / w.REQUEST
    w.emit(request, q)
    digest = w.sha(request.read_bytes())
    print(json.dumps(dict(request_sha256=digest, cpu=receipt, server=ready)))


if __name__ == "__main__":
    main()
