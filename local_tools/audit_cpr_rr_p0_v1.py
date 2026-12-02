"""Independent in-memory audit for the isolated CPR-RR CPU contract."""
import numpy as np
from scipy.spatial import cKDTree

import audit_cpr_p0b_readonly_v1 as prior


def audit_selection(points, ref, a2, gt, parent_ids, actual):
    """Reconstruct eligible replacements from coordinates before checking the score."""
    size = 8192
    rank = 7783
    centers = ref["a_centers"]
    tree = cKDTree(centers)
    nearest_a1 = prior.nearest(points, tree)
    unsupported = nearest_a1 > 3.0
    # Resolve radius-edge decisions with the historical Euclidean comparison.
    for i in np.flatnonzero(np.abs(nearest_a1 - 3.0) <= 1e-9):
        nearby = tree.query_ball_point(points[i], 3.0 + 1e-9, eps=0, workers=1)
        unsupported[i] = not np.any(np.linalg.norm(centers[nearby] - points[i], axis=1) <= 3.0)
    reverse = prior.nearest(points, cKDTree(a2))
    line = sorted(reverse[size:])[rank - 1] + 0.5
    prior.require(abs(actual["line"] - line) <= 1e-8, "risk line")
    occupied = set(map(int, parent_ids))
    expected = []
    flags = {name: [] for name in ("high", "unsupported_high", "low_mate", "occupied")}
    for i in parent_ids:
        mate = int(i) + size if i < size else int(i) - size
        high = reverse[i] > line
        zero = high and unsupported[i]
        low = zero and reverse[mate] <= line
        used = mate in occupied
        for name, flag in zip(flags, (high, zero, low, used), strict=True):
            flags[name].append(flag)
        admissible = low and not used
        expected.append(mate if admissible else int(i))
    prior.require(np.array_equal(expected, actual["selected_ids"]), "independent selected IDs")
    prior.require(np.array_equal(np.asarray(expected) != parent_ids, actual["take"]), "independent eligibility")
    for name, values in flags.items():
        prior.require(np.array_equal(values, actual[name]), "independent " + name)
    new_reverse = reverse[expected]
    prior.require(np.allclose(reverse[parent_ids], actual["before"], atol=1e-8, rtol=0)
                  and np.allclose(new_reverse, actual["after"], atol=1e-8, rtol=0), "A2 replay")
    prior.require(np.count_nonzero(new_reverse > line) == actual["h_after"]
                  and (sorted(new_reverse)[rank - 1] <= line) == (actual["h_after"] <= 409), "P95 and count")
    prior.require(sorted(new_reverse)[rank - 1] == actual["p95_after"]
                  or abs(sorted(new_reverse)[rank - 1] - actual["p95_after"]) <= 1e-8, "P95 replay")
    initial_distance = prior.nearest(centers, cKDTree(points[parent_ids]))
    scores, _, distance = prior.endpoint(points[expected], ref, new_reverse, gt, cKDTree(gt), True)
    for t in (0.5, 1.0, 2.0, 3.0):
        prior.require(not np.any((initial_distance <= t) & (distance > t)), "parent coverage loss")
    scores["severe_geometry"] = scores["E_P95_mm"] > 20.0 or scores["J_Cover_at_2"] == 0.0
    return scores, distance
