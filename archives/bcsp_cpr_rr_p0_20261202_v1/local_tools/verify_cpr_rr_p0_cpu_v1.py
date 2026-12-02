"""Artificial CPU contract checks. Historical data access is limited to schema and source."""
import json
from pathlib import Path
import unittest

import numpy as np

import audit_cpr_rr_p0_v1 as independent
import cpr_p0_core_v1 as parent_core
import cpr_p0_pilot_v2 as pilot
import cpr_rr_p0_v1 as rr


M = 8192
ROOT = Path(__file__).resolve().parent.parent


def offsets(supported):
    return np.r_[0, np.cumsum(supported, dtype=np.int64)]


class Contract(unittest.TestCase):
    def test_o1_exact_boundaries_and_waterfall(self):
        reverse = np.zeros(2 * M)
        reverse[:6] = [22, 22, 22, 0.5, 20, 20.0001]
        reverse[M:M + 6] = [0.5, 0.6, 0, 0, 0.6, 0]
        supported = np.zeros(2 * M, bool)
        supported[2] = True
        outcome = rr.select_once(np.arange(M, dtype=np.int32), reverse, offsets(supported), "O1")
        np.testing.assert_array_equal(np.flatnonzero(outcome["take"]), [0, 5])
        self.assertEqual((outcome["h"], outcome["k"], outcome["h_after"]), (5, 2, 3))
        self.assertEqual((outcome["rejected_supported"], outcome["rejected_mate_high"],
                          outcome["rejected_occupied"]), (1, 2, 0))
        self.assertEqual((outcome["far20_before"], outcome["far20_after"]), (4, 2))

    def test_fps_double_occupied_slots(self):
        reverse = np.zeros(2 * M)
        reverse[:2] = 6
        ids = np.r_[np.arange(M - 1), M]
        original = ids.copy()
        out = rr.select_once(ids, reverse, offsets(np.zeros(2 * M, bool)), "F")
        self.assertEqual(out["rejected_occupied"], 1)
        self.assertEqual(out["k"], 1)
        self.assertEqual(out["selected_ids"][1], M + 1)
        np.testing.assert_array_equal(out["selected_ids"] % M, original % M)
        np.testing.assert_array_equal(ids, original)
        with self.assertRaisesRegex(ValueError, "slot"):
            rr.select_once(ids, reverse, offsets(np.zeros(2 * M, bool)), "O1")

    def test_409_and_410_with_empty_legal_set(self):
        for count in (409, 410):
            reverse = np.zeros(2 * M)
            reverse[:count] = 1
            supported = np.zeros(2 * M, bool)
            supported[:count] = True
            outcome = rr.select_once(np.arange(M), reverse, offsets(supported), "O1")
            self.assertEqual(outcome["h_after"], count)
            self.assertEqual(outcome["k"], 0)
            self.assertEqual(outcome["p95_after"] <= outcome["line"], count == 409)

    def test_invalid_inputs(self):
        ids = np.arange(M)
        reverse = np.zeros(2 * M)
        off = offsets(np.zeros(2 * M, bool))
        for bad in (ids.astype(float), ids.astype(bool), np.r_[ids[1:], 1], np.r_[ids[1:], -1]):
            with self.assertRaisesRegex(ValueError, "IDs"):
                rr.select_once(bad, reverse, off, "O1")
        for value in (np.nan, np.inf, -1):
            reverse[0] = value
            with self.assertRaisesRegex(ValueError, "distances"):
                rr.select_once(ids, reverse, off, "O1")
        reverse[0] = 0
        off[10] = 4
        with self.assertRaisesRegex(ValueError, "CSR"):
            rr.select_once(ids, reverse, off, "O1")

    def test_global_empty_csr_is_valid(self):
        reverse = np.zeros(2 * M)
        reverse[5] = 4
        outcome = rr.select_once(np.arange(M), reverse, np.zeros(2 * M + 1, np.int64), "O1")
        self.assertEqual(outcome["k"], 1)

    def test_full_geometry_and_an_independent_tamper_check(self):
        evidence = ROOT / "outputs/bcsp_cpr_p0_20261202_v2/p0a_local_readonly_v1/CPR_P0a_asset_delta_freeze_receipt_v1.json"
        raw = evidence.read_bytes()
        self.assertEqual(pilot.sha(raw), "56bbd5b22f8fd705ae088087656411899390373b132a6e27c77b4b3ac3f5352d")
        frozen = json.loads(raw)["folds"]["C"]
        scorer = pilot.load_bound(frozen["assets"]["scorer"], "rr_fixture_scorer")
        metric = pilot.load_bound(frozen["assets"]["metrics"], "rr_fixture_metric")
        n = np.zeros((M, 3), np.float32)
        n[460:900, 0] = 10
        n[:460, 0] = 30
        s = n.copy()
        s[:460, 0] = 10
        norm = {"center": [2., 3., 4.], "scale": 1.25}
        common = {"coarse": n[::32], "parent_index": np.arange(M) // 32}
        donors = [dict(common, prediction=pred) for pred in (n, s)]
        cloud = metric.world_points(np.concatenate((n, s)), norm)
        centers = np.array([[2., 3., 4.], [14.5, 3., 4.], [17.5, 3., 4.],
                            [17.500002, 3., 4.], [45., 3., 4.]])
        ref = dict(a_centers=centers, a_weights=np.array([2., 3., 7., 11., 25.]),
                   a_is_j=np.array([False, True, True, True, False]),
                   a_axes=np.zeros(5, np.int8), affine=np.eye(3))
        a2 = metric.a2_reference(ref)[0]
        gt = metric.world_points(s, norm)
        graph = parent_core.build_graph(cloud, centers)
        self.assertIn(2, graph.row(460, 1))
        self.assertNotIn(3, graph.row(460, 1))
        self.assertEqual(graph.row(0, 1).size, 0)
        reverse = metric.nearest(cloud, a2)
        baseline = {"coarse": set(), "dense": set()}
        rows = [json.loads(x) for x in pilot.exact(frozen["score_outputs"]["model_scores.jsonl"]).splitlines()]
        rows = [r for r in rows if r["arm"] in ("N", "S")]
        self.assertEqual(len(rows), 210)
        for stage in baseline:
            baseline[stage] = set(rows[0][stage])
            self.assertTrue(all(set(row[stage]) == baseline[stage] for row in rows))
        nearest = rr.SingleThreadMetric(metric).nearest
        np.testing.assert_array_equal(nearest(centers, cloud), metric.nearest(centers, cloud))
        for arm, ids in (("O1", np.arange(M)), ("F", np.r_[np.arange(M - 1), M])):
            outcome = rr.select_once(ids, reverse, graph.offsets, arm)
            selected = outcome["selected_ids"]
            self.assertGreater(outcome["k"], 0)
            self.assertEqual(outcome["rejected_occupied"], int(arm == "F"))
            actual, actual_dist = rr.score_selection(pilot, scorer, metric, *donors, selected, ref, a2, gt, norm)
            as_arr = dict(donors[0], prediction=np.concatenate((n, s))[selected], parent_index=(selected % M) // 32)
            original, original_dist = pilot.original_score(scorer, metric, as_arr, ref, a2, gt, norm)
            self.assertEqual(actual, original)
            np.testing.assert_array_equal(actual_dist, original_dist)
            for stage in baseline:
                self.assertEqual(set(actual[stage]), baseline[stage])
            audited, audited_dist = independent.audit_selection(cloud, ref, a2, gt, ids, outcome)
            np.testing.assert_allclose(actual_dist, audited_dist, rtol=0, atol=1e-8)
            self.assertEqual(audited.pop("severe_geometry"), actual["severe_geometry"])
            for name, value in audited.items():
                self.assertAlmostEqual(value, actual["dense"][name], places=9)
            parent_arr = dict(donors[0], prediction=np.concatenate((n, s))[ids], parent_index=(ids % M) // 32)
            parent, _ = pilot.original_score(scorer, metric, parent_arr, ref, a2, gt, norm)
            if arm == "O1":
                self.assertGreater(actual["dense"]["E_P95_mm"], parent["dense"]["E_P95_mm"])
                self.assertLess(actual["dense"]["reverse_A2_P95_mm"], parent["dense"]["reverse_A2_P95_mm"])
            tampered = dict(outcome, selected_ids=selected.copy())
            tampered["selected_ids"][2] = ids[2]
            with self.assertRaisesRegex(ValueError, "independent selected IDs"):
                independent.audit_selection(cloud, ref, a2, gt, ids, tampered)


if __name__ == "__main__":
    unittest.main(verbosity=2)
