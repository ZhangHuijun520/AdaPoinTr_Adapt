"""CPU-only fixed-budget selection on frozen point identities."""
from dataclasses import dataclass
import math

import numpy as np
from scipy.spatial import cKDTree


EPS = 1e-10
THRESHOLDS = (2.0, 3.0)


@dataclass(frozen=True)
class Graph:
    offsets: np.ndarray
    faces: np.ndarray
    inside2: np.ndarray

    def row(self, idx, level):
        part = slice(self.offsets[idx], self.offsets[idx + 1])
        ids = self.faces[part]
        return ids[self.inside2[part]] if level == 0 else ids


def build_graph(points, centers):
    tree = cKDTree(centers)
    offsets = [0]
    faces, tags = [], []
    for start in range(0, len(points), 128):
        block = points[start:start + 128]
        neighbors = tree.query_ball_point(block, 3.0 + 1e-9, workers=1, eps=0, return_sorted=True)
        for point, ids in zip(block, neighbors, strict=True):
            ids = np.asarray(ids, dtype=np.int32)
            distances = np.linalg.norm(centers[ids] - point, axis=1)
            keep = distances <= 3.0
            faces.append(ids[keep])
            tags.append(distances[keep] <= 2.0)
            offsets.append(offsets[-1] + int(keep.sum()))
    return Graph(np.asarray(offsets, dtype=np.int64), np.concatenate(faces), np.concatenate(tags))


def weights_pp(area, is_j):
    if not (np.isfinite(area).all() and (area > 0).all() and is_j.any() and not is_j.all()):
        raise ValueError("invalid A1 weights or partition")
    return np.vstack([np.where(mask, area * (100 / area[mask].sum()), 0) for mask in (is_j, ~is_j)])


def counts_for(graph, selected, num_faces):
    counts = np.zeros((2, num_faces), np.int32)
    for idx in np.flatnonzero(selected):
        part = slice(graph.offsets[idx], graph.offsets[idx + 1])
        ids = graph.faces[part]
        counts[1, ids] += 1
        counts[0, ids[graph.inside2[part]]] += 1
    return counts


def effect(graph, current, native, a, b, weights):
    moves, gains = [], []
    for level in range(2):
        rem, add = graph.row(a, level), graph.row(b, level)
        ids = np.union1d(rem, add)
        before = current[level, ids]
        after = before.copy()
        after[np.searchsorted(ids, rem)] -= 1
        after[np.searchsorted(ids, add)] += 1
        if (after < 0).any():
            raise ValueError("negative support count")
        if (native[level, ids] & (after == 0)).any():
            return None
        gains.extend((weights[:, ids] @ ((after > 0).astype(np.int8) - (before > 0))).tolist())
        moves.append((ids, after))
    return tuple(gains), moves


def risk_flags(reverse, size):
    rank = math.ceil(.95 * size)
    p95 = np.sort(reverse[:size])[rank - 1]
    near = reverse <= p95 + .5
    far = reverse > 20
    return near, far, rank, min(size, int(far[:size].sum()) + size // 400)


def per_candidate_area(graph, counts, weights, *, native=None, uncovered=False):
    """Reduce CSR edge contributions for all rows in fixed ID order."""
    ids = graph.faces
    active = np.flatnonzero(np.diff(graph.offsets))
    result = np.zeros((len(graph.offsets) - 1, 4), np.float64)
    if not len(active):
        return result
    for level in range(2):
        mask = counts[level, ids] == (0 if uncovered else 1)
        if level == 0:
            mask &= graph.inside2
        if native is not None:
            mask &= native[level, ids]
        for region in range(2):
            result[active, level * 2 + region] = np.add.reduceat(
                weights[region, ids] * mask, graph.offsets[active]
            )
    return result


def search(graph, weights, reverse, start, *, layer, children=32, floor=8, sweeps=4, proposals=32768):
    size = len(start)
    selected = np.zeros(size * 2, dtype=bool)
    selected[start] = True
    if selected.sum() != size:
        raise ValueError("start has duplicate row")
    parent = np.arange(size * 2) % size // children
    quotas = np.bincount(parent[selected], minlength=size // children)
    validate_selection(start, layer, size, children, floor)
    native_selected = np.arange(size * 2) < size
    native = counts_for(graph, native_selected, weights.shape[1]) > 0
    current = counts_for(graph, selected, weights.shape[1])
    near, far, min_near, max_far = risk_flags(reverse, size)
    near_count, far_count = int(near[selected].sum()), int(far[selected].sum())
    if (native & (current == 0)).any() or near_count < min_near or far_count > max_far:
        raise ValueError("invalid initial coverage or risk")
    accepted, rounds = [], []
    rejection = {"coverage": 0, "risk": 0, "objective": 0}
    evaluated = 0
    for sweep in range(sweeps):
        start_eval, start_accept = evaluated, len(accepted)
        adds = np.flatnonzero(~selected)
        gain = per_candidate_area(graph, current, weights, uncovered=True)
        adds = sorted(adds.tolist(), key=lambda k: (*(-gain[k]), k))
        ranking = None
        for b in adds:
            if evaluated == proposals:
                break
            if selected[b]:
                continue
            if layer == 1:
                removes = [b + size if b < size else b - size]
            else:
                if ranking is None:
                    loss = per_candidate_area(graph, current, weights)
                    protected = per_candidate_area(graph, current, weights, native=native).sum(axis=1)
                    idx = np.flatnonzero(selected)
                    ranking = idx[np.lexsort((idx, -reverse[idx], loss[idx, 3], loss[idx, 2],
                                               loss[idx, 1], loss[idx, 0], protected[idx]))]
                p = parent[b]
                same = parent[ranking] == p
                legal = same if layer == 2 else (same | ((quotas[p] < 2 * children)
                                                          & (quotas[parent[ranking]] > floor)))
                removes = ranking[legal][:4]
            best = None
            for a in removes:
                if evaluated == proposals:
                    break
                evaluated += 1
                out = effect(graph, current, native, a, b, weights)
                if out is None:
                    rejection["coverage"] += 1
                    continue
                nn = near_count + int(near[b]) - int(near[a])
                ff = far_count + int(far[b]) - int(far[a])
                if nn < min_near or ff > max_far:
                    rejection["risk"] += 1
                    continue
                delta, updates = out
                key = tuple(0.0 if abs(v) <= EPS else v for v in delta)
                if key <= (0, 0, 0, 0):
                    rejection["objective"] += 1
                    continue
                priority = (key, -int(a))
                if best is None or priority > best[0]:
                    best = (priority, a, updates, nn, ff, delta)
            if best is not None:
                _, a, updates, near_count, far_count, delta = best
                selected[a], selected[b] = False, True
                quotas[parent[a]] -= 1
                quotas[parent[b]] += 1
                for level, (ids, counts) in enumerate(updates):
                    current[level, ids] = counts
                accepted.append(dict(sweep=sweep+1, evaluated=evaluated, remove=int(a), add=b, delta=delta))
                ranking = None
        if not np.array_equal(counts_for(graph, selected, weights.shape[1]), current):
            raise ValueError("incremental counts mismatch")
        rounds.append(dict(evaluated=evaluated-start_eval, accepted=len(accepted)-start_accept))
        if evaluated == proposals or len(accepted) == start_accept:
            break
    ids = np.flatnonzero(selected)
    validate_selection(ids, layer, size, children, floor)
    reason = "proposal_cap" if evaluated == proposals else ("no_accept" if not rounds[-1]["accepted"] else "sweep_cap")
    return ids, current, dict(rounds=rounds, proposals=evaluated, accepted=accepted, rejection=rejection, stop=reason)


def validate_selection(ids, layer, size, children, floor):
    if len(ids) != size or len(np.unique(ids)) != size or np.any((ids < 0) | (ids >= 2*size)):
        raise ValueError("bad selection IDs")
    slots = ids % size
    parent = slots // children
    quotas = np.bincount(parent, minlength=size//children)
    if layer == 1 and len(np.unique(slots)) != size:
        raise ValueError("paired child quota")
    if layer == 2 and np.any(quotas != children):
        raise ValueError("fixed parent quota")
    if layer == 3 and np.any((quotas < floor) | (quotas > children*2)):
        raise ValueError("variable parent quota")


def fps(points, size):
    selected = np.empty(size, np.int64)
    distance = np.full(len(points), np.inf)
    k = 0
    for j in range(size):
        selected[j] = k
        diff = points - points[k]
        np.minimum(distance, np.einsum("ij,ij->i", diff, diff), out=distance)
        distance[k] = -np.inf
        k = np.argmax(distance)
    return np.sort(selected)


def random_match(ids, fold, case, layer, *, children=32):
    import hashlib
    raw = f"2026120201|{fold}|{case}|{layer}".encode("utf-8")
    rng = np.random.Generator(np.random.PCG64(int.from_bytes(hashlib.sha256(raw).digest()[:16], "big")))
    size = len(ids)
    if layer == 1:
        pick = np.arange(size)
        pick[rng.choice(size, np.count_nonzero(ids >= size), replace=False)] += size
        return np.sort(pick)
    result = []
    for base in (0, size):
        for offset in range(0, size, children):
            lo = base + offset
            count = np.count_nonzero((ids >= lo) & (ids < lo + children))
            result.extend(lo + rng.choice(children, count, replace=False))
    return np.sort(result)

