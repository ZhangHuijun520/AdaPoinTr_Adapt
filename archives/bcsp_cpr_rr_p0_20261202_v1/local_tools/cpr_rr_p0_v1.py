"""Isolated CPR-RR-P0 selection and CPU scoring adapter."""
import numpy as np
from scipy.spatial import cKDTree


POINTS = 8192
RANK = 7783
THRESHOLDS = (0.5, 1.0, 2.0, 3.0)


def select_once(ids, reverse, offsets, arm):
    """Replace exactly the eligible rows from the unchanged parent selection."""
    ids, reverse, offsets = map(np.asarray, (ids, reverse, offsets))
    if (ids.shape != (POINTS,) or ids.dtype.kind not in "iu"
            or np.any(ids < 0) or np.any(ids >= 2 * POINTS)
            or np.unique(ids).size != POINTS):
        raise ValueError("invalid parent IDs")
    if (reverse.shape != (2 * POINTS,) or reverse.dtype != np.float64
            or not np.isfinite(reverse).all() or np.any(reverse < 0)):
        raise ValueError("invalid A2 distances")
    if (offsets.shape != (2 * POINTS + 1,) or offsets.dtype != np.int64
            or offsets[0] != 0 or np.any(offsets[1:] < offsets[:-1])):
        raise ValueError("invalid CSR offsets")
    ids = ids.astype(np.int64, copy=False)
    slots = np.bincount(ids % POINTS, minlength=POINTS)
    if arm not in ("O1", "F") or (arm == "O1" and np.any(slots != 1)):
        raise ValueError("invalid parent arm or O1 slot count")
    line = float(np.partition(reverse[POINTS:], RANK - 1)[RANK - 1]) + 0.5
    mate = (ids + POINTS) % (2 * POINTS)
    before = reverse[ids]
    high = before > line
    zero = offsets[ids] == offsets[ids + 1]
    eligible_support = high & zero
    low_mate = eligible_support & (reverse[mate] <= line)
    occupied = np.isin(mate, ids)
    take = low_mate & ~occupied
    selected = np.where(take, mate, ids)
    after = reverse[selected]
    before_count = int(high.sum())
    after_count = int((after > line).sum())
    replaced = int(take.sum())
    p95 = float(np.partition(after, RANK - 1)[RANK - 1])
    if (after_count != before_count - replaced or np.any(after > before)
            or np.unique(selected).size != POINTS
            or not np.array_equal(np.bincount(selected % POINTS, minlength=POINTS), slots)
            or (p95 <= line) != (after_count <= POINTS - RANK)):
        raise RuntimeError("synchronous selection invariant")
    return dict(parent_ids=ids.copy(), selected_ids=selected, mate=mate, high=high,
                unsupported_high=eligible_support, low_mate=low_mate, occupied=occupied, take=take,
                line=line, before=before, after=after, h=before_count, k=replaced,
                rejected_supported=int((high & ~zero).sum()),
                rejected_mate_high=int((eligible_support & ~low_mate).sum()),
                rejected_occupied=int((low_mate & occupied).sum()), h_after=after_count,
                p95_before=float(np.partition(before, RANK - 1)[RANK - 1]), p95_after=p95,
                far20_before=int((before > 20).sum()), far20_after=int((after > 20).sum()))


class SingleThreadMetric:
    """Keep the frozen metric's definitions and replace only its NN worker count."""

    def __init__(self, frozen_metric):
        self.frozen_metric = frozen_metric

    def __getattr__(self, name):
        return getattr(self.frozen_metric, name)

    def nearest(self, query, points):
        query = np.asarray(query, np.float64)
        points = np.asarray(points, np.float64)
        self.require(query.ndim == points.ndim == 2 and query.shape[1] == points.shape[1] == 3, "NN shape")
        self.require(np.isfinite(query).all() and np.isfinite(points).all(), "NN finite")
        if not len(points):
            return np.full(len(query), np.inf)
        tree = cKDTree(points)
        parts = [tree.query(query[i:i + 65536], workers=1, eps=0)[0]
                 for i in range(0, len(query), 65536)]
        return np.concatenate(parts) if parts else np.empty(0, np.float64)


def score_selection(pilot, scorer, metric, donor_n, donor_s, ids, ref, a2, gt_world, norm):
    """Use the historical scorer on selected original rows and their original parent slots."""
    rows = np.concatenate((donor_n["prediction"], donor_s["prediction"]))
    arr = dict(donor_n, prediction=rows[ids], parent_index=(ids % POINTS) // 32)
    adapted = SingleThreadMetric(metric)
    result, a1_distance = pilot.original_score(scorer, adapted, arr, ref, a2, gt_world, norm)
    return result, a1_distance
