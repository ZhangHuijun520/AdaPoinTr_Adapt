"""Replay four Native groups and compute PV metrics with shared distances."""

import io
import json
import operator
from pathlib import Path
import sys
import tarfile
import time

import numpy as np

from m0_geometry_replay_v1 import BASE, OUTPUT, compare as compare_scalar, digest, exact, load_frozen_module


TAUS = (.5, 1., 2., 3., 5.)
STAGES = ("coarse", "dense")
ROOT = BASE.parent / "oasg_pv_metric_20261205_v2/m0_native_scored_v2"


def compare(actual, expected, path=""):
    if isinstance(expected, dict):
        assert set(actual) == set(expected), (path, set(actual) ^ set(expected))
        return max((compare(actual[k], v, f"{path}/{k}") for k, v in expected.items()), default=0.)
    if isinstance(expected, list):
        assert len(actual) == len(expected), path
        return max((compare(a, b, f"{path}/{i}") for i, (a, b) in enumerate(zip(actual, expected))), default=0.)
    return compare_scalar(actual, expected, path)


def distribution(d):
    ordered = np.sort(d)
    result = {f"p{p}_mm": float(ordered[(p * len(d) + 99)//100 - 1]) for p in (50, 90, 95, 99)}
    return dict(result, mean_mm=float(d.mean()), max_mm=float(ordered[-1]))


def coverage(d, cutoffs=TAUS, weights=None):
    inside = [d <= t for t in cutoffs]
    masses = [float(x.sum() if weights is None else weights[x].sum()) for x in inside]
    assert all(a <= b for a, b in zip(masses, masses[1:])), "nonmonotonic mass"
    return masses


def stage_metrics(points, ref, a2, gt, nearest, legacy):
    u, v = nearest(points, gt), nearest(gt, points)
    forward, reverse = nearest(ref["a_centers"], points), nearest(points, a2)
    if "CD_L1_mm" in legacy:
        assert (u.mean() + v.mean())/2 == legacy["CD_L1_mm"]
    pc_out, pc_in = distribution(u), distribution(v)
    pc = dict(pc_cd_l1_mm=float((u.mean()+v.mean())/2),
              pc_cd_l2_mm2=float(((u*u).mean()+(v*v).mean())/2),
              pc_hd95_mm=max(pc_out["p95_mm"], pc_in["p95_mm"]),
              pc_hd_mm=max(pc_out["max_mm"], pc_in["max_mm"]))
    for t, hits_u, hits_v in zip(TAUS, coverage(u), coverage(v)):
        p, r = hits_u/len(u), hits_v/len(v)
        pc[f"pc_precision_{t:g}mm"] = p
        pc[f"pc_recall_{t:g}mm"] = r
        pc[f"pc_f_{t:g}mm"] = 2*p*r/(p+r) if p+r else 0.
    j = ref["a_is_j"].astype(bool)
    regions = {}
    for label, mask in (("E", ~j), ("J", j), ("all", np.ones(len(j), bool))):
        d, w = forward[mask], ref["a_weights"][mask]
        assert len(w) and (w > 0).all()
        total = float(w.sum())
        masses = coverage(d, weights=w)
        order = np.argsort(d, kind="stable")
        cumulative = np.cumsum(w[order], dtype=np.float64)
        equivalents = {f"p{p}_mm": float(d[order[np.searchsorted(cumulative, p/100*cumulative[-1])]])
                       for p in (50, 90, 95, 99)}
        regions[label] = dict(area_mm2=total, covered_mm2=dict(zip(map(str, TAUS), masses)),
                              **equivalents, max_mm=float(d.max()))
        pc[f"geo_{label}_p95_mm"] = equivalents["p95_mm"]
        for t, mass in zip(TAUS, masses):
            pc[f"geo_{label}_cover_{t:g}mm"] = mass/total
    reverse_stats = distribution(reverse)
    pc["geo_a2_rev_p95_mm"] = reverse_stats["p95_mm"]
    for t, hits in zip(TAUS, coverage(reverse)):
        pc[f"geo_a2_precision_{t:g}mm"] = hits/len(reverse)
    for t, hits in zip((10., 20., 30.), coverage(reverse, (10., 20., 30.))):
        pc[f"geo_far{t:g}"] = (len(reverse)-hits)/len(reverse)
    assert pc["geo_far20"] == legacy["far20"]
    for label in ("E", "J"):
        assert pc[f"geo_{label}_p95_mm"] == legacy[f"{label}_P95_mm"]
        assert abs(pc[f"geo_{label}_cover_2mm"]-legacy[f"{label}_Cover_at_2"]) <= 1e-12
    return dict(metrics=pc, point_directions=dict(pred_to_gt=pc_out, gt_to_pred=pc_in),
                region_area=regions, reverse_distance=reverse_stats)


class WithSharedDistances:
    def __init__(self, metric):
        self.metric = metric
        self.cache = {}

    def nearest(self, query, target):
        key = (id(query), id(target))
        if key not in self.cache:
            value = self.metric.nearest(query, target)
            assert np.isfinite(value).all()
            self.cache[key] = (query, target, value)
        return self.cache[key][2]

    def __getattr__(self, name):
        return getattr(self.metric, name)


def compare_gates(g, summary):
    c, d = (summary["metrics"][s] for s in STAGES)
    severe = summary["severe_case_ids"]
    sf = g["dataset"] == "SkullFix"
    coarse_b, coarse_a = (c["far20"]["arm_mean"][x] for x in "BA")
    coarse_far = c["far20"]["delta_A_minus_B"]
    d_e = d["E_P95_mm"]
    gate_values = {
        "coarse_mechanism": [c["E_P95_mm"]["delta_A_minus_B"], coarse_far],
        "dense_benefit": [d_e["delta_A_minus_B"], d_e["improved_sources"]],
        "dense_interface": [d["J_P95_mm"]["delta_A_minus_B"], d["J_Cover_at_2"]["delta_A_minus_B"]],
        "dense_reverse_risk": [d["reverse_A2_P95_mm"]["delta_A_minus_B"], d["far20"]["delta_A_minus_B"]],
        "dense_severe_tail": [len(severe["A"]), len(severe["new"])],
        "uncertainty": [d_e["CI95"][1]],
    }
    results = {}
    for name, old in g["gate_groups"].items():
        rows = {}
        for (k, item), value in zip(old.items(), gate_values[name], strict=True):
            cmp = {"<=": operator.le, ">=": operator.ge, "<": operator.lt}[item["operator"]]
            passed = cmp(value, item["threshold"])
            assert abs(value-item["observed"]) <= 1e-8 and passed == item["passed"], (name, k, value, item)
            rows[k] = dict(item, observed=value, passed=passed)
        results[name] = rows
    assert (coarse_far <= -1 if coarse_b >= 2 else coarse_a <= 2 and coarse_far <= .25)
    assert d_e["improved_sources"] >= (60 if sf else 14)
    return results


def extended_summary(rows, source_ids, indices):
    subjects = {(x["case_id"], x["stage"], x["arm"]): x for x in rows}
    case_ids = list(dict.fromkeys(r["case_id"] for r in rows))
    assert len(subjects) == len(rows) == 4*len(case_ids)
    paired, summary = [], {}
    for stage in STAGES:
        by_source = {s: [] for s in source_ids}
        for cid in case_ids:
            a, b = (subjects[(cid, stage, arm)] for arm in "AB")
            assert a["source_id"] == b["source_id"]
            delta = {k: a["metrics"][k]-v for k,v in b["metrics"].items()}
            paired.append(dict(case_id=cid, source_id=a["source_id"], stage=stage, delta=delta))
            by_source[a["source_id"]].append((a["metrics"], b["metrics"], delta))
        keys = paired[-1]["delta"]
        summary[stage] = {}
        for k in keys:
            a, b, d = np.array([[np.mean([r[i][k] for r in values]) for i in range(3)]
                                for values in by_source.values()]).T
            leave = (d.sum()-d)/(len(d)-1)
            summary[stage][k] = dict(A=float(a.mean()), B=float(b.mean()), delta_A_minus_B=float(d.mean()),
                                     by_source=d.tolist(), CI95=np.percentile(d[indices].mean(1), [2.5, 97.5]).tolist(),
                                     leave_one_source_range=[float(leave.min()), float(leave.max())])
    return paired, summary


def run_group(name, group):
    start = time.monotonic()
    receipt = json.loads(exact(group["score_freeze"]))
    request_path, = Path(group["score_freeze"]["path"]).parent.glob("*CPU_scoring_execution_request_v1.json")
    raw = request_path.read_bytes()
    assert digest(raw) == receipt["request_sha256"]
    req = json.loads(raw)
    metric = load_frozen_module(req["implementation"]["geometry_metrics"])
    scorer = load_frozen_module(req["implementation"]["entry"])
    index = json.loads(exact(req["case_index"]))["cases"]
    outputs = {Path(x["path"]).name: x for x in receipt["files"]}
    old_rows = [json.loads(l) for l in exact(outputs["model_scores.jsonl"]).splitlines()]
    legacy_by_key = {(r["case_id"], r["arm"]): r for r in old_rows}
    assert len(legacy_by_key) == len(old_rows) == 2*len(index) == group["counts"]["model_rows"]
    bootstrap = np.load(io.BytesIO(exact(req["bootstrap_indices"])), allow_pickle=False)
    predictions = {}
    with tarfile.open(fileobj=io.BytesIO(exact(group["archive"])), mode="r:gz") as tar:
        for l in tar.extractfile("inference_manifest.jsonl").read().splitlines():
            info = json.loads(l)
            m = info["prediction"]
            data = tar.extractfile(m["name"]).read()
            assert len(data) == m["bytes"] and digest(data) == m["sha256"]
            key = (info["case_id"], info["variant"])
            assert key not in predictions and req["checkpoint_hashes"][key[1]] == info["checkpoint_sha256"]
            predictions[key] = (info, data)
    assert set(predictions) == set(legacy_by_key)
    sf_inputs = None
    if "input_manifest" in req:
        sf_inputs = {x["case_id"]: x["input"]["sha256"] for x in json.loads(exact(req["input_manifest"]))["cases"]}
    stage_rows, replayed = [], {}
    max_error = 0.
    base_endpoint = scorer.endpoint
    for idx, case in enumerate(index, 1):
        cid, norm = case["case_id"], case["normalization"]
        with np.load(io.BytesIO(exact(case["point_file"])), allow_pickle=False) as z:
            assert digest(z["implant"].tobytes()) == case["target_array_sha256"]
            gt = metric.world_points(z["implant"], norm)
        with np.load(io.BytesIO(exact(case["reference"])), allow_pickle=False) as z:
            ref = {k: z[k] for k in z.files}
        a2, weights, regions = metric.a2_reference(ref)
        np.testing.assert_array_equal(weights.reshape(-1, 4).sum(1), ref["a_weights"])
        np.testing.assert_array_equal(regions, np.repeat(ref["a_is_j"], 4))
        for arm in "BA":
            info, raw = predictions.pop((cid, arm))
            assert info["normalization"] == norm and info["source_id"] == case["source_id"]
            assert info["input_sha256"] == (sf_inputs[cid] if sf_inputs is not None else case["point_file"]["sha256"])
            shared = WithSharedDistances(metric)

            def endpoint(mod, points, reference, a2_points, target, *, dense):
                result = base_endpoint(mod, points, reference, a2_points, target, dense=dense)
                extra = stage_metrics(points, reference, a2_points, target, mod.nearest, result[0])
                stage_rows.append(dict(group=name, arm=arm, case_id=cid, source_id=case["source_id"],
                                       stage="dense" if dense else "coarse", **extra))
                return result

            scorer.endpoint = endpoint
            result = scorer.score_prediction(shared, scorer.decode_prediction(raw, arm), ref, a2, gt, norm)
            scorer.endpoint = base_endpoint
            assert len(shared.cache) == 8, "four distinct directional vectors per stage"
            if sf_inputs is not None:
                result.update(dataset="SkullFix", split=case["split"])
            result.update(arm=arm, fold=info["fold"], source_id=case["source_id"], case_id=cid)
            max_error = max(max_error, compare(result, legacy_by_key[(cid, arm)]))
            replayed[(cid, arm)] = result
        if idx % 25 == 0 or idx == len(index):
            print(name, idx, "/", len(index), f"{time.monotonic()-start:.1f}s", flush=True)
    assert not predictions
    ordered = [replayed[(r["case_id"], r["arm"])] for r in old_rows]
    old_pairs, old_summary = scorer.summarize(ordered, req["source_ids"], bootstrap)
    max_pair = compare(old_pairs, json.loads(exact(outputs["paired_cases.json"])))
    max_summary = compare(old_summary, json.loads(exact(group["source_summary"])))
    gates = compare_gates(group, old_summary)
    paired, summary = extended_summary(stage_rows, req["source_ids"], bootstrap)
    count = len(stage_rows)
    assert count == len(paired)*2 == 4*len(index)
    address = ROOT / f"{name}.json"
    data = dict(group=name, stage_rows=stage_rows, paired=paired, source_ids=req["source_ids"], source_summary=summary,
                legacy_rows=ordered, legacy_pairs=old_pairs, legacy_source_summary=old_summary, historical_gates=gates)
    with address.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return dict(group=name, file=address.name, bytes=address.stat().st_size, sha256=digest(address.read_bytes()),
                coarse_rows=count//2, dense_rows=count//2, pairs=len(index), sources=len(req["source_ids"]),
                distance_vector_count=count*4, legacy_gate_groups_passed=sum(all(v["passed"] for v in x.values()) for x in gates.values()),
                max_legacy_row_error=max_error, max_legacy_pair_error=max_pair, max_legacy_summary_error=max_summary,
                seconds=time.monotonic()-start, dense_metrics={k: summary["dense"][k] for k in
                    ("pc_cd_l1_mm", "pc_cd_l2_mm2", "pc_hd95_mm", "pc_f_1mm", "pc_f_2mm")})


def main():
    index = BASE / "OASG_paper_main_results_freeze_v1.json"
    raw = index.read_bytes()
    assert digest(raw) == "b12756d8090f7432420e41f65b733f9e01f4bbd698543c492b074158026f646c"
    assert json.loads(OUTPUT.read_bytes())["status"] == "PASS_BOUNDED_M0_NUMERIC_REPLAY"
    start = time.monotonic()
    ROOT.mkdir()
    groups = [run_group(name, group) for name, group in json.loads(raw)["comparisons"].items()]
    assert sum(g["coarse_rows"] for g in groups) == sum(g["dense_rows"] for g in groups) == 810
    receipt = dict(status="M0_NATIVE_READY", groups=groups, runtime_seconds=time.monotonic()-start,
                   python=sys.version, numpy=np.__version__, script_sha256=digest(Path(__file__).read_bytes()),
                   helper_sha256=digest(Path(__file__).with_name("m0_geometry_replay_v1.py").read_bytes()),
                   index_sha256=digest(raw), replay_receipt_sha256=digest(OUTPUT.read_bytes()),
                   new_forward_calls=0, training_steps=0)
    with (ROOT / "M0_native_scoring_receipt_v1.json").open("x", encoding="utf8") as f:
        json.dump(receipt, f, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
