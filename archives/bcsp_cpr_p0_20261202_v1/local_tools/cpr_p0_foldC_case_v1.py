"""Fold C scoring using the frozen pilot operators and O1-only path."""
import sys
import time

import numpy as np

def score_case(pilot, core, bind, case_id, output):
    SIZE = pilot.SIZE
    pilot.require(output.is_dir() and not any(output.iterdir()), "fresh case staging directory")
    for name in ("torch", "mamba_ssm"):
        pilot.require(name not in sys.modules, "model runtime imported")
    fold = "C"
    scorer = pilot.load_bound(bind["assets"]["scorer"], "cpr_frozen_scorer")
    metric = pilot.load_bound(bind["assets"]["metrics"], "cpr_frozen_metric")
    times = {}
    start = time.monotonic()
    n, s, ref, gt, norm, old = pilot.load_case(bind, case_id)
    pred = np.concatenate([n["prediction"], s["prediction"]])
    world = metric.world_points(pred, norm)
    centers = ref["a_centers"]
    a2 = metric.a2_reference(ref)[0]
    gt = metric.world_points(gt, norm)
    weights = core.weights_pp(ref["a_weights"], ref["a_is_j"])
    times["load"] = time.monotonic()-start
    t = time.monotonic()
    nn, dn = pilot.original_score(scorer, metric, n, ref, a2, gt, norm)
    ss, ds = pilot.original_score(scorer, metric, s, ref, a2, gt, norm)
    pilot.check_historical(nn, old["N"])
    pilot.check_historical(ss, old["S"])
    times["historical_score_replay"] = time.monotonic()-t
    t = time.monotonic()
    graph = core.build_graph(world, centers)
    native, union = [np.asarray([d <= x for x in core.THRESHOLDS]) for d in (dn, np.minimum(dn, ds))]
    pilot.require(np.array_equal(core.counts_for(graph, np.arange(2*SIZE)<SIZE, len(dn)) > 0, native),
            "native graph mask differs from scorer")
    pilot.require(np.array_equal(core.counts_for(graph, np.ones(2*SIZE,bool), len(dn)) > 0, union),
            "union graph mask differs from scorer")
    reverse = metric.nearest(world, a2)
    times["graph_and_risk_audit"] = time.monotonic()-t
    del a2
    t = time.monotonic()
    selections = {"F": core.fps(world, SIZE)}
    times["FPS"] = time.monotonic()-t
    t = time.monotonic()
    initial = np.arange(SIZE, dtype=np.int64)
    ids, counts, trace = core.search(graph, weights, reverse, initial, layer=1)
    selections["O1"] = ids
    selections["Rand1"] = core.random_match(ids, fold, case_id, 1)
    times["O1"] = time.monotonic()-t
    a2 = metric.a2_reference(ref)[0]
    t = time.monotonic()
    results = {"N": nn, "S": ss}
    dist = {"N": dn, "S": ds}
    for arm, ids in selections.items():
        arr = dict(n, prediction=pred[ids], parent_index=(ids % SIZE)//32)
        results[arm], dist[arm] = pilot.original_score(scorer, metric, arr, ref, a2, gt, norm)
        mask = np.asarray([dist[arm] <= threshold for threshold in core.THRESHOLDS])
        pilot.require(not (mask & ~union).any(), "union bound")
        if arm == "O1":
            pilot.require(np.array_equal(mask, (counts > 0)) and not (native & ~mask).any(), "hard mask scorer audit")
            replayed = pilot.independent_trace(core, graph, ids, initial, trace, native, reverse, 1)
            pilot.require(np.array_equal(replayed, mask), "trace/scorer coverage")
            pilot.require(results[arm]["dense"]["reverse_A2_P95_mm"] <= nn["dense"]["reverse_A2_P95_mm"]+.5
                    and round(SIZE*results[arm]["dense"]["far20"]) <= round(SIZE*nn["dense"]["far20"])+20,
                    "original scorer risk")
    transfers = {}
    for arm, d in dist.items():
        mask = np.asarray([d <= threshold for threshold in core.THRESHOLDS])
        part = {}
        for j, tau in enumerate(core.THRESHOLDS):
            nmask, pmask = native[j], mask[j]
            terms = [weights[:, v].sum(axis=1) for v in
                     (~nmask & pmask, nmask & ~pmask, nmask & pmask, ~nmask & ~pmask)]
            pilot.require(np.allclose(np.sum(terms, axis=0), 100, rtol=0, atol=1e-8), "area conservation")
            pilot.require(np.allclose(terms[0]-terms[1], weights[:, pmask].sum(axis=1)-weights[:, nmask].sum(axis=1),
                                rtol=0, atol=1e-8), "transfer conservation")
            part[str(tau)] = {r: dict(zip(("Gain", "Loss", "Retained", "Miss", "Net"),
                                        [float(v[k]) for v in (*terms, terms[0]-terms[1])]))
                              for k, r in enumerate(("J", "E"))}
        transfers[arm] = part
    times["independent_final_scoring_audit"] = time.monotonic()-t
    with (output/"arrays.npz").open("xb") as stream:
        np.savez_compressed(stream, csr_offsets=graph.offsets, csr_faces=graph.faces, csr_inside2=graph.inside2,
                            reverse=reverse, native=native, union=union,
                            **{f"ids_{k}":v for k,v in selections.items()},
                            **{f"distance_{k}":v for k,v in dist.items()})
    array_sha = pilot.sha((output/"arrays.npz").read_bytes())
    pilot.save(output/"case_result.json", dict(fold=fold, case_id=case_id, times=times, results=results, transfers=transfers,
         traces={"O1":trace}, union_coverage_pp=[(weights[:,m].sum(axis=1)).tolist() for m in union],
         edges=len(graph.faces), array_sha256=array_sha, full_cpu_scores=len(results),
         model_loads=0, forward_calls=0, optimizer_steps=0, seconds=time.monotonic()-start))


