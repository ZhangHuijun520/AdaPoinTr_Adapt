"""Single-attempt PV-MQ CPU scoring of the frozen M8/T8 Native predictions."""

import argparse
from collections import Counter
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile
import time
import types

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", MKL_NUM_THREADS="2")
import numpy as np
import psutil
import scipy

import pv_mq_foldc_native210_once as worker

ARMS = worker.ARMS
STAGES = ("coarse", "dense")
SCHEMA = "PV_MQ_MT_C_NATIVE210_CPU_SCORE_V1"
COUNTS = dict(model_rows=210, coarse_rows=210, dense_rows=210, case_pairs=105, sources=21,
              bootstrap_replicates=2000, fixed_distance_records=8, new_forward=0, optimizer_steps=0)
GEOMETRY = set(("S delta coarse prediction child_offset fps512_index fps256_index fps256_input_rows "
                "query_order inverse_query_order memory_order self_knn cross_knn fps512_xyz fps256_xyz center scale").split())
HIGH_DIM = {"F", "Z", "decoder", "fc_input"} | {f"L{i}_sorted" for i in range(8)}


def load_module(pin):
    p = worker.exact(pin)
    module = types.ModuleType(p.stem)
    module.__file__ = str(p)
    sys.modules[p.stem] = module
    exec(compile(p.read_bytes(), str(p), "exec"), module.__dict__)
    return module


def json_asset(pin):
    return json.loads(worker.exact(pin).read_bytes())


def decode(raw, row, trace):
    with np.load(io.BytesIO(raw), allow_pickle=False) as archive:
        names = GEOMETRY | (HIGH_DIM if row["case_id"] in worker.DIAGNOSTICS else set())
        worker.need(set(archive.files) == names and len(archive.files) == len(names), "native prediction fields")
        values = {k: archive[k] for k in names}
    shapes = {"S": (256, 3), "delta": (256, 3), "coarse": (256, 3), "prediction": (8192, 3),
              "child_offset": (256, 32, 3), "fps512_xyz": (512, 3), "fps256_xyz": (256, 3)}
    for k, shape in shapes.items():
        a = values[k]
        worker.need(a.shape == shape and a.dtype == np.float32 and np.isfinite(a).all(), f"{k} FP32 geometry")
    for k in HIGH_DIM & names:
        a = values[k]
        worker.need(trace[k] == dict(dtype=str(a.dtype), shape=list(a.shape), sha256=worker.digest(a.tobytes()))
                    and np.isfinite(a).all(), f"diagnostic feature: {k}")
    norm = row["normalization"]
    worker.need(values["center"].dtype == values["scale"].dtype == np.float64
                and np.array_equal(values["center"], norm["center"]) and values["scale"].shape == ()
                and values["scale"].item() == norm["scale"], "frozen world transform")
    worker.need(np.array_equal(values["S"] + values["delta"], values["coarse"])
                and np.array_equal(values["prediction"],
                                   (values["coarse"][:, None, :] + values["child_offset"]).reshape(8192, 3)),
                "coarse anchor and FC parent/child-slot identity")
    return {k: values[k] for k in ("coarse", "prediction", "delta")} | {
        "parent_index": np.repeat(np.arange(256, dtype=np.int64), 32)}


def assets(request):
    for pin in request["implementation"].values():
        worker.exact(pin)
    worker.exact(request["plan"])
    worker.exact(request["python"])
    worker.need(Path(sys.executable).resolve() == Path(request["python"]["path"])
                and sys.flags.optimize == 0 and np.__version__ == request["numpy"]
                and scipy.__version__ == request["scipy"] and psutil.__version__ == request["psutil"],
                "frozen CPU environment, assertions enabled")
    audit = json_asset(request["prediction_audit"])
    local = json_asset(request["download_receipt"])
    worker.need(local["prediction_audit_sha256"] == request["prediction_audit"]["sha256"]
                and local["prediction_request_sha256"] == audit["request_sha256"]
                and local["verified_members"] == 211 and audit["paired_cases"] == 105, "prediction audit lineage")
    for pin in local["files"].values():
        worker.exact(pin)
    cases = json_asset(request["case_index"])["cases"]
    scope = json_asset(request["prediction_scope"])
    sources = Counter(r["source_id"] for r in cases)
    worker.need(len(cases) == 105 and [r["case_id"] for r in cases] == scope["cases"]
                and sorted(sources) == request["source_ids"] and set(sources.values()) == {5}, "105 cases / 21 sources")
    for row, predict in zip(cases, scope["inputs"], strict=True):
        worker.need(row["fold"] == "C" and row["source_id"] == predict["source_id"]
                    and row["case_id"] == predict["case_id"] and row["normalization"] == predict["normalization"]
                    and row["normalization_source"] == "defective_bbox"
                    and row["point_file"]["sha256"] == predict["input"]["sha256"], "D-only reference binding")
        worker.exact(row["point_file"])
        worker.exact(row["reference"])
    indices = np.load(worker.exact(request["bootstrap_indices"]), allow_pickle=False)
    worker.need(indices.shape == (2000, 21) and indices.dtype == np.int64 and 0 <= indices.min()
                and indices.max() < 21, "frozen source resampling")
    return audit, local, cases, scope, indices


def archive_predictions(audit, local, scope):
    predictions = {}
    manifest_raw = Path(local["files"]["prediction_manifest.json"]["path"]).read_bytes()
    manifest = json.loads(manifest_raw)
    pairs = [(arm, row) for arm in ARMS for row in scope["inputs"]]
    pins = audit["archive_members"]
    with tarfile.open(local["files"]["predictions.tar.gz"]["path"], "r:gz") as tar:
        for i, (entry, pin) in enumerate(zip(tar, pins, strict=True)):
            worker.need(entry.isfile() and entry.name == pin["name"] and entry.size == pin["bytes"]
                        and entry.size < 8 * 2**20, "prediction archive member scope")
            raw = tar.extractfile(entry).read()
            worker.need(len(raw) == pin["bytes"] and worker.digest(raw) == pin["sha256"], "member hash")
            if i == 0:
                worker.need(entry.name == "prediction_manifest.json" and raw == manifest_raw, "manifest equality")
                continue
            arm, row = pairs[i - 1]
            info = manifest["rows"][i - 1]
            cid = row["case_id"]
            worker.need(info["arm"] == arm and info["case_id"] == cid and info["source_id"] == row["source_id"]
                        and info["input_sha256"] == row["input"]["sha256"] and info["rng_restored"] is True
                        and entry.name == f"{arm}__{cid}.npz", "manifest pair alignment")
            predictions[arm, cid] = (raw, info["trace"])
    worker.need(len(predictions) == len(manifest["rows"]) == 210, "full predictions")
    return predictions


def score_one(array, norm, ref, a2, gt, metric, legacy, pv):
    shared = pv.WithSharedDistances(metric)
    original_endpoint = legacy.endpoint
    records, vectors = {}, {}

    def endpoint(mod, points, reference, a2_points, target, *, dense):
        stage = "dense" if dense else "coarse"
        result = original_endpoint(mod, points, reference, a2_points, target, dense=dense)
        extra = pv.stage_metrics(points, reference, a2_points, target, mod.nearest, result[0])
        extra["metrics"].update(result[0])
        records[stage] = extra
        vectors[stage] = dict(A1_to_pred=mod.nearest(reference["a_centers"], points),
                              pred_to_A2=mod.nearest(points, a2_points),
                              pred_to_G8=mod.nearest(points, target), G8_to_pred=mod.nearest(target, points))
        return result

    legacy.endpoint = endpoint
    try:
        result = legacy.score_prediction(shared, array, ref, a2, gt, norm)
    finally:
        legacy.endpoint = original_endpoint
    worker.need(set(records) == set(STAGES) and len(shared.cache) == 8, "four directional distances per stage")
    return records, vectors, result


def units(key):
    if key.startswith(("pc_f_", "pc_precision_", "pc_recall_", "geo_far", "geo_a2_precision_")) or (
            "_cover_" in key or "Cover" in key or key == "far20"):
        return 100., "%", "pp"
    if key.endswith("_mm2"):
        return 1., "mm²", "mm²"
    if key.endswith("_mm"):
        return 1., "mm", "mm"
    return 1., "ratio", "ratio"


def favorable_up(key):
    return "_cover_" in key or "Cover" in key or key.startswith(
        ("pc_f_", "pc_precision_", "pc_recall_", "geo_a2_precision_"))


def summarize(rows, cases, sources, bootstrap):
    by = {(r["case_id"], r["arm"]): r for r in rows}
    worker.need(len(rows) == len(by) == 2 * len(cases), "exact paired rows")
    paired = []
    severe = dict(M8=[], T8=[], new_T8=[], rescued_T8=[], common=[], neither=[])
    for c in cases:
        m, t = (by[c["case_id"], a] for a in ARMS)
        raw, oriented = {}, {}
        for s in STAGES:
            x, y = (r["stages"][s]["metrics"] for r in (m, t))
            worker.need(x.keys() == y.keys(), "shared metric fields")
            raw[s] = {k: (y[k] - v) * units(k)[0] for k, v in x.items()}
            oriented[s] = {k: -v if favorable_up(k) else v for k, v in raw[s].items()
                           if k != "radius_gyration_ratio"}
        cid = c["case_id"]
        ms, ts = m["legacy"]["severe_geometry"], t["legacy"]["severe_geometry"]
        paired.append(dict(case_id=cid, source_id=c["source_id"], severe=dict(M8=ms, T8=ts),
                           raw_T8_minus_M8=raw, oriented_T8_minus_M8=oriented))
        if ms:
            severe["M8"].append(cid)
        if ts:
            severe["T8"].append(cid)
        severe["common" if ms and ts else "rescued_T8" if ms else "new_T8" if ts else "neither"].append(cid)

    group = [[p for p in paired if p["source_id"] == source] for source in sources]
    worker.need(all(len(g) == 5 for g in group) and len(group) == 21, "source aggregation")
    absolute, differences = {}, {}

    def ci(values):
        return np.percentile(values[bootstrap].mean(axis=1), [2.5, 97.5]).tolist()

    for stage in STAGES:
        absolute[stage], differences[stage] = {}, {}
        for key in paired[0]["raw_T8_minus_M8"][stage]:
            factor, abs_unit, diff_unit = units(key)
            absolute[stage][key] = {"unit": abs_unit}
            for arm in ARMS:
                v = np.array([np.mean([by[p["case_id"], arm]["stages"][stage]["metrics"][key] for p in g])
                              for g in group]) * factor
                absolute[stage][key][arm] = dict(mean=float(v.mean()), CI95=ci(v), by_source=v.tolist(),
                                                cases=105, sources=21)
            raw = np.array([np.mean([p["raw_T8_minus_M8"][stage][key] for p in g]) for g in group])
            oriented = (-raw if favorable_up(key) else raw) if key != "radius_gyration_ratio" else None
            values = raw if oriented is None else oriented
            leave = (values.sum() - values) / 20
            differences[stage][key] = dict(unit=diff_unit,
                raw_T8_minus_M8=dict(mean=float(raw.mean()), by_source=raw.tolist(), CI95=ci(raw)),
                oriented_T8_minus_M8=None if oriented is None else
                dict(mean=float(oriented.mean()), by_source=oriented.tolist(), CI95=ci(oriented),
                     improved_sources=int((oriented < 0).sum())),
                leave_one_source_means=leave.tolist(),
                leave_one_source_range=[float(leave.min()), float(leave.max())])
    return paired, dict(source_ids=sources, absolute=absolute, differences=differences,
                        severe_case_ids=severe, severe_counts={k: len(v) for k, v in severe.items()},
                        intervals="descriptive source bootstrap with the same frozen 2000 draw table")


def authorize(q, sha, auth):
    worker.need(q["schema"] == SCHEMA and q["status"] == "AWAITING_EXPLICIT_USER_AUTHORIZATION"
                and q["counts"] == COUNTS and q["automatic_retry"] is False and q["formal_gate_executed_here"] is False
                and auth == dict(schema=SCHEMA + "_AUTHORIZATION", request_sha256=sha, explicit_user_authorization=True),
                "separate authorization and exact scoring scope")


def run(request, sha, preflight):
    audit, local, cases, scope, indices = preflight
    out = Path(request["output"])
    out.mkdir()
    start = time.monotonic()
    proc = psutil.Process()
    count = 0
    try:
        worker.emit(out / "attempt_started.json", dict(request_sha256=sha, automatic_retry=False))
        for key in ("m0_helper", "geometry", "legacy", "pv_metric"):
            module = load_module(request["implementation"][key])
            if key == "geometry":
                metric = module
            elif key == "legacy":
                legacy = module
            elif key == "pv_metric":
                pv = module
        predictions = archive_predictions(audit, local, scope)
        rows, fixed_arrays = [], {}
        with (out / "model_scores.jsonl").open("x", encoding="utf8", newline="\n") as log:
            for row in cases:
                worker.need(time.monotonic() - start < request["limits"]["wall_s"]
                            and proc.memory_info().rss < request["limits"]["max_rss_bytes"], "CPU scoring resource bound")
                cid = row["case_id"]
                with np.load(row["point_file"]["path"], allow_pickle=False) as z:
                    target = z["implant"]
                    worker.need(target.shape == (8192, 3) and target.dtype == np.float32 and np.isfinite(target).all()
                                and worker.digest(target.tobytes()) == row["target_array_sha256"], "frozen G8 array")
                with np.load(row["reference"]["path"], allow_pickle=False) as z:
                    ref = {k: z[k] for k in z.files}
                gt = metric.world_points(target, row["normalization"])
                a2, weights, regions = metric.a2_reference(ref)
                np.testing.assert_array_equal(weights.reshape(-1, 4).sum(1), ref["a_weights"])
                np.testing.assert_array_equal(regions, np.repeat(ref["a_is_j"], 4))
                for arm in ARMS:
                    raw, trace = predictions.pop((arm, cid))
                    arr = decode(raw, row, trace)
                    stages, vectors, old = score_one(arr, row["normalization"], ref, a2, gt, metric, legacy, pv)
                    result = dict(case_id=cid, source_id=row["source_id"], arm=arm, prediction_sha256=worker.digest(raw),
                                  reference_sha256=row["reference"]["sha256"], stages=stages, legacy=old)
                    log.write(json.dumps(result, allow_nan=False, separators=(",", ":")) + "\n")
                    rows.append(result)
                    count += 1
                    if cid in worker.DIAGNOSTICS:
                        for stage in STAGES:
                            fixed_arrays.update({f"{arm}__{cid}__{stage}__{name}": v for name, v in vectors[stage].items()})
        worker.need(not predictions and count == 210 and len(fixed_arrays) == 32, "full rows and fixed distances")
        paired, summary = summarize(rows, cases, request["source_ids"], indices)
        worker.emit(out / "paired_cases.json", paired)
        worker.emit(out / "source_summary.json", summary)
        worker.publish_array(np, out / "fixed_distance_vectors.npz", fixed_arrays)
        pins = {p.name: dict(bytes=p.stat().st_size, sha256=worker.file_hash(p)) for p in out.iterdir()}
        worker.emit(out / "completion.json", dict(status="COMPLETE_PENDING_READONLY_AUDIT", request_sha256=sha,
                                                 counts=COUNTS, files=pins, elapsed_s=time.monotonic() - start))
    except BaseException as exc:
        worker.emit(out / "failure.json", dict(request_sha256=sha, model_rows=count, error=f"{type(exc).__name__}: {exc}"))
        raise


def main():
    p = argparse.ArgumentParser()
    p.add_argument("request", type=Path)
    p.add_argument("sha256")
    p.add_argument("authorization", type=Path)
    args = p.parse_args()
    raw = args.request.read_bytes()
    worker.need(worker.digest(raw) == args.sha256, "exact request SHA256")
    q = json.loads(raw)
    authorize(q, args.sha256, json.loads(args.authorization.read_bytes()))
    worker.need(Path(q["implementation"]["entry"]["path"]) == Path(__file__).resolve(), "bound scoring entry")
    out = Path(q["output"])
    worker.need(not os.path.lexists(out) and out.parent.resolve(strict=True) == out.parent
                and psutil.virtual_memory().available >= q["limits"]["min_host_available_bytes"]
                and shutil.disk_usage(out.parent).free >= q["limits"]["min_disk_bytes"], "CPU resource admission")
    run(q, args.sha256, assets(q))


if __name__ == "__main__":
    main()
