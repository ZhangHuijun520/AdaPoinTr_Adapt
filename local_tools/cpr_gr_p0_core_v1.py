"""Array-only selection and bounds for the frozen CPR-GR-P0 protocol."""

import heapq
from dataclasses import dataclass

import numpy as np


POINTS = 8192
RANK = 7783
THRESHOLDS = (0.5, 1.0, 2.0, 3.0)


@dataclass(frozen=True)
class Exchange:
    limit: float
    high_count: int
    minimum: int
    removed: np.ndarray
    retained: np.ndarray
    eligible: np.ndarray


def freeze_exchange(parent, historical_f, reverse, offsets):
    reverse = np.asarray(reverse)
    parent = np.asarray(parent)
    historical_f = np.asarray(historical_f)
    for ids in (parent, historical_f):
        if (
            ids.shape != (POINTS,) or ids.dtype.kind not in "iu"
            or np.any(ids < 0) or np.any(ids >= 2 * POINTS)
            or np.unique(ids).size != POINTS
        ):
            raise ValueError("invalid frozen selection IDs")
    if (
        reverse.shape != (2 * POINTS,) or reverse.dtype != np.float64
        or not np.all(np.isfinite(reverse)) or np.any(reverse < 0)
    ):
        raise ValueError("invalid frozen A2 distances")
    offsets = np.asarray(offsets)
    if (
        offsets.shape != (2 * POINTS + 1,) or offsets.dtype != np.int64
        or offsets[0] != 0 or np.any(offsets[1:] < offsets[:-1])
    ):
        raise ValueError("invalid frozen CSR offsets")
    limit = float(np.partition(reverse[POINTS:], RANK - 1)[RANK - 1] + 0.5)
    high = parent[reverse[parent] > limit].astype(np.int64)
    if np.any(offsets[high + 1] != offsets[high]) or not np.all(np.isin(high, historical_f)):
        raise ValueError("a high-risk parent ID violates the frozen F/empty-3mm contract")
    available = reverse <= limit
    available[parent] = False
    eligible = np.flatnonzero(available)
    minimum = max(0, len(high) - (POINTS - RANK))
    if np.count_nonzero(available[POINTS:]) < minimum:
        raise ValueError("insufficient S capacity for the frozen risk line")
    budget = min(len(high), len(eligible))
    removed = high[np.lexsort((high, -reverse[high]))[:budget]]
    retained = parent[~np.isin(parent, removed)].astype(np.int64)
    return Exchange(limit, len(high), minimum, removed, retained, eligible)


@dataclass(frozen=True)
class Graph:
    offsets: np.ndarray
    faces: np.ndarray
    level: np.ndarray
    face_count: int

    def row(self, candidate):
        edges = slice(self.offsets[candidate], self.offsets[candidate + 1])
        return self.faces[edges], self.level[edges]

    def coverage(self, ids):
        covered = np.zeros((len(THRESHOLDS), self.face_count), dtype=bool)
        for candidate in ids:
            self.add(covered, candidate)
        return covered

    def add(self, covered, candidate):
        faces, level = self.row(candidate)
        for tier in range(len(THRESHOLDS)):
            covered[tier, faces[level <= tier]] = True


def rethreshold(points, centers, offsets, faces, inside2, block=262144):
    """Recompute closed-ball memberships on the frozen 3 mm edge table."""
    points, centers, offsets, faces, inside2 = map(
        np.asarray, (points, centers, offsets, faces, inside2)
    )
    if any(
        xyz.ndim != 2 or xyz.shape[1] != 3 or xyz.dtype != np.float64
        or not np.all(np.isfinite(xyz))
        for xyz in (points, centers)
    ):
        raise ValueError("invalid world coordinates")
    if (
        offsets.shape != (len(points) + 1,) or offsets.dtype != np.int64
        or offsets[0] != 0 or offsets[-1] != len(faces)
        or np.any(offsets[1:] < offsets[:-1])
        or faces.ndim != 1 or faces.dtype.kind not in "iu"
        or np.any(faces < 0) or np.any(faces >= len(centers))
        or inside2.shape != faces.shape or inside2.dtype != np.bool_
        or block < 1
    ):
        raise ValueError("invalid frozen CSR")
    levels = np.empty(len(faces), dtype=np.uint8)
    for start in range(0, len(faces), block):
        stop = min(start + block, len(faces))
        indices = np.arange(start, stop)
        owners = np.searchsorted(offsets[1:], indices, side="right")
        same_row = indices > offsets[owners]
        current = indices[same_row]
        if np.any(faces[current] <= faces[current - 1]):
            raise ValueError("CSR rows must be strictly ordered")
        distance = np.linalg.norm(centers[faces[start:stop]] - points[owners], axis=1)
        tier = np.searchsorted(THRESHOLDS, distance, side="left")
        if np.any(tier == 4) or not np.array_equal(tier <= 2, inside2[start:stop]):
            raise ValueError("frozen 3/2mm CSR is inconsistent with geometry")
        levels[start:stop] = tier
    return Graph(offsets, faces, levels, len(centers))


def exact_areas(areas):
    """Return integer weights and their shared power-of-two denominator."""
    areas = np.asarray(areas)
    if (
        areas.ndim != 1 or areas.dtype != np.float64
        or not np.all(np.isfinite(areas)) or np.any(areas <= 0)
    ):
        raise ValueError("invalid frozen face areas")
    values, inverse, counts = np.unique(areas, return_inverse=True, return_counts=True)
    ratios = [float(value).as_integer_ratio() for value in values]
    denominator = max((den for _, den in ratios), default=1)
    weights = [num * (denominator // den) for num, den in ratios]
    total = sum(weight * int(count) for weight, count in zip(weights, counts))
    dtype = np.int64 if total <= np.iinfo(np.int64).max else object
    return np.asarray(weights, dtype=dtype)[inverse], denominator


def risk_order(eligible, reverse, budget):
    return eligible[np.lexsort((eligible, reverse[eligible]))[:budget]]


@dataclass(frozen=True)
class CoverageStep:
    candidate: int
    key: tuple
    remaining_bound: tuple | None


def coverage_order(graph, weights, is_e, native, base, eligible, reverse, budget):
    """Exact lazy greedy. The supplied native and base bitmaps are read-only."""
    is_e = np.asarray(is_e)
    if (
        is_e.dtype != np.bool_ or is_e.shape != (graph.face_count,)
        or weights.shape != is_e.shape or np.any(weights <= 0)
        or weights.dtype not in (np.dtype(np.int64), np.dtype(object))
        or native.shape != (4, graph.face_count) or native.dtype != np.bool_
        or base.shape != native.shape or base.dtype != np.bool_
        or not 0 <= budget <= len(eligible)
    ):
        raise ValueError("invalid coverage contract")
    covered = base.copy()
    targets = (is_e, ~is_e & native[2], is_e & native[2], ~is_e, is_e, ~is_e, is_e)
    tiers = (0, 2, 2, 2, 2, 3, 3)
    edge_visits = 0
    recomputes = 0

    def key(candidate):
        nonlocal edge_visits
        faces, levels = graph.row(candidate)
        edge_visits += len(faces)
        areas = []
        for tier, target in zip(tiers, targets):
            hit = (levels <= tier) & target[faces] & ~covered[tier, faces]
            areas.append(int(weights[faces[hit]].sum()))
        return (*areas, -float(reverse[candidate]), -candidate)

    def negate(values):
        return tuple(-value for value in values)

    heap = [negate(key(int(candidate))) for candidate in eligible] if budget else []
    heapq.heapify(heap)
    steps = []
    while len(steps) < budget:
        cached = heapq.heappop(heap)
        candidate = cached[-1]
        current = negate(key(candidate))
        recomputes += 1
        if current < cached:
            raise RuntimeError("marginal key increased")
        if heap and current > heap[0]:
            heapq.heappush(heap, current)
            continue
        steps.append(CoverageStep(candidate, negate(current), negate(heap[0]) if heap else None))
        graph.add(covered, candidate)
    return steps, covered, {
        "heap_recomputes": recomputes,
        "marginal_edge_visits": edge_visits,
        "zero_gain_steps": sum(not any(step.key[:7]) for step in steps),
    }


def selection_ids(exchange, added):
    added = np.asarray(added)
    if (
        added.shape != exchange.removed.shape or added.dtype.kind not in "iu"
        or np.unique(added).size != len(added)
        or not np.all(np.isin(added, exchange.eligible))
    ):
        raise ValueError("invalid added IDs")
    result = np.sort(np.concatenate((exchange.retained, added)))
    if len(result) != POINTS or np.unique(result).size != POINTS:
        raise ValueError("invalid final selection size or identity")
    return result


def area_bound(graph, weights, target, base, eligible, budget, tier):
    """Exact area bounds on one target mask. Weights share a common denominator."""
    if not 0 <= budget <= len(eligible) or not 0 <= tier < len(THRESHOLDS):
        raise ValueError("invalid bound budget or threshold")
    residual = target & ~base
    reachable = np.zeros(graph.face_count, dtype=bool)
    largest = []
    for candidate in eligible:
        faces, levels = graph.row(candidate)
        new_faces = faces[(levels <= tier) & residual[faces]]
        reachable[new_faces] = True
        if budget:
            value = int(weights[new_faces].sum())
            if len(largest) < budget:
                heapq.heappush(largest, value)
            elif value > largest[0]:
                heapq.heapreplace(largest, value)
    base_area = int(weights[target & base].sum())
    union_area = int(weights[reachable].sum())
    top_area = sum(largest)
    return {
        "target_area": int(weights[target].sum()),
        "base_area": base_area,
        "union_new_area": union_area,
        "top_k_new_area": top_area,
        "covered_upper": base_area + min(union_area, top_area),
        "unreachable_rows": int(np.count_nonzero(residual & ~reachable)),
        "unreachable_area": int(weights[residual & ~reachable].sum()),
    }
