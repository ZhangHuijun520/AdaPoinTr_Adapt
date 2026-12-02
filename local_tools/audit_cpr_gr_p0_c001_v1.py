"""Independent coordinate reconstruction and incremental GR-C verification."""

from fractions import Fraction

import numpy as np
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree

from audit_cpr_p0b_readonly_v1 import require


CUTS = np.array([0.5, 1., 2., 3.])


def coordinate_graph(points, centers, candidates, mother):
    """Reconstruct all eligible edges and compare each row to the frozen edge table."""
    tree = cKDTree(centers)
    offsets = [0]
    ids, codes = [], []
    for start in range(0, len(candidates), 128):
        chunk = candidates[start:start + 128]
        found = tree.query_ball_point(points[chunk], 3.0 + 1e-9, workers=1, return_sorted=True)
        for candidate, nearby in zip(chunk, found, strict=True):
            near = np.asarray(nearby, dtype=np.int32)
            d = np.linalg.norm(centers[near] - points[candidate], axis=1)
            keep = d <= 3.0
            faces = near[keep]
            bands = (1 + np.sum(d[keep, None] > CUTS, axis=1)).astype(np.int8)
            old_faces, old_levels = mother.row(candidate)
            require(np.array_equal(faces, old_faces) and np.array_equal(bands - 1, old_levels),
                    "independent CSR row or threshold mismatch")
            ids.append(faces)
            codes.append(bands)
            offsets.append(offsets[-1] + len(faces))
    return csr_matrix(
        (np.concatenate(codes) if codes else np.empty(0, np.int8),
         np.concatenate(ids) if ids else np.empty(0, np.int32), offsets),
        shape=(len(candidates), len(centers)),
    )


def independent_exchange(points, centers, a2, historical_f, parent, reverse, actual):
    distances = cKDTree(a2).query(points, workers=1)[0]
    require(np.allclose(distances, reverse, atol=1e-8, rtol=0), "candidate A2 replay")
    line = sorted(distances[8192:])[7782] + 0.50
    require(abs(line - actual.limit) <= 1e-8, "independent risk line")
    occupied = set(map(int, parent))
    above = [int(row) for row in parent if distances[row] > line]
    available = [row for row, value in enumerate(distances) if row not in occupied and value <= line]
    count = min(len(above), len(available))
    removed = sorted(above, key=lambda i: (-distances[i], i))[:count]
    removed_set = set(removed)
    retained = [int(row) for row in parent if row not in removed_set]
    require(len(above) == actual.high_count and max(0, len(above) - 409) == actual.minimum
            and np.array_equal(available, actual.eligible) and np.array_equal(removed, actual.removed)
            and np.array_equal(retained, actual.retained)
            and set(above) <= set(historical_f), "independent exchange identity")
    tree = cKDTree(centers)
    for start in range(0, len(above), 128):
        rows = above[start:start + 128]
        for p, found in zip(points[rows], tree.query_ball_point(points[rows], 3.0 + 1e-9, workers=1)):
            require(not np.any(np.linalg.norm(centers[found] - p, axis=1) <= 3.0),
                    "independent high-risk row has 3 mm support")
    return distances


def replay_greedy(matrix, eligible, distances, area, denominator, is_j, base, native, steps):
    """Recompute every maximum with reverse incidence updates, independently of the heap."""
    exact = {float(value): Fraction(float(value)) * denominator for value in np.unique(area)}
    require(all(value.denominator == 1 for value in exact.values()), "inexact area denominator")
    fractions = {value: mass.numerator for value, mass in exact.items()}
    fmt = np.int64 if sum(fractions[float(a)] for a in area) <= np.iinfo(np.int64).max else object
    weights = np.array([fractions[float(a)] for a in area], dtype=fmt)
    e = ~is_j
    dimensions = ((0, e), (2, is_j & native[2]), (2, e & native[2]),
                  (2, is_j), (2, e), (3, is_j), (3, e))
    covered = base.copy()
    values = np.zeros((7, len(eligible)), dtype=fmt)
    for i in range(len(eligible)):
        edge = slice(matrix.indptr[i], matrix.indptr[i+1])
        rows, codes = matrix.indices[edge], matrix.data[edge]
        for j, (tier, region) in enumerate(dimensions):
            values[j, i] = weights[rows[(codes <= tier + 1) & region[rows] & ~covered[tier, rows]]].sum()
    available = np.ones(len(eligible), dtype=bool)
    inverse = matrix.tocsc()

    def ranked():
        candidates = np.flatnonzero(available)
        order = np.lexsort((eligible[candidates], distances[eligible[candidates]], *(-values[::-1, candidates])))
        return candidates[order]

    def key(i):
        return (*map(int, values[:, i]), -float(distances[eligible[i]]), -int(eligible[i]))

    updates = 0
    for step in steps:
        order = ranked()
        best = int(order[0])
        best_key = key(best)
        require(int(eligible[best]) == step.candidate and best_key == step.key, "independent greedy key")
        if len(order) > 1:
            require(step.remaining_bound is not None
                    and key(int(order[1])) <= step.remaining_bound <= best_key, "invalid heap bound")
        else:
            require(step.remaining_bound is None, "unexpected final heap bound")
        available[best] = False
        edge = slice(matrix.indptr[best], matrix.indptr[best+1])
        rows, codes = matrix.indices[edge], matrix.data[edge]
        for j, (tier, region) in enumerate(dimensions):
            for row in rows[(codes <= tier + 1) & region[rows] & ~covered[tier, rows]]:
                reverse_edge = slice(inverse.indptr[row], inverse.indptr[row+1])
                neighbors = inverse.indices[reverse_edge][inverse.data[reverse_edge] <= tier + 1]
                values[j, neighbors] -= weights[row]
                updates += len(neighbors)
        for tier in range(4):
            covered[tier, rows[codes <= tier + 1]] = True
    return covered, updates
