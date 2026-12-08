"""Recompute Fold C resource statistics from the original measurement rows."""

from hashlib import sha256
import json
import re
import sys

from freeze_resource_c_request import HERE, MQ, REQUEST, encode, write
from install_resource_c_once import FOLDER, PREFIX, REQUEST_SHA

sys.path.insert(0, str(MQ / "resource_fd_preparation_v1"))
from audit_resource_d_post_measurement import ARMS, PLAN_SHA, SAMPLES, audit_dispatch, audit_rows, gate, need, raw, stats

DATA = HERE / "post_measurement_freeze_audit_v1"
OBSERVATION = FOLDER / (PREFIX + "_single_launch_terminal_observation_v1.json")
QUALITY_SHA = "82402270cf7d31e7c6692b0b3f8d7bcbd1b1c9b7eca1dd06b5e95481bc016e4c"
LAUNCH_SHA = "b4466a9d644415fd703b2fac0258861da8eb8fe3e99f716375a7ae397d336d83"


def summarize(groups, session_groups, cases):
    overall = {phase: {arm: stats(groups[phase, arm]) for arm in ARMS} for phase in ("COLD", *SAMPLES)}
    per_session, per_case, stability = {}, {}, {}
    for phase, basis in (("NET-HOT", "cuda"), ("E2E-WARM", "host")):
        per_session[phase], per_case[phase], stability[phase] = {}, {}, []
        for case in cases:
            per_session[phase][case], per_case[phase][case] = {}, {}
            for arm in ARMS:
                a, b = (session_groups[phase, arm, case, i] for i in (1,2))
                values = [stats(a), stats(b)]
                per_session[phase][case][arm] = values
                per_case[phase][case][arm] = stats(a + b)
                x, y = [v["ms"][basis]["P50"] for v in values]
                stability[phase].append(dict(case=case,arm=arm,relative_p50_difference=abs(x-y)/((x+y)/2)))
    return overall, per_session, per_case, stability


def main():
    q = json.loads(raw(HERE / REQUEST, REQUEST_SHA))
    plan, = MQ.glob("*正式实验计划书*v2.md")
    raw(plan, PLAN_SHA)
    quality_path = MQ / "native_mt210_foldc_preparation_v1/cpu_scoring_preparation_v1/PV_MQ_MT_C_preregistered_quality_decision_v1.json"
    quality = json.loads(raw(quality_path, QUALITY_SHA))
    t, m = quality["directions"]
    need(t["candidate"] == "T8" and m["candidate"] == "M8" and quality["plan_sha256"] == PLAN_SHA, "quality lineage")
    readback_path = DATA / "server_readback_v1.json"
    readback_bytes = raw(readback_path, "792bd2c1510601dd35297c27d16c48e7b97e11f618f446895699f1a6496d99bf")
    readback = json.loads(readback_bytes)
    need(readback["status"] == "VERIFIED_DOWNLOAD" and readback["checkpoints_verified"] == 2
         and readback["launch_sha256"] == LAUNCH_SHA and readback["host"] == q["hostname"]
         and all(readback[k] in (None,"Z") for k in ("process_state","worker_state"))
         and readback["remote_writes"] == 0, "read-only server readback")
    for arm,pin in q["checkpoints"].items():
        need(readback["checkpoints"][arm] == {k:pin[k] for k in ("path","bytes","sha256")}, "terminal checkpoint unchanged")
    need(set(readback["files"]) == {"attempt.json","completion.json","measurements.jsonl"}, "complete file inventory")
    f = {name: raw(DATA / name,p["sha256"],p["bytes"]) for name,p in readback["files"].items()}
    done, attempt = json.loads(f["completion.json"]), json.loads(f["attempt.json"])
    o_raw = OBSERVATION.read_bytes()
    observation = json.loads(o_raw)
    need(observation["observation"]["completion"] == done and observation["observation"]["attempt"] == attempt
         and not observation["observation"]["alive"], "terminal receipt readback")
    need(done["status"] == "COMPLETE_PENDING_READONLY_AUDIT" and not done.get("error")
         and done["request_sha256"] == attempt["request_sha256"] == REQUEST_SHA
         and attempt["owner_pid"] == readback["owner_pid"] and attempt["automatic_retry"] is False
         and done["rng"]["rng_restored"] is True and done["measurements_sha256"] == sha256(f["measurements.jsonl"]).hexdigest()
         and 0 < done["wall_seconds"] < q["limits"]["wall_s"]
         and done["wall_seconds"] + q["prior_prediction_seconds"] <= 3600, "completion, RNG and resource budget")
    need(done["saved_train_wall_seconds"] == q["saved_train_wall_seconds"] and done["readiness"]["reused_assets"] == 72
         and done["readiness"]["gpu"]["free_mib"] >= q["limits"]["min_gpu_free_mib"]
         and done["readiness"]["host_available_bytes"] >= q["limits"]["min_host_available_bytes"]
         and all(done["readiness"]["gpu"][k] == v for k,v in q["device"].items()), "device, resources and training lineage")
    for arm in ARMS:
        same = done["training_copies"][f"F+B:{arm}"]
        updated = done["training_copies"][f"TRAIN-STEP:{arm}"]
        initial = q["checkpoints"][arm]["state_sha256"]
        need(done["calls_by_arm"][arm] == q["per_arm_calls"] and same["final_copy_state"] == initial
             and same["restored_optimizer_slots"] == 0 and re.fullmatch("[a-f0-9]{64}", updated["final_copy_state"])
             and updated["final_copy_state"] != initial and updated["restored_optimizer_slots"] == q["optimizer_slots"][arm],
             "per-arm counts and isolated training copies")
    audit_dispatch(done)
    rows = [json.loads(line) for line in f["measurements.jsonl"].splitlines()]
    groups, session_groups = audit_rows(rows, q)
    need(len(rows) == observation["observation"]["rows"], "all rows present")
    overall, per_session, per_case, stability = summarize(groups, session_groups, q["cases"])
    r = gate(overall, per_case, stability)
    tqni = t["QNI"]["passed"]
    result = dict(status="RESOURCE_FORMAL_READONLY_FREEZE_AUDIT_PASS",request_sha256=REQUEST_SHA,
                  quality_sha256=QUALITY_SHA,plan_sha256=PLAN_SHA,readback_sha256=sha256(readback_bytes).hexdigest(),
                  observation_sha256=sha256(o_raw).hexdigest(),file_pins=readback["files"],
                  all_rows=len(rows),phase_formal_stats=overall,per_case=per_case,per_session=per_session,
                  stability=stability,R_T8_given_M8=r,QNI_T8_given_M8=tqni,VALUE_R_T8=tqni and r["passed"],
                  terminal=done,remote_writes=0,extra_measurement_calls=0,
                  measured_official_basis="NET CUDA events, E2E and training synchronized wall, nearest rank; warmups excluded")
    target = DATA / "PV_MQ_MT_C_resource_formal_freeze_audit_and_value_v1.json"
    write(target,encode(result))
    print(json.dumps(dict(receipt=str(target),receipt_sha256=sha256(target.read_bytes()).hexdigest(),
                          gate=r,value_r=result["VALUE_R_T8"],overall=overall)))


if __name__ == "__main__":
    main()
