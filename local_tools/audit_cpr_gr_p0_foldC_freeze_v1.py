"""Read the frozen Fold C outputs and independently rebuild the summaries."""

from collections import defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import tarfile
import time

import numpy as np


ROOT = Path(__file__).resolve().parents[1] / "outputs/bcsp_cpr_gr_p0_20261202_v2/gr_d_e_foldC_pending_v1"
REQUEST = ROOT / "GR_D_E_FoldC_dual_arm_execution_request_v1.json"
AUTH = ROOT / "GR_D_E_FoldC_user_authorization_v1.json"
RID = "b1773ef783935ff040c715181e497c0ec4642ddc4d22419e574c4dc392f5f182"
ARMS = ("GR-R", "GR-C")
CUTS = np.array([.5, 1., 2., 3.])


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def identity(path):
    with path.open("rb") as stream:
        return dict(path=str(path), bytes=path.stat().st_size,
                    sha256=hashlib.file_digest(stream, "sha256").hexdigest())


def exact(record):
    path = Path(record["path"])
    assert path.resolve() == path and identity(path) == {k: record[k] for k in ("path", "bytes", "sha256")}, path
    return path


def load(path):
    return json.loads(path.read_bytes())


def equal(a, b):
    if isinstance(b, dict):
        assert set(a) == set(b)
        for key in b:
            equal(a[key], b[key])
    elif isinstance(b, list):
        assert len(a) == len(b)
        for x, y in zip(a, b, strict=True):
            equal(x, y)
    elif isinstance(b, float):
        assert math.isclose(a, b, abs_tol=1e-8, rel_tol=0), (a, b)
    else:
        assert a == b, (a, b)


def donor_points(archive_path, cases):
    members = {entry["name"]: entry for case in cases for entry in case["donors"].values()}
    result = {}
    with tarfile.open(archive_path, "r|gz") as archive:
        for member in archive:
            if member.name in members:
                item = members[member.name]
                assert member.isfile() and member.name not in result and member.size == item["bytes"]
                with archive.extractfile(member) as stream:
                    body = stream.read()
                assert sha(body) == item["sha256"]
                with np.load(io.BytesIO(body), allow_pickle=False) as z:
                    points = z["prediction"]
                assert points.shape == (8192, 3) and points.dtype == np.float32
                assert sha(points.tobytes()) == item["arrays_sha256"]["prediction"]
                result[member.name] = points
    assert len(result) == len(members) == 210
    return result


def audit_case(case, atom, report, npz, row, donor, history):
    meta = case["case"]
    assert report["case_id"] == row["case_id"] == meta["case_id"] == atom["case_id"]
    assert report["counts"] == case["precondition"] and report["edges"] == case["csr_edges"]
    with np.load(atom["path"], allow_pickle=False) as z:
        bounds = json.loads(z["ledger"].tobytes())
        for key in ("parent", "retained", "removed", "eligible"):
            assert np.array_equal(z[key], npz[key]), (row["case_id"], key)
    assert report["bounds"] == bounds["bounds"] and report["weight_denominator"] == bounds["exact_area_denominator"]
    with np.load(case["parent_atoms"]["path"], allow_pickle=False) as z:
        risk, d_n = z["reverse"], z["distance_N"]
    with np.load(case["rr_scored"]["path"], allow_pickle=False) as z:
        d_parent = z["F_A1"]
    with np.load(meta["reference"]["path"], allow_pickle=False) as z:
        area, j = z["a_weights"], z["a_is_j"]
    base, native = (d[None, :] <= CUTS[:, None] for d in (d_parent, d_n))
    assert np.array_equal(base, npz["base"]) and np.array_equal(native, npz["native"])
    assert np.array_equal(d_parent, npz["A1_parent"])
    parent, retained, eligible = (npz[key] for key in ("parent", "retained", "eligible"))
    k = report["counts"]["k"]
    steps = report["certificates"]
    assert k == len(steps) == len(npz["removed"])
    assert [step["candidate"] for step in steps] == list(npz["GR-C_added"])
    for step in steps:
        key, bound = step["key"], step["remaining_bound"]
        assert len(key) == 9 and all(type(x) is int and x >= 0 for x in key[:7])
        assert key[7] == -risk[step["candidate"]] and key[8] == -step["candidate"]
        assert bound is not None and len(bound) == 9 and tuple(key) >= tuple(bound)
    assert report["effort"]["heap_recomputes"] >= k
    assert sum(not any(step["key"][:7]) for step in steps) == report["effort"]["zero_gain_steps"]
    expected_r = eligible[np.lexsort((eligible, risk[eligible]))[:k]]
    assert np.array_equal(npz["GR-R_added"], expected_r)
    raw = np.concatenate([donor[case["donors"][arm]["name"]] for arm in "NS"])
    norm = meta["normalization"]
    world = raw.astype(np.float64) * norm["scale"] + np.asarray(norm["center"])
    diagnostics = {}
    for arm in ARMS:
        saved = {key: npz[f"{arm}_{key}"] for key in ("added", "selected", "world", "normalized", "A1", "A2", "mask", "P_to_G", "G_to_P")}
        ids, added = saved["selected"], saved["added"]
        assert len(added) == len(set(added)) == k and np.isin(added, eligible).all()
        assert len(ids) == len(set(ids)) == 8192 and np.array_equal(ids, np.sort(np.r_[retained, added]))
        assert saved["normalized"].tobytes() == raw[ids].tobytes() and saved["world"].tobytes() == world[ids].tobytes()
        d, reverse = saved["A1"], saved["A2"]
        assert all(np.isfinite(saved[key]).all() and (saved[key] >= 0).all() for key in ("A1", "A2", "P_to_G", "G_to_P"))
        assert len(d) == len(area) and len(reverse) == len(saved["P_to_G"]) == len(saved["G_to_P"]) == 8192
        assert np.allclose(reverse, risk[ids], atol=1e-8, rtol=0)
        assert (reverse <= report["counts"]["line"]).all() and (np.sort(risk[ids]) <= np.sort(risk[parent])).all()
        mask = d[None, :] <= CUTS[:, None]
        assert np.array_equal(mask, saved["mask"]) and not (base & ~mask).any()
        out = report["arms"][arm]
        score = out["score"]["dense"]
        equal(score, out["independent_score"])
        m = row["results"][arm]["metrics"]
        equal(float(np.partition(reverse, 7782)[7782]), m["reverse_A2_P95_mm"])
        equal(float((reverse > 20).mean()), m["far20"])
        assert m["far20"] <= history["F-RR"]["dense"]["far20"]
        cd = [float(saved[key].mean()) for key in ("P_to_G", "G_to_P")]
        for key, value in zip(("CD_P_to_G_mm", "CD_G_to_P_mm", "CD_L1_mm"), (*cd, math.fsum(cd)/2), strict=True):
            equal(value, m[key])
        losses = {}
        for label, region in (("E", ~j), ("J", j)):
            total = area[region].sum()
            order = np.argsort(d[region], kind="stable")
            accum = np.cumsum(area[region][order])
            p95 = d[region][order[np.searchsorted(accum, .95*accum[-1])]]
            equal(float(p95), m[f"{label}_P95_mm"])
            for t, cut in enumerate(CUTS):
                equal(float(area[region & mask[t]].sum()/total), m[f"{label}_Cover_at_{cut:g}"])
                for label_before, before in (("native", native[t]), ("parent", base[t])):
                    new = mask[t]
                    values = [float(100*area[region & sub].sum()/total)
                              for sub in (~before & new, before & ~new, before & new, ~before & ~new)]
                    transfer = dict(zip(("Gain", "Loss", "Retained", "Miss", "Net"),
                                        (*values, values[0]-values[1]), strict=True))
                    equal(transfer, out[f"{label_before}_transfer"][f"{label}@{cut:g}"])
                    if label_before == "native" and cut >= 2:
                        field = f"native_loss_{label}@{cut:g}_pp"
                        equal(values[1], m[field])
                        assert not (region & before & ~new & base[t]).any()
                        losses[field] = values[1]
            indices, weights = (npz[f"{arm}_{label}_tail_{key}"] for key in ("ids", "weights"))
            ordered = np.flatnonzero(region)
            ordered = ordered[np.lexsort((ordered, -d_parent[ordered]))]
            assert np.array_equal(indices, ordered[:len(indices)]) and (weights > 0).all()
            assert np.array_equal(weights[:-1], area[indices[:-1]]) and weights[-1] <= area[indices[-1]]
            equal(float(weights.sum()), float(.05*total))
            delta = d[indices] - d_parent[indices]
            equal(float(np.average(delta, weights=weights)), m[f"{label}_tail_signed_mm"])
            equal(float(np.average(np.maximum(delta, 0), weights=weights)), m[f"{label}_tail_positive_mm"])
        severe = m["E_P95_mm"] > 20 or m["J_Cover_at_2"] == 0
        assert severe == out["severe_geometry"] == out["score"]["severe_geometry"] == row["results"][arm]["severe_geometry"]
        for key in score.keys() & m.keys():
            equal(score[key], m[key])
        diagnostics[arm] = dict(losses=losses, exceeds_risk_line=int((reverse > report["counts"]["line"]).sum()))
    return len(steps), diagnostics


def independent_summary(rows, sources, draws, comparisons):
    groups = defaultdict(list)
    for row in rows:
        groups[row["source_id"]].append(row)
    assert set(groups) == set(sources) and all(len(group) == 5 for group in groups.values())
    labels = list(rows[0]["results"])
    metrics = list(rows[0]["results"][ARMS[0]]["metrics"])
    defects = sorted({r["case_id"].split("__")[-1] for r in rows})
    severe = {arm: {r["case_id"] for r in rows if r["results"][arm]["severe_geometry"]} for arm in labels}

    def values(row, arm, metric):
        return row["results"][arm]["metrics"][metric]

    def units(metric):
        return 100 if metric == "far20" or "Cover_at_" in metric else 1

    def mean(values):
        values = list(values)
        return math.fsum(values)/len(values)

    absolute = {arm:{m: units(m)*mean(mean(values(row, arm, m) for row in groups[s]) for s in sources)
                     for m in metrics} for arm in labels}
    results = {}
    for left, right in comparisons:
        stats = {}
        for m in metrics:
            delta = {row["case_id"]: units(m)*(values(row, left, m)-values(row, right, m)) for row in rows}
            vector = [mean(delta[row["case_id"]] for row in groups[s]) for s in sources]
            boot = [mean(vector[i] for i in sample) for sample in draws.tolist()]
            loo = [mean(vector[:i] + vector[i+1:]) for i in range(len(vector))]
            stats[m] = dict(mean=mean(vector), by_source=vector, CI95=np.percentile(boot, [2.5,97.5]).tolist(),
                            LOO=[min(loo),max(loo)], positive=sum(x>0 for x in vector),
                            negative=sum(x<0 for x in vector), zero=sum(x==0 for x in vector),
                            by_defect={d:mean(delta[row["case_id"]] for row in rows if row["case_id"].endswith("__"+d))
                                       for d in defects})
        stats["severe"] = dict(new=sorted(severe[left]-severe[right]), rescued=sorted(severe[right]-severe[left]),
                               common=sorted(severe[left]&severe[right]), total_delta=len(severe[left])-len(severe[right]))
        results[left+" minus "+right] = stats
    return dict(source_ids=sources, comparisons=results, absolute=absolute,
                severe_cases={arm:sorted(ids) for arm, ids in severe.items()})


def audit():
    started = time.monotonic()
    q = load(REQUEST)
    assert identity(REQUEST)["sha256"] == RID == REQUEST.with_suffix(".json.sha256").read_text().split()[0]
    assert load(AUTH) == dict(scope=q["scope"], request_sha256=RID, explicit_user_authorization=True)
    assert q["single_attempt"] is True and q["automatic_retry"] is False
    out = Path(q["output"])
    finished = out/"completion.json"
    completion = load(finished)
    assert identity(finished)["sha256"] == "691e1e15bcbad662e9e130172b88131fc70a7c62cb4964fec9063ec66127442b"
    assert completion["status"] == "GR_D_E_COMPLETE_AWAITING_FREEZE" and completion["request_sha256"] == RID
    assert completion["cases"] == 105 and completion["arms"] == list(ARMS)
    for key in ("new_outputs", "new_primary_scores", "new_independent_scores", "reused_outputs",
                "reused_primary_scores", "reused_independent_scores", "historical_score_rows", "optimizer_steps"):
        assert completion[key] == q["plan_counts"][key]
    assert completion["forward"] == 0
    manifest = load(exact(q["anchors"]["gr_manifest"]))
    grc = load(exact(q["anchors"]["gr_c_audit"]))
    pilot = load(exact(q["anchors"]["gr_b_audit"]))
    assert grc["status"] == "PASS_FORMAL_READONLY_GR_C_FREEZE_AUDIT" and not grc["E05"]["strictly_excluded"]
    assert pilot["status"] == "PASS_FORMAL_READONLY_FREEZE_AUDIT" and pilot["outputs"] == q["pilot_outputs"]
    records = [*q["sources"], *q["anchors"].values(), *q["pilot_outputs"], *grc["outputs"],
               q["archive"], q["scorer"], q["metric"], q["bootstrap"]]
    cases = manifest["cases"]
    for case in cases:
        records.extend((case["case"]["reference"], case["case"]["point_file"], case["parent_atoms"],
                        case["mother_score"], case["rr_counts"], case["rr_scored"]))
    unique = {}
    for item in records:
        fields = {k:item[k] for k in ("path","bytes","sha256")}
        assert unique.setdefault(item["path"], fields) == fields
    assert len(unique) == 768
    for item in unique.values():
        exact(item)
    files = {r["name"]:r for r in completion["files"]}
    assert len(files) == len(completion["files"]) == 106
    assert set(files) == {"case_ledger.jsonl", "fold_summary.json", *(f"{i:03d}_case.npz" for i in range(1,105))}
    assert set(p.name for p in out.iterdir()) == set(files) | {"completion.json"}
    for name, item in files.items():
        exact(dict(path=str(out/name), bytes=item["bytes"], sha256=item["sha256"]))
    assert completion["ledger"] == files["case_ledger.jsonl"] and completion["summary"] == files["fold_summary.json"]
    rows = [json.loads(line) for line in (out/"case_ledger.jsonl").read_bytes().splitlines()]
    assert [r["case_id"] for r in rows] == q["case_ids"] == manifest["case_ids"]
    assert len(set(q["case_ids"])) == 105 and [row["case_id"] for row in rows if row["reused"]] == ["train__001__bilateral"]
    history = {row["case_id"]:row["results"] for row in map(json.loads,Path(q["anchors"]["rr_ledger"]["path"]).read_bytes().splitlines())}
    assert len(history) == 105
    donors = donor_points(Path(q["archive"]["path"]), cases)
    certs = 0
    native = {arm:[] for arm in ARMS}
    for i,(row,case,atom) in enumerate(zip(rows,cases,grc["outputs"],strict=True)):
        meta = case["case"]
        assert meta["fold"] == "C" and row["source_id"] == meta["source_id"] and row["reused"] is (i == 0)
        if i:
            name = f"{i:03d}_case.npz"
            assert row["evidence"] == [files[name]] and all(v >= 0 and math.isfinite(v) for v in row["phases_s"].values())
            packet_path = out/name
        else:
            assert row["evidence"] == q["pilot_outputs"]
            packet_path = Path(q["pilot_outputs"][0]["path"])
        mother = load(Path(case["mother_score"]["path"]))
        historical = {**{key:mother["results"][key] for key in ("N","S","O1","F")}, **history[row["case_id"]]}
        for arm,saved in historical.items():
            values = row["results"][arm]
            assert values["severe_geometry"] == saved["severe_geometry"]
            for metric in saved["dense"].keys() & values["metrics"].keys():
                equal(saved["dense"][metric], values["metrics"][metric])
        with np.load(packet_path,allow_pickle=False) as packet:
            report = json.loads(packet["report"].tobytes()) if i else load(Path(q["pilot_outputs"][1]["path"]))
            count, details = audit_case(case,atom,report,packet,row,donors,historical)
        certs += count
        for arm in ARMS:
            native[arm].append(details[arm]["losses"])
    assert certs == grc["capacity_totals"]["k"] == 58631
    draws = np.load(q["bootstrap"]["path"],allow_pickle=False)
    assert draws.shape == (2000,21) and np.all((draws >= 0) & (draws < 21))
    rebuilt = independent_summary(rows,q["source_ids"],draws,q["comparisons"])
    equal(rebuilt,load(out/"fold_summary.json"))
    assert 0 < completion["elapsed_s"] <= q["limits"]["seconds"]
    assert 0 < completion["rss_peak_bytes"] <= q["limits"]["rss_bytes"]
    assert completion["minimum_disk_bytes"] >= q["limits"]["disk_bytes"]
    assert sum((out/name).stat().st_size for name in files) <= q["limits"]["output_bytes"]
    resource = dict(run_s=completion["elapsed_s"], audit_compute_s=time.monotonic()-started,
                    prior_s=q["budget"]["prior_reserved_or_spent_s"], rss_peak_bytes=completion["rss_peak_bytes"],
                    minimum_disk_bytes=completion["minimum_disk_bytes"])
    assert resource["audit_compute_s"] <= q["budget"]["external_audit_reserve_s"]
    assert sum(resource[key] for key in ("run_s","audit_compute_s","prior_s")) <= q["budget"]["cumulative_s"]
    diagnostics = {arm:dict(zero_loss_all_four=sum(all(x==0 for x in d.values()) for d in ls),
                              per_case_max={key:max(d[key] for d in ls) for key in ls[0]}) for arm,ls in native.items()}
    return dict(status="PASS_FORMAL_READONLY_GR_D_E_FREEZE_AUDIT",request=identity(REQUEST),
                authorization=identity(AUTH),completion=identity(finished),output_files=list(files.values()),
                source_code=identity(Path(__file__).resolve()),input_hashes_verified=len(unique),cases=105,sources=21,
                paired_groups=11,absolute_arms=8,pilot_reuse=1,greedy_certificates_checked=certs,
                resources=resource,zero_activity=dict(new_nn=0,new_point_sets=0,new_scoring_runs=0,model=0,updates=0),
                native_loss_diagnostics=diagnostics,
                scope="Frozen distance and certificate consistency plus independent source aggregation. Coordinate replay belongs to GR-e.",
                independently_recomputed=rebuilt)


if __name__ == "__main__":
    receipt = audit()
    path = ROOT/"GR_D_E_FoldC_formal_readonly_freeze_receipt_v1.json"
    raw = (json.dumps(receipt,allow_nan=False,indent=2)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw
    print(json.dumps(dict(record=identity(path),**{k:receipt[k] for k in
          ("status","resources","native_loss_diagnostics","greedy_certificates_checked")})))
