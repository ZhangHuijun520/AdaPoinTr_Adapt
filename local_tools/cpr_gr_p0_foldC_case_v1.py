"""Fold C case worker derived from audited GR-b v2, bound to GR-c atoms."""

import time

import cpr_gr_p0_c001_once_v2 as pilot_entry

np, cKDTree = pilot_entry.np, pilot_entry.cKDTree
pilot, rr, prior, audit = pilot_entry.pilot, pilot_entry.rr, pilot_entry.prior, pilot_entry.audit
core, fold = pilot_entry.core, pilot_entry.fold
require, read_arrays = pilot_entry.require, pilot_entry.read_arrays
bitmaps, ARMS = pilot_entry.bitmaps, pilot_entry.ARMS


def compute(case, donor_pair, ref, gt, norm, histories, frozen_contract, scorer, metric, phases):
    def mark(label, started):
        phases[label] = time.monotonic() - started
        return time.monotonic()

    t = time.monotonic()
    n, s = donor_pair
    data = read_arrays(case["parent_atoms"], (
        "csr_offsets", "csr_faces", "csr_inside2", "ids_F", "reverse", "native", "distance_N", "distance_F",
    ))
    rr_data = read_arrays(case["rr_scored"], ("F_A1",))
    parent, bounds, recorded = frozen_contract
    normalized = np.concatenate((n["prediction"], s["prediction"]))
    require(pilot.sha(gt.tobytes()) == case["case"]["target_array_sha256"], "frozen G rows")
    points = metric.world_points(normalized, norm)
    a2 = metric.a2_reference(ref)[0]
    gt = metric.world_points(gt, norm)
    centers, area, j = (ref[name] for name in ("a_centers", "a_weights", "a_is_j"))
    require(len(centers) == case["a1_rows"] and len(data["csr_faces"]) == case["csr_edges"], "frozen geometry counts")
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
    require(recorded["counts"] == counts and recorded["exact_area_denominator"] == denominator,
            "GR-c bound identity")
    for key, expected in (("parent", parent), ("removed", exchange.removed),
                          ("retained", exchange.retained), ("eligible", exchange.eligible)):
        require(np.array_equal(recorded[key], expected), "GR-c shared ID mismatch " + key)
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
        prior.same(replay, histories[1][label], label + " mother score")
    replay, _ = rr.score_selection(pilot, scorer, metric, n, s, parent, ref, a2, gt, norm)
    # The scorer aggregates in row order. The frozen parent is stored in its original order.
    prior.same(replay["dense"], histories[0]["dense"], "F-RR historical dense score")
    require(replay["severe_geometry"] == histories[0]["severe_geometry"], "F-RR severe status")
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
        targets = {"E@0.5": (~j, 0), "J@2": (j, 2)}
        targets.update({f"N_{label}@{core.THRESHOLDS[tier]:g}": (region & native[tier], tier)
                        for label, region in (("E", ~j), ("J", j)) for tier in (2, 3)})
        for label, (target, tier) in targets.items():
            require(int(weights[target & current[tier]].sum()) <= bounds[label]["covered_upper"],
                    "selected set exceeds GR-c bound " + label)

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

