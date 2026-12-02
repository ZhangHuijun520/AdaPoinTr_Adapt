"""One separately authorized, guarded GR-b C001 dual-arm CPU pilot."""

import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile
import threading
import time

os.environ.update(CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1",
                  OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import psutil
import scipy
from scipy.spatial import cKDTree

import audit_cpr_gr_p0_c001_v1 as audit
import cpr_gr_p0_core_v1 as core
import cpr_rr_p0_c001_once_v1 as single
import cpr_rr_p0_foldC_once_v1 as fold

pilot, rr, prior = single.pilot, single.rr, single.previous_audit
require, exact = pilot.require, pilot.exact
CASE, ARMS, GIB = single.CASE, ("GR-R", "GR-C"), single.GIB
SCOPE = "BCSP_CPR_GR_B_C001_DUAL_ARM_ONCE"
FILES = ("arrays.npz", "pilot.json", "failure.json")


def runtime():
    return dict(executable=str(Path(sys.executable).resolve()), python=sys.version.split()[0],
                numpy=np.__version__, scipy=scipy.__version__, psutil=psutil.__version__)


def read_object(record):
    return json.loads(exact(record))


def read_arrays(record, fields):
    with np.load(BytesIO(exact(record)), allow_pickle=False) as z:
        return {name: z[name] for name in fields}


def warm_codecs():
    stream = BytesIO()
    with tarfile.open(fileobj=stream, mode="w:gz"):
        pass
    with tarfile.open(fileobj=BytesIO(stream.getvalue()), mode="r:gz") as tar:
        require(not tar.getmembers(), "tar runtime")
    raw = fold.raw_npz({"probe": np.zeros(1)})
    with np.load(BytesIO(raw), allow_pickle=False) as zipped:
        require(zipped["probe"].shape == (1,), "NPZ runtime")


def check_assets(q):
    anchors = q["anchors"]
    manifest = read_object(anchors["gr_manifest"])
    require(manifest["plan"] == anchors["plan"] and manifest["pilot"] == CASE, "GR-a manifest")
    rows = [case for case in manifest["cases"] if case["case"]["case_id"] == CASE]
    require(len(rows) == 1 and rows[0] == q["case"], "frozen C001 case")
    rr_q = read_object(anchors["rr_request"])
    bind, case = q["binding"], rows[0]
    require(bind == rr_q["binding"] and bind["case"] == case["case"]
            and bind["members"] == case["donors"] and bind["archive"] == bind["assets"]["archive"],
            "frozen historical donor and scoring binding")
    rr_result = read_object(q["rr_result"])
    require(rr_result["case_id"] == CASE and rr_result["arrays"]["sha256"] == case["rr_scored"]["sha256"],
            "F-RR atom identity")
    mother = read_object(case["mother_score"])
    require(mother["case_id"] == CASE and mother["fold"] == "C"
            and mother["array_sha256"] == case["parent_atoms"]["sha256"], "mother atom identity")
    return rr_result["arms"]["F"]["score"], mother["results"]


def bitmaps(distance, thresholds=core.THRESHOLDS):
    return np.asarray([distance <= threshold for threshold in thresholds])


def compute(q, histories, scorer, metric, phases):
    def mark(label, started):
        phases[label] = time.monotonic() - started
        return time.monotonic()

    t = time.monotonic()
    n, s, ref, gt, norm, old = pilot.load_case(q["binding"], CASE)
    case = q["case"]
    data = read_arrays(case["parent_atoms"], (
        "csr_offsets", "csr_faces", "csr_inside2", "ids_F", "reverse", "native", "distance_N", "distance_F",
    ))
    rr_data = read_arrays(case["rr_scored"], ("F_selected_ids", "F_A1"))
    parent = rr_data["F_selected_ids"]
    normalized = np.concatenate((n["prediction"], s["prediction"]))
    require(pilot.sha(gt.tobytes()) == case["case"]["target_array_sha256"], "frozen G rows")
    points = metric.world_points(normalized, norm)
    a2 = metric.a2_reference(ref)[0]
    gt = metric.world_points(gt, norm)
    centers, area, j = (ref[name] for name in ("a_centers", "a_weights", "a_is_j"))
    require(len(centers) == case["a1_rows"] and len(data["csr_faces"]) == case["csr_edges"], "C001 geometry counts")
    t = mark("asset_and_world_load", t)

    risk = data["reverse"]
    exchange = core.freeze_exchange(parent, data["ids_F"], risk, data["csr_offsets"])
    k = len(exchange.removed)
    counts = dict(line=exchange.limit, h=exchange.high_count, q=exchange.minimum, k=k,
                  A=len(exchange.eligible), A_S=int(np.count_nonzero(exchange.eligible >= core.POINTS)))
    require(counts == case["precondition"] and k >= exchange.minimum, "GR-a exchange counts")
    graph = core.rethreshold(points, centers, data["csr_offsets"], data["csr_faces"], data["csr_inside2"])
    weights, denominator = core.exact_areas(area)
    base = graph.coverage(exchange.retained)
    d_parent, d_native = rr_data["F_A1"], data["distance_N"]
    require(np.array_equal(base, bitmaps(d_parent)), "retained coverage differs from frozen F-RR")
    legacy_native = data["native"]  # The CPR-P0 archive stores only the 2 and 3 mm rows.
    require(d_native.shape == (len(centers),) and d_native.dtype == np.float64
            and np.isfinite(d_native).all() and (d_native >= 0).all(), "invalid frozen N distances")
    require(legacy_native.dtype == np.bool_ and np.array_equal(legacy_native, bitmaps(d_native, (2.0, 3.0))),
            "frozen N 2/3 mm coverage differs from frozen distances")
    native = bitmaps(d_native)
    require(not (bitmaps(data["distance_F"]) & ~base).any(), "retained coverage misses frozen F")
    bounds = {}
    for label, target, tier in (("E@0.5", ~j, 0), ("J@2", j, 2)):
        bounds[label] = core.area_bound(graph, weights, target, base[tier], exchange.eligible, k, tier)
    for label, region in (("E", ~j), ("J", j)):
        for tier in (2, 3):
            bounds[f"N_{label}@{core.THRESHOLDS[tier]:g}"] = core.area_bound(
                graph, weights, region & native[tier], base[tier], exchange.eligible, k, tier)
    t = mark("graph_exchange_and_bounds", t)

    added_r = core.risk_order(exchange.eligible, risk, k)
    t = mark("GR-R_select", t)
    steps, covered, effort = core.coverage_order(graph, weights, ~j, native, base, exchange.eligible, risk, k)
    require(len(steps) == k, "complete GR-C trace")
    added_c = np.array([step.candidate for step in steps], dtype=np.int64)
    t = mark("GR-C_select", t)

    # Coordinate replay rebuilds the graph and has a separate ranking implementation.
    independent = audit.independent_exchange(points, centers, a2, data["ids_F"], parent, risk, exchange)
    matrix = audit.coordinate_graph(points, centers, exchange.eligible, graph)
    require(len(added_r) == k and list(added_r) == sorted(
        map(int, exchange.eligible), key=lambda idx: (independent[idx], idx))[:k], "independent risk endpoint")
    audited_cover, updates = audit.replay_greedy(
        matrix, exchange.eligible, independent, area, denominator, j, base, native, steps)
    require(np.array_equal(audited_cover, covered), "independent GR-C coverage")
    t = mark("independent_exchange_edges_and_ranking", t)

    a1_replay = {}
    for label, ids, expected in (("N", np.arange(core.POINTS), d_native),
                                 ("F", data["ids_F"], data["distance_F"]), ("F-RR", parent, d_parent)):
        a1_replay[label] = prior.nearest(centers, cKDTree(points[ids]))
        require(np.allclose(a1_replay[label], expected, atol=1e-8, rtol=0)
                and np.array_equal(bitmaps(a1_replay[label]), bitmaps(expected)), "historical A1 replay " + label)
    for label, donor in (("N", n), ("S", s)):
        replay, _ = pilot.original_score(scorer, rr.SingleThreadMetric(metric), donor, ref, a2, gt, norm)
        pilot.check_historical(replay, old[label])
        prior.same(replay, histories[1][label], label + " mother score")
    replay, _ = rr.score_selection(pilot, scorer, metric, n, s, parent, ref, a2, gt, norm)
    # The scorer aggregates in row order. The frozen parent is stored in its original order.
    prior.same(replay, histories[0], "F-RR historical score")
    t = mark("historical_replay", t)

    arrays = dict(parent=parent, removed=exchange.removed, retained=exchange.retained,
                  eligible=exchange.eligible, native=native, base=base, A1_parent=d_parent)
    rows = {}
    for arm, added in zip(ARMS, (added_r, added_c), strict=True):
        selected = core.selection_ids(exchange, added)
        score, d_a1 = rr.score_selection(pilot, scorer, metric, n, s, selected, ref, a2, gt, norm)
        t = mark(arm + "_primary_score", t)
        rear = independent[selected]
        audited, _, d_check = prior.endpoint(points[selected], ref, rear, gt, cKDTree(gt), True)
        severe = audited["E_P95_mm"] > 20.0 or audited["J_Cover_at_2"] == 0.0
        require(severe == score["severe_geometry"]
                and all(abs(score["dense"][key] - value) <= 1e-8 for key, value in audited.items())
                and np.allclose(d_check, d_a1, atol=1e-8, rtol=0)
                and np.array_equal(bitmaps(d_check), bitmaps(d_a1)), "independent score " + arm)
        expected = (covered if arm == "GR-C" else graph.coverage(selected))
        current = bitmaps(d_a1)
        require(np.array_equal(current, expected) and not (base & ~current).any(), "parent mask inclusion")
        require(np.count_nonzero(risk[selected] > exchange.limit) == exchange.high_count - k
                and audited["reverse_A2_P95_mm"] <= exchange.limit
                and np.all(np.sort(rear) <= np.sort(independent[parent]))
                and audited["far20"] <= histories[0]["dense"]["far20"], "ordered A2 and far20 protection")
        p2g = prior.nearest(points[selected], cKDTree(gt))
        g2p = prior.nearest(gt, cKDTree(points[selected]))
        require(abs(float((p2g.mean() + g2p.mean()) / 2) - audited["CD_L1_mm"]) <= 1e-8, "CD directions")
        keys = dict(added=added, selected=selected, world=points[selected], normalized=normalized[selected],
                    A1=d_a1, A2=rear, mask=current, P_to_G=p2g, G_to_P=g2p)
        tails = {}
        for region, mask in (("E", ~j), ("J", j)):
            indices, mass = fold.tail_weights(d_parent, ref, mask)
            delta = d_a1[indices] - d_parent[indices]
            keys.update({region + "_tail_ids": indices, region + "_tail_weights": mass})
            tails[region] = dict(signed_mm=float(np.average(delta, weights=mass)),
                                 positive_mm=float(np.average(np.maximum(delta, 0), weights=mass)))
        arrays.update({arm + "_" + key: value for key, value in keys.items()})
        rows[arm] = dict(score=score, independent_score=audited, severe_geometry=severe, fixed_tail=tails,
                         native_transfer=fold.transfer(d_native, d_a1, ref),
                         parent_transfer=fold.transfer(d_parent, d_a1, ref),
                         CD_P_to_G_mm=float(p2g.mean()), CD_G_to_P_mm=float(g2p.mean()))
        t = mark(arm + "_independent_score_and_geometry", t)
    return arrays, dict(arms=rows, counts=counts, bounds=bounds, weight_denominator=denominator,
                        edges=len(graph.faces), independent_eligible_edges=matrix.nnz,
                        independent_updates=updates, effort=effort,
                        certificates=[dict(candidate=x.candidate, key=x.key, remaining_bound=x.remaining_bound)
                                      for x in steps])


def run(q, out, started, request_sha):
    limits = q["limits"]
    bind, case = q["binding"], q["case"]
    records = [*q["sources"], *q["anchors"].values(), *bind["assets"].values(),
               *bind["score_outputs"].values(), bind["case"]["reference"], bind["case"]["point_file"],
               case["parent_atoms"], case["mother_score"], case["rr_scored"], q["rr_result"]]
    require(len({r["path"] for r in records}) == len(records), "duplicate exact file binding")
    warm_codecs()
    single.resources(out, limits)
    paths = [r["path"] for r in records]
    writable = {out / (name + suffix) for name in FILES for suffix in ("", ".tmp")}
    single.guard(paths, out, writable)
    out.mkdir()
    done = threading.Event()
    process = psutil.Process()
    resources = {"rss_peak_bytes": 0, "minimum_disk_bytes": shutil.disk_usage(out.parent).free}

    def check_resources():
        resources["rss_peak_bytes"] = max(resources["rss_peak_bytes"], process.memory_info().rss)
        resources["minimum_disk_bytes"] = min(resources["minimum_disk_bytes"], shutil.disk_usage(out.parent).free)
        require(time.monotonic() - started < limits["seconds"], "pilot wall clock cap")
        require(resources["rss_peak_bytes"] <= limits["rss_bytes"], "pilot RSS cap")
        require(resources["minimum_disk_bytes"] >= limits["disk_bytes"], "pilot disk reserve")

    def failure(error):
        if not (out / "failure.json").exists() and not (out / "failure.json.tmp").exists():
            single.publish(out, "failure.json", single.json_bytes(dict(
                reason=str(error), request_sha256=request_sha, phases_s=dict(phases),
                resources=dict(resources), total_s=time.monotonic() - started)))

    def monitor():
        while not done.wait(0.10):
            try:
                check_resources()
            except Exception as error:
                try:
                    failure(error)
                finally:
                    os._exit(2)

    phases = {}
    worker = threading.Thread(target=monitor, daemon=True)
    worker.start()
    try:
        t = time.monotonic()
        check_resources()
        for record in records:
            exact(record)
        histories = check_assets(q)
        scorer = pilot.load_bound(bind["assets"]["scorer"], "gr_bound_scorer")
        metric = pilot.load_bound(bind["assets"]["metrics"], "gr_bound_metric")
        phases["asset_hashes_and_identity"] = time.monotonic() - t
        arrays, result = compute(q, histories, scorer, metric, phases)
        t = time.monotonic()
        raw = fold.raw_npz(arrays)
        check_resources()
        result["arrays"] = single.publish(out, "arrays.npz", raw) if len(raw) <= limits["output_bytes"] else None
        require(result["arrays"] is not None, "pilot output quota")
        phases["array_pack_and_publish"] = time.monotonic() - t
        check_resources()
        raw_report = single.json_bytes(dict(result, scope=SCOPE, case_id=CASE,
            status="PILOT_COMPLETE_AWAITING_FREEZE", request_sha256=request_sha, phases_s=phases,
            total_s=time.monotonic() - started, resources=dict(resources),
            counts_execution=dict(cases=1, primary_scores=2, independent_scores=2,
                                  model_calls=0, fc_replays=0, optimizer_steps=0)))
        require(len(raw) + len(raw_report) <= limits["output_bytes"], "pilot total output quota")
        single.publish(out, "pilot.json", raw_report)
    except Exception as error:
        failure(error)
        raise
    finally:
        done.set()
        worker.join()


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser()
    for name in ("request", "request-sha256", "authorization", "authorization-sha256"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode, "use -I -B")
    request = Path(args.request).resolve()
    raw = request.read_bytes()
    require(pilot.sha(raw) == args.request_sha256, "request SHA256 mismatch")
    auth = Path(args.authorization).resolve().read_bytes()
    require(pilot.sha(auth) == args.authorization_sha256 and json.loads(auth) ==
            dict(scope=SCOPE, request_sha256=args.request_sha256, explicit_user_authorization=True),
            "separate authorization")
    q = json.loads(raw)
    require(q["scope"] == SCOPE and q["case_id"] == CASE and q["arms"] == list(ARMS)
            and q["case"]["case"]["case_id"] == CASE and q["case"]["case"]["fold"] == "C"
            and q["single_attempt"] is True and q["automatic_retry"] is False, "fixed C001 scope")
    require(q["runtime"] == runtime(), "frozen runtime")
    sources = {Path(record["path"]): record for record in q["sources"]}
    modules = (sys.modules[__name__], audit, core, single, fold, pilot, rr, prior, single.audit)
    expected = {Path(mod.__file__).resolve() for mod in modules}
    require(set(sources) == expected, "frozen source set")
    for record in sources.values():
        exact(record)
    out = Path(q["output"])
    require(out.is_absolute() and out == out.resolve() and out.parent == request.parent
            and not out.exists(), "fresh sibling output")
    limits = q["limits"]
    require(limits["ram_bytes"] >= 8 * GIB and limits["disk_bytes"] >= 4 * GIB
            and 0 < limits["seconds"] <= 180 and 0 < limits["rss_bytes"] <= 4 * GIB
            and 0 < limits["output_bytes"] <= 64 * 2**20, "frozen resource bounds")
    require(not {"torch", "mamba_ssm"}.intersection(sys.modules), "CPU only")
    run(q, out, started, args.request_sha256)


if __name__ == "__main__":
    main()
