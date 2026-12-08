"""Prepare an authorized-once scoring request and exercise non-scoring contracts."""

import io
import json
from pathlib import Path
import sys

import numpy as np
import psutil
import scipy

import dispatch_foldc_native210_once as dispatch
import freeze_foldc_native210_request as freeze
import pv_mq_foldc_native210_once as worker
import score_foldc_native210_cpu as scoring
import verify_foldc_native210_download as downloaded

HERE = freeze.HERE
OUT = HERE / "cpu_scoring_preparation_v1"
RESULT = OUT / "scored_once_v1"
REQUEST = "PV_MQ_MT_C_native210_CPU_scoring_request_v1.json"
M0 = freeze.MQ.parent / "oasg_pv_metric_20261205_v2"
OASG = freeze.MQ.parent / "bcsp_oasg_20261124_v1"



def bindings(*, require_download=True):
    old_main = freeze.frozen(OASG / "OASG_paper_main_results_freeze_v1.json",
                            "b12756d8090f7432420e41f65b733f9e01f4bbd698543c492b074158026f646c")
    historical = old_main["comparisons"]["C_seed1"]
    receipt = scoring.json_asset(historical["score_freeze"])
    path, = Path(historical["score_freeze"]["path"]).parent.glob("*CPU_scoring_execution_request_v1.json")
    scorer = freeze.frozen(path, receipt["request_sha256"])
    m0_path = M0 / "m0_native_scored_v2/M0_native_scoring_receipt_v1.json"
    m0_receipt = json.loads(m0_path.read_bytes())
    helper, pv_metric = M0 / "m0_geometry_replay_v1.py", M0 / "m0_native_scoring_v1.py"
    worker.need(m0_receipt["status"] == "M0_NATIVE_READY"
                and m0_receipt["helper_sha256"] == worker.file_hash(helper)
                and m0_receipt["script_sha256"] == worker.file_hash(pv_metric), "PV-METRIC scorer lineage")
    q = freeze.frozen(HERE / worker.REQUEST, dispatch.REQUEST_SHA)
    audit = freeze.frozen(downloaded.SERVER, downloaded.SERVER_SHA)
    worker.need(audit["audited_scope_sha256"] == q["payload"][freeze.SCOPE]["sha256"], "prediction scope lineage")
    download_pin = None
    if require_download:
        download_pin = downloaded.verify_receipt()
    return dict(schema=scoring.SCHEMA, status="AWAITING_EXPLICIT_USER_AUTHORIZATION", automatic_retry=False,
                counts=scoring.COUNTS, formal_gate_executed_here=False, comparison="T8_vs_M8",
                output=str(RESULT), case_index=scorer["case_index"], source_ids=scorer["source_ids"],
                bootstrap_indices=scorer["bootstrap_indices"], prediction_audit=freeze.record(downloaded.SERVER),
                download_receipt=download_pin, prediction_scope=freeze.record(HERE / freeze.SCOPE),
                plan=freeze.record(freeze.MQ / "OASG-PV_PV-MQ_正式实验计划书_2026-12-08_v2.md"),
                python=freeze.record(Path(sys.executable).resolve()), numpy=np.__version__, scipy=scipy.__version__,
                psutil=psutil.__version__, implementation=dict(
                    entry=freeze.record(HERE / "score_foldc_native210_cpu.py"),
                    worker_helpers=freeze.record(HERE / "pv_mq_foldc_native210_once.py"),
                    m0_helper=freeze.record(helper), pv_metric=freeze.record(pv_metric),
                    legacy=scorer["implementation"]["entry"], geometry=scorer["implementation"]["geometry_metrics"]),
                metrics_reference=dict(m0_receipt=freeze.record(m0_path), historical_C_scoring_request=freeze.record(path)),
                limits=dict(wall_s=3600, max_rss_bytes=3 * 2**30, min_host_available_bytes=3 * 2**30,
                            min_disk_bytes=512 * 2**20))


def test_contract(q, cases, idx, predictions=None):
    local_archive_verified = predictions is not None
    predictions = predictions or {}
    by_id = {r["case_id"]: r for r in cases}
    for (arm, cid), (raw, trace) in predictions.items():
        scoring.decode(raw, by_id[cid], trace)
    for key in ("m0_helper", "geometry", "legacy", "pv_metric"):
        loaded = scoring.load_module(q["implementation"][key])
        if key == "geometry":
            metric = loaded
        elif key == "legacy":
            legacy = loaded
        elif key == "pv_metric":
            pv = loaded
    np.testing.assert_array_equal(idx, legacy.bootstrap())
    g = np.zeros((4, 4, 4), bool)
    d = g.copy()
    g[1, 1, 1] = d[2, 1, 1] = True
    ref = metric.surface_references(g, d, np.eye(3), np.zeros(3))
    a2, _, _ = metric.a2_reference(ref)
    coarse = np.resize(np.asarray(ref["a_centers"], dtype=np.float32), (256, 3))
    dense = np.repeat(coarse, 32, axis=0)
    norm = dict(center=[0., 0., 0.], scale=1.)
    gt = metric.world_points(dense, norm)
    arr = dict(coarse=coarse, prediction=dense, parent_index=np.repeat(np.arange(256, dtype=np.int64), 32),
               delta=np.zeros_like(coarse))
    synthetic, distances, legacy_shape = scoring.score_one(arr, norm, ref, a2, gt, metric, legacy, pv)
    dense_metrics = synthetic["dense"]["metrics"]
    worker.need(dense_metrics["pc_cd_l1_mm"] == dense_metrics["pc_cd_l2_mm2"] == dense_metrics["pc_hd95_mm"] == 0
                and dense_metrics["pc_f_1mm"] == dense_metrics["pc_f_2mm"] == 1.
                and dense_metrics["E_Cover_at_2"] == dense_metrics["J_Cover_at_2"] == 1.
                and legacy_shape["severe_geometry"] is False and sum(map(len, distances.values())) == 8,
                "synthetic geometry scoring contract")
    toy = []
    for i, row in enumerate(cases):
        for arm in scoring.ARMS:
            values = dict(pc_f_2mm=.9 if arm == "T8" else .8, E_P95_mm=1. if arm == "T8" else 2.)
            toy.append(dict(case_id=row["case_id"], source_id=row["source_id"], arm=arm,
                            stages={s: {"metrics": values} for s in scoring.STAGES},
                            legacy={"severe_geometry": i == (0 if arm == "M8" else 1)}))
    pairs, summary = scoring.summarize(toy, cases, q["source_ids"], idx)
    worker.need(len(pairs) == 105 and summary["severe_counts"]["new_T8"] == summary["severe_counts"]["rescued_T8"] == 1
                and summary["differences"]["dense"]["pc_f_2mm"]["oriented_T8_minus_M8"]["improved_sources"] == 21,
                "paired orientation, source aggregation and severity transition")
    try:
        scoring.authorize(q, "a" * 64, dict(schema=scoring.SCHEMA + "_AUTHORIZATION",
                                          request_sha256="b" * 64, explicit_user_authorization=True))
    except ValueError:
        pass
    else:
        raise AssertionError("authorization accepted a different request hash")
    return dict(status="PASS", archive_rows_decoded=len(predictions), dev_reference_hashes_verified=len(cases) if local_archive_verified else 0,
                synthetic_scoring_calls=1, synthetic_directional_vectors=8, scorer_counted_real_predictions=0,
                paired_summary_fixture_rows=len(toy), fixed_diagnostic_arrays_validated=local_archive_verified,
                original_source_draw_table_replayed=True, wrong_authorization_hash_rejected=True)


def main():
    q = bindings()
    audit, local, cases, scope, idx = scoring.assets(q)
    checks = test_contract(q, cases, idx, scoring.archive_predictions(audit, local, scope))
    OUT.mkdir()
    contract = OUT / "PV_MQ_MT_C_native210_CPU_contract_v1.json"
    worker.emit(contract, checks)
    q["cpu_contract"] = freeze.record(contract)
    path = OUT / REQUEST
    worker.emit(path, q)
    sha = worker.file_hash(path)
    with (OUT / (REQUEST + ".sha256")).open("x", encoding="ascii", newline="\n") as f:
        f.write(f"{sha}  {REQUEST}\n")
    print(json.dumps(dict(request_sha256=sha, contract=checks), ensure_ascii=True))


if __name__ == "__main__":
    main()
