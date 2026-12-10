"""Bounded CPU validation of frozen OASG score fields. No scoring CLI is invoked."""

import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import sys
import tarfile
import types

import numpy as np
from scipy.spatial.distance import cdist


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).with_name("M0_geometry_and_three_case_replay_v1.json")
BASE = ROOT / "outputs/bcsp_oasg_20261124_v1"
FIXED = {
    "C_seed1": "train__001__bilateral",
    "D_seed1": "train__004__bilateral",
    "D_seed2": "train__004__bilateral",
    "SkullFix_transfer": "002",
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def exact(meta):
    raw = Path(meta["path"]).read_bytes()
    assert len(raw) == meta["bytes"] and digest(raw) == meta["sha256"], meta["path"]
    return raw


def load_frozen_module(meta):
    module = types.ModuleType(Path(meta["path"]).stem)
    module.__file__ = meta["path"]
    exec(compile(exact(meta), meta["path"], "exec"), module.__dict__)
    return module


def reject(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("Expected rejection")


def rank(values, p=.95):
    return np.sort(values)[math.ceil(p * len(values)) - 1]


def point_scores(u, v, threshold):
    assert len(u) and len(v) and np.isfinite(u).all() and np.isfinite(v).all()
    precision, recall = (u <= threshold).mean(), (v <= threshold).mean()
    f_score = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return ((u.mean() + v.mean()) / 2, ((u**2).mean() + (v**2).mean()) / 2,
            max(rank(u), rank(v)), precision, recall, f_score)


def fixtures(metric):
    p = np.array([[0., 0., 0.], [0., 0., 0.], [2., 0., 0.]])
    q = np.array([[0., 0., 0.], [4., 0., 0.]])
    u, v = metric.nearest(p, q), metric.nearest(q, p)
    np.testing.assert_array_equal(u, [0, 0, 2])
    np.testing.assert_array_equal(v, [0, 2])
    np.testing.assert_allclose(point_scores(u, v, 1), [5/6, 5/3, 2, 2/3, 1/2, 4/7])
    assert point_scores(metric.nearest(p, p), metric.nearest(p, p), 1) == (0, 0, 0, 1, 1, 1)
    np.testing.assert_array_equal(metric.nearest([[1, 0, 0]], [[0, 0, 0], [2, 0, 0]]), [1])
    np.testing.assert_array_equal(metric.nearest([[0, 0, 3]], [[0, 0, 0]]), [3])
    assert rank(np.arange(1, 8193)) == 7783 and rank(np.arange(1, 257)) == 244
    assert metric.stats(np.arange(1, 8193))["p95_mm"] == 7783
    assert metric.stats(np.arange(1, 257))["p95_mm"] == 244
    for threshold in (.5, 1., 2., 3., 5., 20.):
        distances = np.array([np.nextafter(threshold, 0), threshold, np.nextafter(threshold, np.inf)])
        assert (distances <= threshold).sum() == 2 and (distances > threshold).sum() == 1
        if threshold in metric.TAUS:
            assert metric.stats(distances)["coverage"][str(threshold)] == 2/3
    assert metric.weighted_quantile([9, 1], [1, 19]) == 1
    assert metric.weighted_quantile([1, 9], [19, 1]) == 1
    assert metric.stats(np.empty(0))["status"] == "EMPTY_REGION"
    reject(lambda: metric.nearest([[np.nan, 0, 0]], q))
    reject(lambda: metric.weighted_quantile([0.], [0.]))
    reject(lambda: metric.world_points(p, dict(center=[0, 0, 0], scale=0)))
    assert np.isposinf(metric.nearest(p, np.empty((0, 3)))).all()
    origin = np.array([10, -2, 3.])
    blocks = [np.diag([2., 3., 4.]), np.array([[0., 2, 0], [3, 0, 0], [0, 0, 4]]),
              np.array([[2., 0, 0], [1, 3, 0], [0, 0, 4]])]
    for affine in blocks:
        g = np.zeros((4, 4, 4), bool)
        d = g.copy()
        g[1, 1, 1] = d[2, 1, 1] = d[0, 0, 0] = d[0, 0, 1] = True
        ref = metric.surface_references(g, d, affine, origin)
        j = ref["a_is_j"]
        assert len(j) == 6 and j.sum() == 1
        idx = (ref["a_centers"] - origin) @ np.linalg.inv(affine)
        np.testing.assert_allclose(idx[j], [[1.5, 1, 1]], atol=1e-9)
        np.testing.assert_allclose(ref["a_weights"][j], [np.linalg.norm(np.cross(affine[1], affine[2]))])
        if np.array_equal(affine, blocks[0]):
            assert ref["a_weights"][~j].sum() == 40
        xyz, weights, regions = metric.a2_reference(ref)
        np.testing.assert_array_equal(weights.reshape(-1, 4).sum(1), ref["a_weights"])
        np.testing.assert_array_equal(regions, np.repeat(j, 4))
        expected = [[1.5, 1+u, 1+v] for u, v in itertools.product((-.25, .25), repeat=2)]
        np.testing.assert_allclose((xyz[regions] - origin) @ np.linalg.inv(affine), expected, atol=1e-9)
        norm = dict(center=origin.tolist(), scale=8.)
        np.testing.assert_allclose(metric.world_points((xyz-origin)/8, norm), xyz, atol=1e-9)
        reject(lambda: metric.surface_references(g, g, affine, origin))
    return ["identity_and_degenerate_inputs", "direction_row_weight_duplicates_and_zero",
            "point_cd_l1_l2_hd95_fscore", "parallel_threshold_and_far_boundaries", "nearest_rank",
            "weighted_quantile_and_order", "face_edge_corner_adjacency", "rotated_reflected_sheared_affine",
            "four_a2_offsets_area_and_partition", "normalization_forward_inverse"]


def compare(actual, expected, path=""):
    if isinstance(expected, dict):
        assert set(actual) == set(expected), (path, set(actual) ^ set(expected))
        return max(compare(actual[k], x, path+"/"+k) for k, x in expected.items())
    if isinstance(expected, list):
        assert len(actual) == len(expected), path
        return max(compare(x, y, path+f"/{i}") for i, (x, y) in enumerate(zip(actual, expected)))
    if isinstance(expected, float):
        error = abs(actual - expected)
        tolerance = 1e-6 if "mm" in path else 1e-8
        if "coverage" in path or "Cover" in path or path.endswith("/far20"):
            tolerance = 0.0
        assert np.isfinite(actual) and error <= tolerance, (path, actual, expected)
        return error
    assert actual == expected, (path, actual, expected)
    return 0.


def replay(name, group, case_id):
    receipt = json.loads(exact(group["score_freeze"]))
    request_path, = Path(group["score_freeze"]["path"]).parent.glob("*CPU_scoring_execution_request_v1.json")
    request_bytes = request_path.read_bytes()
    assert digest(request_bytes) == receipt["request_sha256"]
    req = json.loads(request_bytes)
    metric = load_frozen_module(req["implementation"]["geometry_metrics"])
    scorer = load_frozen_module(req["implementation"]["entry"])
    index = json.loads(exact(req["case_index"]))["cases"]
    assert case_id == min(x["case_id"] for x in index)
    case = next(x for x in index if x["case_id"] == case_id)
    norm = case["normalization"]
    with np.load(io.BytesIO(exact(case["reference"])), allow_pickle=False) as z:
        ref = {k: z[k] for k in z.files}
    with np.load(io.BytesIO(exact(case["point_file"])), allow_pickle=False) as z:
        target = z["implant"]
    assert digest(target.tobytes()) == case["target_array_sha256"]
    gt = metric.world_points(target, norm)
    a2, w2, j2 = metric.a2_reference(ref)
    np.testing.assert_array_equal(w2.reshape(-1, 4).sum(1), ref["a_weights"])
    np.testing.assert_array_equal(j2, np.repeat(ref["a_is_j"], 4))
    assert len(np.unique(ref["a_centers"], axis=0)) == len(ref["a_centers"])
    outputs = {Path(x["path"]).name: x for x in receipt["files"]}
    old = {x["arm"]: x for line in exact(outputs["model_scores.jsonl"]).splitlines()
           if (x := json.loads(line))["case_id"] == case_id}
    archive = exact(group["archive"])
    scores, detail = {}, {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        rows = [json.loads(l) for l in tar.extractfile("inference_manifest.jsonl").read().splitlines()]
        for info in [x for x in rows if x["case_id"] == case_id]:
            arm = info["variant"]
            assert info["normalization"] == norm and info["source_id"] == case["source_id"]
            assert info["checkpoint_sha256"] == req["checkpoint_hashes"][arm]
            m = info["prediction"]
            raw = tar.extractfile(m["name"]).read()
            assert len(raw) == m["bytes"] and digest(raw) == m["sha256"]
            arrays = scorer.decode_prediction(raw, arm)
            result = scorer.score_prediction(metric, arrays, ref, a2, gt, norm)
            scores[arm] = result
            field_error = compare(result, {k: old[arm][k] for k in result})
            max_nn = 0.
            for key in ("coarse", "prediction"):
                p = metric.world_points(arrays[key], norm)
                np.testing.assert_allclose((p - norm["center"])/norm["scale"], arrays[key], atol=1e-9)
                for u, v in ((ref["a_centers"], p), (p, a2), (p, gt), (gt, p)):
                    sub = u[np.linspace(0, len(u)-1, 16, dtype=int)]
                    actual = metric.nearest(sub, v)
                    expected = np.concatenate([cdist(sub, block).min(1)[:, None] for block in np.array_split(v, math.ceil(len(v)/16384))], axis=1).min(1)
                    max_nn = max(max_nn, float(np.max(np.abs(actual-expected))))
            assert max_nn <= 1e-9, (name, arm, max_nn)
            detail[arm] = dict(max_frozen_scalar_error=field_error, max_direct_nn_error_mm=max_nn,
                               selected_queries=128, prediction_sha256=m["sha256"], scores=result)
    assert set(scores) == set(old) == {"A", "B"}
    pair = next(x for x in json.loads(exact(outputs["paired_cases.json"])) if x["case_id"] == case_id)
    delta = {stage: {k: v-scores["B"][stage][k] for k, v in scores["A"][stage].items()}
             for stage in ("coarse", "dense")}
    pair_error = compare(delta, pair["delta"])
    for arm in "AB":
        assert scores[arm]["severe_geometry"] == pair[f"{arm}_severe"]
    return dict(group=name, case_id=case_id, arm=detail, pair_scalar_error=pair_error,
                A1_count=len(ref["a_centers"]), A2_count=len(a2), delta=delta,
                archive_sha256=group["archive"]["sha256"], request_sha256=receipt["request_sha256"],
                geometry_sha256=req["implementation"]["geometry_metrics"]["sha256"],
                score_entry_sha256=req["implementation"]["entry"]["sha256"])


def main():
    index = json.loads((BASE / "OASG_paper_main_results_freeze_v1.json").read_bytes())["comparisons"]
    request_path, = Path(index["C_seed1"]["score_freeze"]["path"]).parent.glob("*CPU_scoring_execution_request_v1.json")
    receipt = json.loads(exact(index["C_seed1"]["score_freeze"]))
    req_raw = request_path.read_bytes()
    assert digest(req_raw) == receipt["request_sha256"]
    metric = load_frozen_module(json.loads(req_raw)["implementation"]["geometry_metrics"])
    tests = fixtures(metric)
    print("fixtures", len(tests), flush=True)
    reports = []
    for name, case in FIXED.items():
        r = replay(name, index[name], case)
        reports.append(r)
        print(name, case, {arm: (a["max_frozen_scalar_error"], a["max_direct_nn_error_mm"])
                           for arm, a in r["arm"].items()}, flush=True)
    report = dict(status="PASS_BOUNDED_M0_NUMERIC_REPLAY", fixture_groups=tests, groups=reports,
                  python=sys.version, numpy=np.__version__, validation_script_sha256=digest(Path(__file__).read_bytes()),
                  model_forward_calls=0, training_steps=0, full_scoring_calls=0)
    with OUTPUT.open("x", encoding="utf8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
