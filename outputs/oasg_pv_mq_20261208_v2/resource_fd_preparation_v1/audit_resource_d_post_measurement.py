"""Independently audit Fold D resource rows and apply the frozen resource gate."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
DATA = HERE / "post_measurement_freeze_audit_v1"
REQUEST_SHA = "4c52fbdf73e21f1f537cf9a160e57e6ed3f63a45e4ac18eb5c112e13e18ec045"
READBACK_SHA = "42ebe53f18d9da760d627d5dc68fe7eb83de42efb2ebd97a14e381bd33410c1d"
QUALITY_SHA = "62688d420844375f9f541a41c53cc8eeb28f40c0e91b9b5ba298f30998495b12"
PLAN_SHA = "da10c81ac612966b3d5da77dfcbbb8b8199f44666333ed4a7bbcb42f96438cf9"
ARMS = ("M8", "T8")
SAMPLES = {"NET-HOT": (30, 100), "E2E-WARM": (10, 30), "F+B": (5, 20), "TRAIN-STEP": (5, 20)}
MEMORY = ("base_allocated", "base_reserved", "peak_allocated", "peak_reserved", "added_allocated", "added_reserved")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def raw(path, digest, size=None):
    data = path.read_bytes()
    need(sha256(data).hexdigest() == digest and (size is None or len(data) == size), str(path))
    return data


def quantile(values, p):
    return sorted(values)[math.ceil(len(values) * p) - 1]


def stats(rows):
    metrics = {"host": "host_ms"}
    if rows[0]["cuda_ms"] is not None:
        metrics["cuda"] = "cuda_ms"
    if rows[0]["phase"] == "COLD":
        metrics.update({k: k for k in ("parent_subprocess_wall_ms", "runtime_setup_ms", "construction_ms",
                                       "checkpoint_read_load_verify_ms", "input_and_model_h2d_ms")})
    return dict(n=len(rows), ms={label: dict(P50=quantile([r[key] for r in rows], .5),
                                            P95=quantile([r[key] for r in rows], .95))
                                 for label, key in metrics.items()},
                max_bytes={key: max(r[key] for r in rows) for key in MEMORY})


def measure_schedule(q):
    result = []
    for i, case in enumerate(q["cases"]):
        for arm in (ARMS if i % 2 == 0 else ARMS[::-1]):
            result.append(("COLD", arm, case, None, None, None))
    for case, session, arms in q["schedule"]:
        for phase in ("NET-HOT", "E2E-WARM"):
            warm, official = SAMPLES[phase]
            for arm in arms:
                result.extend((phase, arm, case, session, i, i <= warm) for i in range(1, warm + official + 1))
    for phase in ("F+B", "TRAIN-STEP"):
        warm, official = SAMPLES[phase]
        for arm in ARMS:
            result.extend((phase, arm, None, None, i, i <= warm) for i in range(1, warm + official + 1))
    return result


def audit_dispatch(done):
    prefix = ["base_model.encoder.blocks.blocks." + str(i) + ".attn.mixer" for i in range(6)]
    prefix += [f"base_model.decoder.blocks.{i}.{k}" for i in range(8) for k in ("self_ssm", "cond_ssm")]
    m = done["dispatch"]["M8"]
    t = done["dispatch"]["T8"]
    need(any("mamba" in x.lower() or "selective_scan" in x.lower() for x in m["events"])
         and any("_scaled_dot_product_" in x for x in t["events"]), "actual profiler-backed backend")
    for arm, record in zip(ARMS, (m, t)):
        expected = Counter({p: 2 if arm == "M8" and not p.endswith("cond_ssm") else 1 for p in prefix})
        need(Counter(r["location"] for r in record["calls"]) == expected, "mixer inventory")
        for r in record["calls"]:
            cond = r["location"].endswith("cond_ssm")
            length = 512 if cond else 256
            need(r["shape"] == [1, length, 384] and r["dtype"] == "torch.float32"
                 and len(r["stride"]) == 3 and all(s > 0 for s in r["stride"])
                 and r["causal"] is (None if arm == "M8" else cond), "mixer tensor and mask")
    need(not m["sdpa_calls"] and len(t["sdpa_calls"]) == 22, "actual T8 SDPA calls")
    for r, s in zip(t["calls"], t["sdpa_calls"], strict=True):
        need(s["q_shape"] == [1, 6, r["shape"][1], 64] and s["dtype"] == r["dtype"]
             and r["causal"] is s["causal"] and
             all(len(s[k]) == 4 and s[k][-1] == 1 for k in ("q_stride", "k_stride", "v_stride")), "SDPA details")


def audit_rows(rows, q):
    expected = measure_schedule(q)
    need(len(rows) == len(expected) == 2146, "all measurement rows")
    groups = defaultdict(list)
    sessions = defaultdict(list)
    bound = q["limits"]["peak_reserved_bytes"]
    for row, schedule in zip(rows, expected, strict=True):
        phase, arm, case, session, _, warmup = schedule
        keys = ("phase", "arm", "case_id", "session", "index", "warmup")
        need(tuple(row.get(k) for k in keys) == schedule, "frozen schedule and warmup identity")
        a, r, ap, rp, ad, rd = (row[k] for k in MEMORY)
        need(all(type(x) is int and x >= 0 for x in (a, r, ap, rp, ad, rd)) and a <= r
             and a <= ap <= rp <= bound and r <= rp and ad == ap - a and rd == rp - r, "allocator bounds")
        need(math.isfinite(row["host_ms"]) and row["host_ms"] > 0, "valid wall measurement")
        if phase in ("NET-HOT", "COLD"):
            need(math.isfinite(row["cuda_ms"]) and row["cuda_ms"] > 0, "valid CUDA event")
        else:
            need(row["cuda_ms"] is None, "host timing boundary")
        if phase == "COLD":
            need(all(math.isfinite(row[k]) and row[k] > 0 for k in ("runtime_setup_ms", "construction_ms",
                     "checkpoint_read_load_verify_ms", "input_and_model_h2d_ms", "parent_subprocess_wall_ms")),
                 "cold components")
        if phase in ("F+B", "TRAIN-STEP"):
            updating = phase == "TRAIN-STEP"
            need(row["updated_disposable_copy"] is updating and math.isfinite(row["loss"]) and row["loss"] > 0
                 and (math.isfinite(row["clip_norm"]) and row["clip_norm"] >= 0 if updating
                      else row["clip_norm"] is None), "training copy and loss")
        if not warmup:
            groups[phase, arm].append(row)
            if session is not None:
                sessions[phase, arm, case, session].append(row)
    expected_n = {"COLD": 3, "NET-HOT": 600, "E2E-WARM": 180, "F+B": 20, "TRAIN-STEP": 20}
    need(all(len(groups[ph, a]) == n for ph, n in expected_n.items() for a in ARMS), "formal denominators")
    return groups, sessions


def gate(overall, per_case, stability):
    mh, th = (overall["NET-HOT"][a] for a in ARMS)
    me, te = (overall["E2E-WARM"][a] for a in ARMS)
    mt, tt = (overall["TRAIN-STEP"][a] for a in ARMS)
    ratios = dict(
        net_p50=th["ms"]["cuda"]["P50"] / mh["ms"]["cuda"]["P50"],
        net_p95=th["ms"]["cuda"]["P95"] / mh["ms"]["cuda"]["P95"],
        net_allocated=th["max_bytes"]["peak_allocated"] / mh["max_bytes"]["peak_allocated"],
        net_reserved=th["max_bytes"]["peak_reserved"] / mh["max_bytes"]["peak_reserved"],
        e2e_p50=te["ms"]["host"]["P50"] / me["ms"]["host"]["P50"],
        train_step_p50=tt["ms"]["host"]["P50"] / mt["ms"]["host"]["P50"],
        train_step_allocated=tt["max_bytes"]["peak_allocated"] / mt["max_bytes"]["peak_allocated"],
        train_step_reserved=tt["max_bytes"]["peak_reserved"] / mt["max_bytes"]["peak_reserved"],
    )
    guards = {k: dict(value=ratios[k], upper=1.10, passed=ratios[k] <= 1.10) for k in
              ("net_p50", "net_allocated", "net_p95", "net_reserved", "e2e_p50", "train_step_p50",
               "train_step_allocated")}
    case_ratios = {}
    for case, arms in per_case["NET-HOT"].items():
        m, t = (arms[a] for a in ARMS)
        case_ratios[case] = dict(net_p50=t["ms"]["cuda"]["P50"] / m["ms"]["cuda"]["P50"],
                                net_allocated=t["max_bytes"]["peak_allocated"] / m["max_bytes"]["peak_allocated"])
    primary = {k: dict(value=ratios[k], upper=limit, passed=ratios[k] <= limit
                       and all(r[k] < 1 for r in case_ratios.values())) for k, limit in
               (("net_p50", .85), ("net_allocated", .80))}
    max_net = max(v["relative_p50_difference"] for v in stability["NET-HOT"])
    stable = max_net <= .10
    passed = stable and any(r["passed"] for r in primary.values()) and all(r["passed"] for r in guards.values())
    return dict(status="PASS" if passed else "NO_PASS" if stable else "RESOURCE_NOT_ESTABLISHED_SESSION_DRIFT",
                passed=passed, ratios=ratios, per_case_ratios=case_ratios, primary=primary,
                guard_1p10=guards, max_NET_cross_session_relative_diff=max_net, NET_stability_passed=stable)


def main():
    q = json.loads(raw(HERE / "PV_MQ_MT_D_resource_request_v1.json", REQUEST_SHA))
    plan, = HERE.parent.glob("*正式实验计划书*v2.md")
    raw(plan, PLAN_SHA)
    quality = json.loads(raw(HERE.parent / "native_mt210_preparation_v1/cpu_scoring_preparation_v1"
                                      / "PV_MQ_MT_D_preregistered_quality_decision_v1.json", QUALITY_SHA))
    readback = json.loads(raw(DATA / "server_readback_v1.json", READBACK_SHA))
    need(readback["status"] == "VERIFIED_DOWNLOAD" and readback["checkpoints_verified"] == 2
         and readback["process_state"] in (None, "Z") and readback["remote_writes"] == 0, "server readback")
    files = {n: raw(DATA / n, p["sha256"], p["bytes"]) for n, p in readback["files"].items()}
    done = json.loads(files["completion.json"])
    attempt = json.loads(files["attempt.json"])
    need(done["status"] == "COMPLETE_PENDING_READONLY_AUDIT" and not done.get("error")
         and done["request_sha256"] == attempt["request_sha256"] == REQUEST_SHA
         and attempt["automatic_retry"] is False and done["rng"]["rng_restored"] is True
         and done["measurements_sha256"] == sha256(files["measurements.jsonl"]).hexdigest()
         and 0 < done["wall_seconds"] + q["prior_prediction_seconds"] <= 3600
         and done["wall_seconds"] < q["limits"]["wall_s"], "completion and single attempt")
    need(done["saved_train_wall_seconds"] == q["saved_train_wall_seconds"]
         and done["readiness"]["reused_assets"] == 72
         and all(done["readiness"]["gpu"][k] == v for k, v in q["device"].items()), "device and training lineage")
    for arm in ARMS:
        same = done["training_copies"][f"F+B:{arm}"]
        updated = done["training_copies"][f"TRAIN-STEP:{arm}"]
        initial = q["checkpoints"][arm]["state_sha256"]
        need(done["calls_by_arm"][arm] == q["per_arm_calls"]
             and same["final_copy_state"] == initial and same["restored_optimizer_slots"] == 0
             and re.fullmatch("[a-f0-9]{64}", updated["final_copy_state"]) and updated["final_copy_state"] != initial
             and updated["restored_optimizer_slots"] == q["optimizer_slots"][arm], "training copy evidence")
    audit_dispatch(done)
    rows = [json.loads(line) for line in files["measurements.jsonl"].splitlines()]
    groups, session_groups = audit_rows(rows, q)
    overall = {p: {a: stats(groups[p, a]) for a in ARMS} for p in ("COLD", *SAMPLES)}
    per_session, per_case, stability = {}, {}, {}
    for phase, basis in (("NET-HOT", "cuda"), ("E2E-WARM", "host")):
        per_session[phase], per_case[phase], stability[phase] = {}, {}, []
        for case in q["cases"]:
            per_session[phase][case], per_case[phase][case] = {}, {}
            for arm in ARMS:
                s1, s2 = (session_groups[phase, arm, case, i] for i in (1, 2))
                values = [stats(s1), stats(s2)]
                per_session[phase][case][arm] = values
                per_case[phase][case][arm] = stats(s1 + s2)
                x, y = [v["ms"][basis]["P50"] for v in values]
                stability[phase].append(dict(case=case, arm=arm, relative_p50_difference=abs(x-y)/((x+y)/2)))
    r = gate(overall, per_case, stability)
    tq, mq = quality["directions"]
    need(tq["candidate"] == "T8" and mq["candidate"] == "M8", "quality direction")
    value_r = tq["QNI"]["passed"] and r["passed"]
    receipt = dict(status="RESOURCE_FORMAL_READONLY_FREEZE_AUDIT_PASS", request_sha256=REQUEST_SHA,
                   quality_sha256=QUALITY_SHA, plan_sha256=PLAN_SHA, readback_sha256=READBACK_SHA,
                   all_rows=len(rows), phase_formal_stats=overall, per_case=per_case, per_session=per_session,
                   stability=stability, R_T8_given_M8=r, QNI_T8_given_M8=tq["QNI"]["passed"],
                   VALUE_R_T8=value_r, VALUE_Q_M8=False if not mq["QWIN"]["passed"] else None,
                   next_stage="Prepare Fold C paired confirmation" if value_r and not mq["QWIN"]["passed"]
                   else "Do not advance on this resource evidence", terminal=done,
                   measured_official_basis="NET CUDA events, E2E and training synchronized wall, nearest rank; warmups excluded",
                   remote_writes=0, extra_measurement_calls=0)
    target = DATA / "PV_MQ_MT_D_resource_formal_freeze_audit_and_value_v1.json"
    with target.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(receipt, stream, sort_keys=True, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
    print(json.dumps(dict(receipt_sha256=sha256(target.read_bytes()).hexdigest(), value_r=value_r, R=r,
                          rows=len(rows)), ensure_ascii=False))


if __name__ == "__main__":
    main()
