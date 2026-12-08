"""Independently recompute Fold C paired statistics from the saved scores."""

from collections import Counter, defaultdict
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np

HOME = Path(__file__).resolve().parent
OUT = HOME / "scored_once_v1"
ARMS = ("M8", "T8")
STAGES = ("coarse", "dense")
REQUEST_SHA = "e20e0e07a57c0e5e270e956a0f6d5809cfb9817e6df34b950c9365c261a58468"
COMPLETION_SHA = "cd512d51ec4384ade40df3f1796f7abc91b94aebb65c40d40149826c28eb9fe9"
AUTH_SHA = "aa4028f3aaf48d629cc25d6702aab7663866fcc44a6945f931b703dc2ae38bdf"
DIAGNOSTICS = ("train__001__bilateral", "train__003__bilateral")
DIRECTIONS = ("A1_to_pred", "pred_to_A2", "pred_to_G8", "G8_to_pred")
COUNT = dict(model_rows=210, coarse_rows=210, dense_rows=210, case_pairs=105, sources=21,
             bootstrap_replicates=2000, fixed_distance_records=8, new_forward=0, optimizer_steps=0)
MAX_ERROR = defaultdict(float)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, expected, length=None):
    b = path.read_bytes()
    need(digest(b) == expected and (length is None or len(b) == length), f"asset identity: {path}")
    return b


def asset(pin):
    return read(Path(pin["path"]), pin["sha256"], pin["bytes"])


def avg(data):
    return math.fsum(data) / len(data)


def compare(actual, expected, path, bucket):
    if isinstance(expected, dict):
        need(isinstance(actual, dict) and actual.keys() == expected.keys(), f"fields: {path}")
        for key, value in expected.items():
            compare(actual[key], value, f"{path}/{key}", bucket)
    elif isinstance(expected, list):
        need(isinstance(actual, list) and len(actual) == len(expected), f"array length: {path}")
        for index, (left, right) in enumerate(zip(actual, expected)):
            compare(left, right, f"{path}/{index}", bucket)
    elif isinstance(expected, float):
        need(type(actual) in (float, int) and math.isfinite(actual)
             and math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12), f"numeric: {path}: {actual} vs {expected}")
        MAX_ERROR[bucket] = max(MAX_ERROR[bucket], abs(actual - expected))
    else:
        need(type(actual) is type(expected) and actual == expected, f"exact value: {path}")


def metric_contract(key):
    coverage = ("Cover_at_" in key or "_cover_" in key or
                key.startswith(("pc_precision_", "pc_recall_", "pc_f_", "geo_a2_precision_")))
    if coverage or key in ("far20", "geo_far10", "geo_far20", "geo_far30"):
        return 100, "%", "pp", -1 if coverage else 1
    units = "mm²" if key.endswith("_mm2") else "mm" if key.endswith("_mm") else "ratio"
    need(units != "ratio" or key == "radius_gyration_ratio", f"unknown metric {key}")
    return 1, units, units, None if units == "ratio" else 1


def percentile(values, fraction):
    pos = (len(values) - 1) * fraction
    first = math.floor(pos)
    return float(values[first] + (pos - first) * (values[math.ceil(pos)] - values[first]))


def ci(draws):
    sorted_draws = sorted(draws)
    return [percentile(sorted_draws, p) for p in (.025, .975)]


def aggregate(values, bootstrap):
    # Use accurately summed case/source means and explicit linear interpolation.
    draws = [avg([values[i] for i in row]) for row in bootstrap]
    return dict(mean=avg(values), CI95=ci(draws), by_source=values)


def validate_rows(rows, roster, prediction_hashes):
    lookup = {}
    for i, r in enumerate(rows):
        case, arm = roster[i // 2], ARMS[i % 2]
        cid = case["case_id"]
        need((r["arm"], r["case_id"], r["source_id"]) == (arm, cid, case["source_id"])
             and r["prediction_sha256"] == prediction_hashes[f"{arm}__{cid}.npz"]
             and r["reference_sha256"] == case["reference"]["sha256"], "row lineage")
        need(set(r["stages"]) == set(STAGES), "one coarse and one dense score per arm and case")
        for stage in STAGES:
            m = r["stages"][stage]["metrics"]
            need(all(type(v) in (float, int) and math.isfinite(v) and v >= 0 for v in m.values()),
                 "finite nonnegative metrics")
            need(all(v <= 1 for k, v in m.items() if metric_contract(k)[1] == "%"), "fraction range")
            for legacy, standard in (("E_P95_mm", "geo_E_p95_mm"), ("J_P95_mm", "geo_J_p95_mm"),
                                     ("E_Cover_at_2", "geo_E_cover_2mm"), ("J_Cover_at_2", "geo_J_cover_2mm"),
                                     ("far20", "geo_far20"), ("reverse_A2_P95_mm", "geo_a2_rev_p95_mm")):
                compare(m[legacy], m[standard], f"{cid}/{arm}/{stage}/{legacy}", "aliases")
            for k, v in r["legacy"][stage].items():
                compare(m[k], v, f"{cid}/{arm}/{stage}/{k}", "aliases")
        d = r["stages"]["dense"]["metrics"]
        severe = d["E_P95_mm"] > 20 or d["J_Cover_at_2"] == 0
        need(r["legacy"]["severe_geometry"] is severe, "severe criterion")
        lookup[cid, arm] = r, severe
    need(len(rows) == len(lookup) == 210, "independent completeness")
    return lookup


def recompute(lookup, roster, sources, bootstrap):
    cases_by_source = defaultdict(list)
    pairs = []
    severe = {k: [] for k in ("M8", "T8", "new_T8", "rescued_T8", "common", "neither")}
    for r in roster:
        cid, src = r["case_id"], r["source_id"]
        a, flagged_m = lookup[cid, "M8"]
        b, flagged_t = lookup[cid, "T8"]
        cases_by_source[src].append(cid)
        raw, oriented = {}, {}
        for stage in STAGES:
            ma, mb = a["stages"][stage]["metrics"], b["stages"][stage]["metrics"]
            need(ma.keys() == mb.keys(), "paired metric roster")
            raw[stage], oriented[stage] = {}, {}
            for k in ma:
                scale, _, _, direction = metric_contract(k)
                diff = (mb[k] - ma[k]) * scale
                raw[stage][k] = diff
                if direction is not None:
                    oriented[stage][k] = direction * diff
        pairs.append(dict(case_id=cid, source_id=src, severe=dict(M8=flagged_m, T8=flagged_t),
                          raw_T8_minus_M8=raw, oriented_T8_minus_M8=oriented))
        for arm, flagged in zip(ARMS, (flagged_m, flagged_t)):
            if flagged:
                severe[arm].append(cid)
        severity = {(True, True): "common", (False, False): "neither",
                    (True, False): "rescued_T8", (False, True): "new_T8"}
        severe[severity[flagged_m, flagged_t]].append(cid)

    need(sorted(cases_by_source) == sources and {len(ids) for ids in cases_by_source.values()} == {5},
         "exact source population")
    paired = {r["case_id"]: r for r in pairs}
    absolute, diffs = {}, {}
    for stage in STAGES:
        absolute[stage], diffs[stage] = {}, {}
        for k in pairs[0]["raw_T8_minus_M8"][stage]:
            factor, unit, delta_unit, direction = metric_contract(k)
            absolute[stage][k] = {"unit": unit}
            for arm in ARMS:
                vals = [factor * avg([lookup[cid, arm][0]["stages"][stage]["metrics"][k]
                                      for cid in cases_by_source[src]]) for src in sources]
                absolute[stage][k][arm] = dict(cases=105, sources=21, **aggregate(vals, bootstrap))
            raw = [avg([paired[cid]["raw_T8_minus_M8"][stage][k] for cid in cases_by_source[src]]) for src in sources]
            vals = raw if direction is None else [direction * d for d in raw]
            leave = [avg(vals[:i] + vals[i+1:]) for i in range(len(vals))]
            diffs[stage][k] = dict(unit=delta_unit, raw_T8_minus_M8=aggregate(raw, bootstrap),
                                   oriented_T8_minus_M8=(None if direction is None else
                                                         dict(improved_sources=sum(v < 0 for v in vals),
                                                              **aggregate(vals, bootstrap))),
                                   leave_one_source_means=leave, leave_one_source_range=[min(leave), max(leave)])
    return pairs, dict(source_ids=sources, absolute=absolute, differences=diffs,
                       severe_case_ids=severe, severe_counts={k: len(v) for k, v in severe.items()},
                       intervals="descriptive source bootstrap with the same frozen 2000 draw table")


def audit_vectors(path, lookup):
    with np.load(path, allow_pickle=False) as file:
        expected = {f"{arm}__{cid}__{stage}__{d}" for arm in ARMS for cid in DIAGNOSTICS
                    for stage in STAGES for d in DIRECTIONS}
        need(len(file.files) == len(expected) == 32 and set(file.files) == expected, "fixed vector membership")
        for cid in DIAGNOSTICS:
            for arm in ARMS:
                for stage, n in zip(STAGES, (256, 8192)):
                    fwd, rev, pc_out, pc_in = [file[f"{arm}__{cid}__{stage}__{d}"] for d in DIRECTIONS]
                    need(all(x.dtype == np.float64 and x.ndim == 1 and len(x) and np.isfinite(x).all()
                             and (x >= 0).all() for x in (fwd, rev, pc_out, pc_in)), "fixed distance vectors")
                    need(len(rev) == len(pc_out) == n and len(pc_in) == 8192, "fixed point counts")
                    m = lookup[cid, arm][0]["stages"][stage]["metrics"]
                    compare(m["pc_cd_l1_mm"], float((pc_out.mean() + pc_in.mean()) / 2), cid, "fixed_vectors")
                    compare(m["pc_cd_l2_mm2"], float((np.mean(pc_out**2) + np.mean(pc_in**2)) / 2), cid, "fixed_vectors")
                    compare(m["far20"], float(np.mean(rev > 20)), cid, "fixed_vectors")
                    compare(m["reverse_A2_P95_mm"], float(np.sort(rev)[math.ceil(.95 * n)-1]), cid, "fixed_vectors")


def main():
    q = json.loads(read(HOME / "PV_MQ_MT_C_native210_CPU_scoring_request_v1.json", REQUEST_SHA))
    auth = json.loads(read(HOME / "PV_MQ_MT_C_native210_CPU_scoring_authorization_v1.json", AUTH_SHA))
    done = json.loads(read(OUT / "completion.json", COMPLETION_SHA))
    need(auth == dict(schema=q["schema"] + "_AUTHORIZATION", request_sha256=REQUEST_SHA,
                      explicit_user_authorization=True) and done["request_sha256"] == REQUEST_SHA
         and done["status"] == "COMPLETE_PENDING_READONLY_AUDIT" and done["counts"] == q["counts"] == COUNT,
         "single authorized completion")
    payload = {name: read(OUT / name, pin["sha256"], pin["bytes"]) for name, pin in done["files"].items()}
    need(set(payload) == {"attempt_started.json", "fixed_distance_vectors.npz", "model_scores.jsonl",
                          "paired_cases.json", "source_summary.json"} and
         {x.name for x in OUT.iterdir()} == set(payload) | {"completion.json"}, "exact scored inventory")
    need(json.loads(payload["attempt_started.json"]) ==
         dict(request_sha256=REQUEST_SHA, automatic_retry=False), "single attempt marker")
    pred = json.loads(asset(q["prediction_audit"]))
    scope = json.loads(asset(q["prediction_scope"]))
    roster = json.loads(asset(q["case_index"]))["cases"]
    need(len(roster) == len({r["case_id"] for r in roster}) == 105
         and [r["case_id"] for r in roster] == scope["cases"]
         and dict(Counter(r["source_id"] for r in roster)) == pred["cases_by_source"]
         and all(r["fold"] == "C" for r in roster), "frozen 105 case roster")
    bootstrap = np.load(io.BytesIO(asset(q["bootstrap_indices"])), allow_pickle=False)
    need(bootstrap.shape == (2000, 21) and bootstrap.dtype == np.int64
         and bootstrap.min() >= 0 and bootstrap.max() < 21, "bootstrap table")
    rows = [json.loads(line) for line in payload["model_scores.jsonl"].splitlines()]
    need(len(rows) == 210, "expected model rows")
    lookup = validate_rows(rows, roster, {r["name"]: r["sha256"] for r in pred["archive_members"]})
    paired, summary = recompute(lookup, roster, q["source_ids"], bootstrap.tolist())
    compare(json.loads(payload["paired_cases.json"]), paired, "paired_cases", "pairs")
    compare(json.loads(payload["source_summary.json"]), summary, "source_summary", "source_summary")
    audit_vectors(OUT / "fixed_distance_vectors.npz", lookup)

    receipt = dict(status="PV_MQ_MT_C_NATIVE210_CPU_SCORE_FORMAL_READONLY_FREEZE_AUDIT_PASS",
                   request_sha256=REQUEST_SHA, completion_sha256=COMPLETION_SHA, authorization_sha256=AUTH_SHA,
                   prediction_audit_sha256=q["prediction_audit"]["sha256"], script_sha256=digest(Path(__file__).read_bytes()),
                   case_index_sha256=q["case_index"]["sha256"], bootstrap_sha256=q["bootstrap_indices"]["sha256"],
                   counts=COUNT, files=done["files"],
                   stage_metric_counts={s:len(summary["absolute"][s]) for s in STAGES},
                   fixed_vector_arrays=32, numeric_tolerance={"abs":1e-12,"relative":1e-12},
                   max_abs_difference=dict(MAX_ERROR), severe_counts=summary["severe_counts"],
                   severe_case_ids=summary["severe_case_ids"],
                   source_summary_recomputed=summary,
                   recomputation="from frozen case scores using independent source pooling and linear percentile interpolation",
                   scoring_runs_added=0, formal_gate_executed=False)
    path = HOME / "PV_MQ_MT_C_native210_CPU_scoring_formal_freeze_audit_v1.json"
    with path.open("x", encoding="utf8", newline="\n") as f:
        json.dump(receipt, f, sort_keys=True, allow_nan=False, ensure_ascii=False)
        f.write("\n")
    print(json.dumps(dict(receipt_sha256=digest(path.read_bytes()), counts=COUNT,
                          stage_metrics=receipt["stage_metric_counts"], max_abs_difference=dict(MAX_ERROR),
                          severe_counts=summary["severe_counts"])))


if __name__ == "__main__":
    main()
