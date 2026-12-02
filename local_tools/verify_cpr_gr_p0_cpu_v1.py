"""Artificial CPU contracts. No experiment files are consumed."""

import itertools
import json
import math
from dataclasses import replace
from fractions import Fraction

import numpy as np

import cpr_gr_p0_core_v1 as gr


def require_error(operation):
    try:
        operation()
    except ValueError:
        return
    raise AssertionError("invalid input accepted")


def geometry_contract():
    axis = [0.0]
    for cut in (0.5, 1.0, 2.0, 3.0):
        axis.extend((np.nextafter(cut, 0.0), cut, np.nextafter(cut, np.inf)))
    centers = np.zeros((len(axis), 3))
    centers[:, 0] = axis
    points = np.zeros((3, 3))
    keep = np.flatnonzero(centers[:, 0] <= 3.0).astype(np.int32)
    offsets = np.array([0, len(keep), len(keep), 2 * len(keep)], dtype=np.int64)
    faces = np.tile(keep, 2)
    inside2 = centers[faces, 0] <= 2.0
    graph = gr.rethreshold(points, centers, offsets, faces, inside2, block=3)
    for tier, cut in enumerate((0.5, 1.0, 2.0, 3.0)):
        assert np.array_equal(graph.coverage([0, 2])[tier], centers[:, 0] <= cut)
    assert not graph.coverage([1]).any()
    broken = faces.copy()
    broken[3] = broken[2]
    require_error(lambda: gr.rethreshold(points, centers, offsets, broken, inside2, block=3))
    require_error(lambda: gr.rethreshold(points, centers, offsets, faces, ~inside2))
    require_error(
        lambda: gr.rethreshold(
            points[:1], centers, np.array([0, len(axis)], dtype=np.int64),
            np.arange(len(axis), dtype=np.int32), centers[:, 0] <= 2,
        )
    )
    empty = gr.rethreshold(
        points, centers, np.zeros(4, dtype=np.int64), faces[:0], inside2[:0],
    )
    assert not empty.coverage(range(3)).any()


def exchange_contract():
    offsets = np.zeros(16385, dtype=np.int64)
    parent = np.arange(8192)
    for h in (0, 409, 410, 636):
        reverse = np.zeros(16384)
        reverse[:h] = 3.0
        reverse[h] = 0.5
        reverse[8193] = 0.5
        exchange = gr.freeze_exchange(parent, parent, reverse, offsets)
        assert exchange.limit == 0.5
        assert exchange.high_count == h
        assert exchange.minimum == max(0, h - 409)
        assert np.array_equal(exchange.removed, np.arange(h))
        assert 8193 in exchange.eligible and h in exchange.retained
        added = gr.risk_order(exchange.eligible, reverse, h)
        final = gr.selection_ids(exchange, added)
        assert len(final) == 8192 and np.count_nonzero(reverse[final] > 0.5) == 0
        assert reverse[final].max() <= exchange.limit
        if h > 1:
            require_error(lambda: gr.selection_ids(exchange, np.repeat(added[0], h)))
    duplicate = parent.copy()
    duplicate[-1] = duplicate[0]
    require_error(lambda: gr.freeze_exchange(duplicate, parent, reverse, offsets))
    supported = offsets.copy()
    supported[1:] = 1
    require_error(lambda: gr.freeze_exchange(parent, parent, reverse, supported))
    require_error(lambda: gr.freeze_exchange(parent, parent + 8192, reverse, offsets))
    reverse[:] = 2.0
    reverse[8192:8192 + 7783] = 0.0
    parent = np.r_[np.arange(1000), np.arange(8192, 8192 + 7192)]
    exchange = gr.freeze_exchange(parent, parent, reverse, offsets)
    assert (exchange.high_count, exchange.minimum, len(exchange.removed)) == (1000, 591, 591)
    final = gr.selection_ids(exchange, exchange.eligible)
    assert sum(reverse[final] > exchange.limit) == 409
    assert sorted(reverse[final])[7782] <= exchange.limit < sorted(reverse[final])[7783]
    assert np.all(np.sort(reverse[final]) <= np.sort(reverse[parent]))


def independent_replay(edges, integer_weights, is_e, native, base, eligible, reverse, steps):
    def actual_key(candidate):
        row = edges[candidate]
        weighted = lambda region: sum(integer_weights[i] for i in region)
        e0 = {i for i, t in row.items() if t == 0 and is_e[i]} - covered[0]
        e2 = {i for i, t in row.items() if t <= 2 and is_e[i]} - covered[2]
        j2 = {i for i, t in row.items() if t <= 2 and not is_e[i]} - covered[2]
        e3 = {i for i in row if is_e[i]} - covered[3]
        j3 = {i for i in row if not is_e[i]} - covered[3]
        return (*map(weighted, (e0, j2 & native[2], e2 & native[2], j2, e2, j3, e3)),
                -float(reverse[candidate]), -candidate)

    covered = [set(row) for row in base]
    available = set(eligible)
    for step in steps:
        keys = {candidate: actual_key(candidate) for candidate in available}
        expected = max(keys, key=keys.get)
        assert (step.candidate, step.key) == (expected, keys.pop(expected))
        if keys:
            assert max(keys.values()) <= step.remaining_bound <= step.key
        else:
            assert step.remaining_bound is None
        available.remove(expected)
        for t, row in enumerate(covered):
            row.update(i for i, tier in edges[expected].items() if tier <= t)
    return covered


def greedy_and_bounds_contract():
    rng = np.random.default_rng(20261202)
    totals = {"graphs": 0, "greedy_steps": 0, "subsets": 0, "area_bounds": 0}
    for graph_index in range(36):
        face_count = 9
        if graph_index == 0:
            edges = [{} for _ in range(8)]
        elif graph_index == 1:
            edges = [{0: 0, 1: 2}, {0: 0}, {2: 0}, {1: 2, 3: 3}, {}, {4: 2}, {}, {1: 1}]
        else:
            edges = [
                {f: int(rng.integers(0, 4)) for f in range(face_count) if rng.random() < 0.32}
                for _ in range(8)
            ]
        offsets = np.r_[0, np.cumsum([len(row) for row in edges])]
        faces = np.array([i for row in edges for i in row], dtype=np.int32)
        tiers = np.array([t for row in edges for t in row.values()], dtype=np.uint8)
        graph = gr.Graph(offsets, faces, tiers, face_count)
        floats = np.array([0.25, 1.5, 3.0, 1, 7.25, 1, 5, 1, 5], dtype=np.float64)
        if graph_index % 3 == 1:
            floats[0] = np.nextafter(0.0, 1.0)
        weights, denominator = gr.exact_areas(floats)
        independent = [Fraction(float(area)) * denominator for area in floats]
        assert all(f.denominator == 1 for f in independent)
        if graph_index % 3 == 1:
            assert weights.dtype == np.dtype(object)
        else:
            assert weights.dtype == np.dtype(np.int64)
        independent = list(map(int, independent))
        assert independent == list(weights)
        is_e = np.arange(face_count) % 2 == 0
        reverse = np.array([1, 1, 3, 2, 2, 6, 0, 0], dtype=np.float64)
        eligible = np.arange(6)

        def ref_set(ids, band):
            return {i for j in ids for i, tier in edges[j].items() if tier <= band}

        native = [ref_set([7, 0], t) for t in range(4)]
        base = [ref_set([6, 7], t) for t in range(4)]
        n_arr = np.array([[f in row for f in range(face_count)] for row in native])
        b_arr = np.array([[f in row for f in range(face_count)] for row in base])
        for k in range(7):
            steps, covered, counters = gr.coverage_order(
                graph, weights, is_e, n_arr, b_arr, eligible, reverse, k,
            )
            verified = independent_replay(
                edges, independent, is_e, native, base, eligible, reverse, steps,
            )
            assert verified == [set(np.flatnonzero(row)) for row in covered]
            assert np.all(covered | ~b_arr)
            assert counters["heap_recomputes"] >= k
            if k:
                bad = [replace(steps[0], key=(steps[0].key[0] + 1, *steps[0].key[1:])), *steps[1:]]
                try:
                    independent_replay(edges, independent, is_e, native, base, eligible, reverse, bad)
                except AssertionError:
                    pass
                else:
                    raise AssertionError("tampered key accepted")
            optimum = sorted((float(reverse[j]), j) for j in eligible)[:k]
            assert [j for _, j in optimum] == list(gr.risk_order(eligible, reverse, k))
            for tier, region in itertools.product(range(4), (is_e, ~is_e, ~is_e & n_arr[2])):
                bounds = gr.area_bound(graph, weights, region, b_arr[tier], eligible, k, tier)
                target = set(np.flatnonzero(region))
                residual = target - base[tier]
                weight = lambda rows: sum(independent[i] for i in rows)
                possible = ref_set(eligible, tier) & residual
                top = sorted((weight(ref_set([j], tier) & residual) for j in eligible), reverse=True)
                assert bounds["union_new_area"] == weight(possible)
                assert bounds["top_k_new_area"] == sum(top[:k])
                assert bounds["unreachable_area"] == weight(residual - possible)
                for subset in itertools.combinations(eligible, k):
                    assert weight((ref_set(subset, tier) | base[tier]) & target) <= bounds["covered_upper"]
                totals["subsets"] += math.comb(len(eligible), k)
                totals["area_bounds"] += 1
            totals["greedy_steps"] += k
        totals["graphs"] += 1
    return totals


if __name__ == "__main__":
    geometry_contract()
    exchange_contract()
    result = greedy_and_bounds_contract()
    print(json.dumps({"status": "PASS", "artificial_only": True, **result}, sort_keys=True))
