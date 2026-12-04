"""Independent read-only verification of the completed DS-B engineering pilot."""
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import psutil
from scipy.spatial import cKDTree


def record(path):
    with path.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(path=str(path), sha256=sha, bytes=path.stat().st_size)


def verify(item):
    p = Path(item["path"])
    assert p == p.resolve(strict=True) and p.is_file() and record(p) == item
    return p


def arrays(path):
    with np.load(path, allow_pickle=False) as pack:
        return {k: pack[k] for k in pack.files}


def labeled_edges(anchors, points, radius):
    """Independent sparse distance enumeration, then direct FP64 closed-ball classification."""
    tree = cKDTree(points)
    for begin in range(0, len(anchors), 4096):
        xyz = anchors[begin:begin+4096]
        edges = cKDTree(xyz).sparse_distance_matrix(
            tree, radius + 8 * np.spacing(radius), output_type="coo_matrix")
        d = np.linalg.norm(xyz[edges.row] - points[edges.col], axis=1)
        mask = d <= radius
        yield begin, len(xyz), edges.row[mask], edges.col[mask]


def recount(anchors, points, radius, active):
    n = np.zeros(len(anchors), np.int32)
    sole = np.full(len(anchors), -1, np.int32)
    for lo, width, i, j in labeled_edges(anchors, points, radius):
        inside = active[j]
        i, j = i[inside], j[inside]
        counts = np.bincount(i, minlength=width)
        n[lo:lo+width] = counts
        unique = counts[i] == 1
        sole[lo+i[unique]] = j[unique]
    return n, sole


def truth_check(p, truth, ref):
    f, t = p["f"], p["t"]
    assert f.shape == (8192,) and np.all(np.diff(f) > 0) and np.all(np.isin(t, p["eligible"]))
    assert len(set(t)) == len(set(p["l"])) == len(t) == p["k"] <= 409
    assert not set(f) & set(p["l"])
    assert np.array_equal(p["states"], sorted({0, len(t)//2, max(0,len(t)-1)}))
    for key in ("ids", "states", "offsets"):
        assert np.array_equal(p[key], truth[key]), key
    a, w, j = ref["A1"], ref["A1_area"], ref["A1_is_J"]
    assert a.dtype == np.float64 and w.dtype == np.float64 and j.dtype == bool
    valid = (np.isfinite(a).all() and np.isfinite(w).all() and (w > 0).all() and j.any() and (~j).any())
    assert valid
    points = p["u"][f]
    for ti, radius in enumerate((2., 3.)):
        base_count = base_values = None
        for i, prefix in enumerate([*p["states"], len(t)]):
            active = ~np.isin(f, t[:prefix])
            counts, sole = recount(a, points, radius, active)
            if base_count is None:
                base_count = counts
            if i == len(p["states"]):
                assert np.array_equal(truth["final_loss"][:,ti], (base_count > 0) & (counts == 0))
                continue
            sl = slice(*p["offsets"][i:i+2])
            rows = p["ids"][sl]
            assert np.array_equal(rows, f[active & np.isin(f, p["eligible"])])
            assert truth["depleted_count"][i,ti] == ((base_count >= 2) & (counts == 0)).sum()
            assert truth["new_unique_count"][i,ti] == ((base_count >= 2) & (counts == 1)).sum()
            costs = []
            for ri, mask in enumerate((~j,j)):
                unique = (sole >= 0) & mask
                weighted = np.bincount(sole[unique], weights=w[unique], minlength=len(f))
                assert np.isclose(weighted.sum(), w[unique].sum(), rtol=1e-12, atol=0)
                cost = weighted[np.searchsorted(f, rows)] * (100 / w[mask].sum())
                costs.append(cost)
                np.testing.assert_allclose(truth["true_pp"][sl,2*ti+ri], cost, rtol=1e-12, atol=0)
            if base_values is None:
                base_values = dict(zip(rows, zip(*costs), strict=True))
            origin = np.asarray([base_values[r] for r in rows]).reshape(-1,2)
            predicted = np.asarray(costs).T
            assert np.array_equal(truth["emergent"][sl,2*ti:2*ti+2],
                                  (origin == 0) & (predicted > 0) & (prefix > 0))


def run(request_path):
    started = time.monotonic()
    q = json.loads(request_path.read_bytes())
    qrec = record(request_path)
    out = Path(q["output"])
    p = out/"completion.json"
    done = json.loads(p.read_bytes())
    barrier = out/"visible_barrier.json"
    attempt = json.loads((out/"attempt.json").read_bytes())
    ids = ["train__052__"+kind for kind in
           ("bilateral","frontoorbital","parietotemporal","random_1","random_2")]
    assert done["status"] == "COMPLETE_AWAITING_FREEZE" and not (out/"failure.json").exists()
    assert attempt == dict(request_sha256=qrec["sha256"], order=ids)
    assert done["request_sha256"] == qrec["sha256"] and q["order"] == ids
    assert done["counts"] == dict(cases=5, gd_readout=15, donor_forward=0, fc=0, optimizer_steps=0)
    assert json.loads(barrier.read_bytes()) == done["reports"]["visible"]
    bytes_out = sum(x.stat().st_size for x in out.iterdir())
    assert bytes_out <= q["limits"]["output_bytes"] and 0 < done["wall_s"] <= q["limits"]["seconds"]
    assert len(list(out.iterdir())) == 33
    case_wall, entries, clocks, actual_reports = {}, [], {}, {}
    state = None
    for mode in ("visible","truth"):
        reports = done["reports"][mode]
        assert [r["case_id"] for r in reports] == ids
        for r in reports:
            cid = r["case_id"]
            name = cid+"_"+mode
            atom = verify(r["artifact"])
            assert atom == out/(name+".npz") and r["mode"] == mode
            so, se = (out/(name+x) for x in (".stdout",".stderr"))
            assert json.loads(so.read_bytes()) == {k:v for k,v in r.items() if k!="sampled_peak_rss_bytes"}
            assert not se.stat().st_size and 0 < r["sampled_peak_rss_bytes"] <= q["limits"]["rss_bytes"]
            assert (atom.stat().st_mtime_ns <= barrier.stat().st_mtime_ns if mode == "visible"
                    else barrier.stat().st_mtime_ns <= so.stat().st_birthtime_ns)
            span = (so.stat().st_mtime_ns-so.stat().st_birthtime_ns)/1e9
            assert span > 0
            inside = sum(v for k,v in r["stats"].items() if k.endswith("_s"))
            assert 0 <= inside <= span + .1
            case_wall[cid] = case_wall.get(cid,0) + span
            clocks[name] = span
            if mode=="visible":
                assert r["stats"]["gd_calls"] == 3
                identity = (r["stats"]["state_sha256"],r["stats"]["rng_sha256"])
                if state is None:
                    state = identity
                assert state == identity
            entries.append(r["artifact"])
            actual_reports[name] = r
    assert sum(case_wall.values()) <= done["wall_s"] + .1
    checks = []
    for cid in ids:
        v, t = [arrays(out/(cid+"_"+x+".npz")) for x in ("visible","truth")]
        x = q["cases"][cid]
        ref = arrays(verify(x["reference"]))
        frozen_input = arrays(verify(x["visible"]))
        assert np.array_equal(v["u"], frozen_input["world"]) and np.array_equal(v["f"],frozen_input["F"])
        assert all(k["case_id"].item()==cid for k in (v,t))
        assert len(ref["A1"]) == x["a1_rows"] == actual_reports[cid+"_truth"]["stats"]["a1_rows"]
        assert len(v["states"]) == actual_reports[cid+"_truth"]["stats"]["states"] == 3
        assert len(v["t"]) == actual_reports[cid+"_visible"]["stats"]["k"]
        truth_check(v,t,ref)
        checks.append(dict(case_id=cid, states=len(v["states"]), a1_rows=len(ref["A1"]),
                           k=int(v["k"]), capacity_alternatives=len(v["alternatives"])))
    audit_s = time.monotonic()-started
    max_case = max(case_wall.values())
    projected = max_case*50*1.3
    envelope, reserve = 5400, 1080
    remaining = envelope-reserve-done["wall_s"]-audit_s
    return dict(status="FORMAL_READONLY_DS_B_PILOT_FREEZE_PASS", artifacts=entries,
                request=qrec, completion=record(p), barrier=record(barrier), checks=checks,
                scope=dict(new_gd_readout=0, new_model_forwards=0, new_training=0, label_scope=ids),
                evidence_limit="GD readout and policy agreements audited from run receipts and frozen IDs; "
                               "unserialized full scores were not regenerated.",
                phase_seconds=clocks, case_seconds=case_wall, run_wall_s=done["wall_s"],
                audit_wall_s=audit_s, output_bytes=bytes_out,
                peak_rss_bytes=max(x["sampled_peak_rss_bytes"] for x in actual_reports.values()),
                budget=dict(envelope_s=envelope, audit_reserve_s=reserve,
                            remaining_excluding_reserve_s=remaining, projected_ca50_probe_s=projected,
                            projection_method="max paired process wall from file times × 50 × 1.3",
                            ca_selection_full_scoring_cost="not measured by this pilot"),
                memory_snapshot_bytes=psutil.virtual_memory().available,
                decision=("CA50_PROBE_PREPARATION_ONLY" if projected <= remaining
                          else "DS_RESOURCE_HOLD"))


if __name__ == "__main__":
    import sys
    request, receipt = (Path(arg).resolve() for arg in sys.argv[1:])
    assert receipt.parent == request.parent and not receipt.exists()
    data = run(request)
    payload = (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+"\n").encode()
    with receipt.open("xb") as f:
        f.write(payload)
    assert receipt.read_bytes() == payload
    print(data["status"], data["decision"], data["budget"], data["audit_wall_s"])
