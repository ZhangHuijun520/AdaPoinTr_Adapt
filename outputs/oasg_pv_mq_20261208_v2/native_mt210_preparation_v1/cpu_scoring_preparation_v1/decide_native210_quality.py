"""Read frozen Fold D results and record the two pre-registered quality decisions."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PLAN = ROOT.parents[1] / "OASG-PV_PV-MQ_正式实验计划书_2026-12-08_v2.md"
AUDIT = ROOT / "PV_MQ_MT_D_native210_CPU_scoring_formal_freeze_audit_v1.json"
PLAN_SHA = "da10c81ac612966b3d5da77dfcbbb8b8199f44666333ed4a7bbcb42f96438cf9"
AUDIT_SHA = "b739576795608a4e232271131e86f4b9c83ef5be635bc271adafb881a88970c6"
LIMITS = {"E_P95_mm": .5, "J_P95_mm": .5, "reverse_A2_P95_mm": .5, "pc_hd95_mm": .5,
          "E_Cover_at_2": 2., "J_Cover_at_2": 2., "pc_f_1mm": 2., "pc_f_2mm": 2.,
          "far20": .5, "pc_cd_l1_mm": .2}


def pinned(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen digest mismatch: {path}")
    return raw


def max_gate(value, threshold, *, strict=False):
    return dict(value=value, operator="<" if strict else "<=", threshold=threshold,
                passed=value < threshold if strict else value <= threshold)


def assess(summary, candidate, reference):
    direct = candidate == "T8"
    severe = summary["severe_case_ids"]
    new = sorted(set(severe[candidate]) - set(severe[reference]))
    deltas = summary["differences"]["dense"]
    absolute = summary["absolute"]["dense"]
    gates = {}
    for key, limit in LIMITS.items():
        row = deltas[key]["oriented_T8_minus_M8"]
        lo, hi = row["CI95"]
        value = row["mean"] if direct else -row["mean"]
        gates[key] = dict(**max_gate(value, limit), CI95=[lo, hi] if direct else [-hi, -lo],
                          oriented_unit=deltas[key]["unit"],
                          absolute_unit=absolute[key]["unit"],
                          candidate_absolute=absolute[key][candidate],
                          reference_absolute=absolute[key][reference])
    protection = dict(metrics=gates, severe_total=max_gate(len(severe[candidate]), len(severe[reference])),
                      candidate_only_severe=max_gate(len(new), 1), candidate_only_severe_ids=new,
                      case_denominator=105)
    protection["passed"] = all(sub["passed"] for sub in gates.values()) and all(
        protection[k]["passed"] for k in ("severe_total", "candidate_only_severe"))
    primary = gates["E_P95_mm"]
    source = deltas["E_P95_mm"]
    improved = sum((1 if direct else -1) * v < 0 for v in source["oriented_T8_minus_M8"]["by_source"])
    worst_leave = max(v if direct else -v for v in source["leave_one_source_means"])
    win = dict(P_SAFE=protection["passed"], mean=max_gate(primary["value"], -.5),
               interval_upper=max_gate(primary["CI95"][1], 0., strict=True),
               strict_improving_sources=dict(value=improved, denominator=21, operator=">=", threshold=16, passed=improved >= 16),
               worst_leave_one_source_mean=max_gate(worst_leave, 0., strict=True),
               CD_L1_nonincrease=max_gate(gates["pc_cd_l1_mm"]["value"], 0.))
    win["passed"] = win["P_SAFE"] and all(v["passed"] for k, v in win.items() if k != "P_SAFE")
    ni = dict(P_SAFE=protection["passed"], interval_upper=max_gate(primary["CI95"][1], .5))
    ni["passed"] = ni["P_SAFE"] and ni["interval_upper"]["passed"]
    return dict(candidate=candidate, reference=reference, P_SAFE=protection, QWIN=win, QNI=ni)


def main():
    pinned(PLAN, PLAN_SHA)
    audit = json.loads(pinned(AUDIT, AUDIT_SHA))
    if (audit["status"] != "PV_MQ_MT_D_NATIVE210_CPU_SCORE_FORMAL_READONLY_FREEZE_AUDIT_PASS"
            or audit["counts"]["case_pairs"] != 105 or audit["counts"]["sources"] != 21):
        raise ValueError("Incomplete Fold D scoring audit")
    summary = audit["source_summary_recomputed"]
    t = assess(summary, "T8", "M8")
    m = assess(summary, "M8", "T8")
    result = dict(plan_sha256=PLAN_SHA, score_audit_sha256=AUDIT_SHA, fold="D",
                  status="FOLD_D_QUALITY_DECISION_COMPLETE_RESOURCE_VALUE_PENDING",
                  directions=[t, m], severe_case_ids=summary["severe_case_ids"],
                  M8_drift_check=dict(E_P95=max_gate(summary["absolute"]["dense"]["E_P95_mm"]["M8"]["mean"],
                                                     8.087807971901557),
                                      severe=max_gate(len(summary["severe_case_ids"]["M8"]), 6)),
                  VALUE_Q_T8=False if not t["QWIN"]["passed"] else None,
                  VALUE_R_T8=None if t["QNI"]["passed"] else False,
                  next="Prepare paired Fold D terminal-checkpoint resource measurements under section 7.",
                  additional_predictions=0, additional_scoring=0)
    out = ROOT / "PV_MQ_MT_D_preregistered_quality_decision_v1.json"
    with out.open("x", encoding="utf8", newline="\n") as f:
        json.dump(result, f, indent=2, allow_nan=False, ensure_ascii=False)
        f.write("\n")
    print(hashlib.sha256(out.read_bytes()).hexdigest(), [(r["candidate"], *(r[k]["passed"] for k in ("P_SAFE", "QWIN", "QNI"))) for r in (t,m)])


if __name__ == "__main__":
    main()
