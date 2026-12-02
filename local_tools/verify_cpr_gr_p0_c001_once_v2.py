"""Exercise the production GR-b entry in a subprocess using only synthetic geometry."""

from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

import cpr_gr_p0_c001_once_v2 as entry
import cpr_p0_core_v1 as mother_core
import numpy as np

pilot, rr, gr, prior = entry.pilot, entry.rr, entry.core, entry.prior
HERE = Path(__file__).resolve().parent


def fixture(root, fault=None):
    def put(name, value):
        path = root / name
        pilot.save(path, value)
        return prior.record(path)

    asset_dir = HERE.parent / "outputs"
    scorer_file = prior.record(asset_dir / "bcsp_oasg_20261124_v1/p4_cpu_scoring_v1/oasg_ba_d_score_v1.py")
    metric_file = prior.record(asset_dir / "cranial_bcsp_geov1_20261024/blue_pair_eval_v1/bcsp_eval_metrics_v1.py")
    scorer = pilot.load_bound(scorer_file, "gr_fixture_scorer")
    metric = pilot.load_bound(metric_file, "gr_fixture_metrics")
    n = np.zeros((8192, 3), dtype=np.float32)
    n[4096:, 0] = 10
    n[1:9, 0] = 38
    s = n.copy()
    s[1:9, 0] = [20., 20.25, 19.5, 21., 22., 9.75, 0, 0]
    centers = np.array([[0., 0, 0], [10., 0, 0], [20., 0, 0], [22., 0, 0], [0.25, 0, 0], [3.5, 0, 0]])
    norm = dict(center=[1., 2., 3.], scale=1.0)
    ref = dict(a_centers=metric.world_points(centers, norm), a_weights=np.array([2., 3., 7., 1., 1.5, 5.]),
               a_is_j=np.array([False, True, True, False, False, False]), a_axes=np.zeros(len(centers), np.int64),
               affine=np.eye(3), origin=np.zeros(3))
    for name, arrays in (("ref", ref), ("point", dict(implant=s))):
        (root / (name + ".npz")).write_bytes(entry.fold.raw_npz(arrays))
    qpts = np.zeros((256, 3), np.float32)
    common = dict(coarse=qpts, S=qpts, delta=qpts, parent_index=np.arange(8192)//32, token_index=np.arange(256))
    donor = {arm: dict(common, prediction=rows) for arm, rows in (("N", n), ("S", s))}
    members = {}
    tar_path = root / "donors.tar.gz"
    with tarfile.open(tar_path, "x:gz") as tar:
        for arm, arrays in donor.items():
            raw = entry.fold.raw_npz(arrays)
            info = tarfile.TarInfo(arm + ".npz")
            info.size = len(raw)
            tar.addfile(info, BytesIO(raw))
            members[arm] = dict(name=info.name, bytes=info.size, sha256=pilot.sha(raw),
                                arrays_sha256={k: pilot.sha(v.tobytes()) for k, v in arrays.items()})
    a2 = metric.a2_reference(ref)[0]
    gt = metric.world_points(s, norm)
    world = metric.world_points(np.concatenate((n, s)), norm)
    graph = mother_core.build_graph(world, ref["a_centers"])
    ids = np.arange(8192)
    nn, dn = pilot.original_score(scorer, rr.SingleThreadMetric(metric), donor["N"], ref, a2, gt, norm)
    ss, _ = pilot.original_score(scorer, rr.SingleThreadMetric(metric), donor["S"], ref, a2, gt, norm)
    parent_score, dp = rr.score_selection(pilot, scorer, metric, donor["N"], donor["S"], ids, ref, a2, gt, norm)
    reverse = metric.nearest(world, a2)
    native = entry.bitmaps(dn)[2:].copy()
    if fault == "native_bits":
        native[0, 0] = ~native[0, 0]
    elif fault == "native_shape":
        native = entry.bitmaps(dn)
    elif fault == "native_dtype":
        native = native.astype(np.uint8)
    distance_f = dp.copy()
    distance_parent = dp.copy()
    if fault == "historical_f":
        distance_f[np.argmax(dp)] = 0
    elif fault == "parent":
        distance_parent[np.argmax(dp)] = 0
    core_file = root / "mother.npz"
    core_file.write_bytes(entry.fold.raw_npz(dict(csr_offsets=graph.offsets, csr_faces=graph.faces,
        csr_inside2=graph.inside2, ids_F=ids, reverse=reverse, native=native,
        distance_N=dn, distance_F=distance_f)))
    rr_file = root / "rr.npz"
    rr_file.write_bytes(entry.fold.raw_npz(dict(F_selected_ids=ids, F_A1=distance_parent)))
    rr_record = prior.record(rr_file)
    mother = prior.record(core_file)
    result = put("mother.json", dict(case_id=entry.CASE, fold="C", array_sha256=mother["sha256"],
                                    results=dict(N=nn, S=ss)))
    rr_result = put("rr_report.json", dict(case_id=entry.CASE, arrays=rr_record,
                                          arms=dict(F=dict(score=parent_score))))
    history = root / "history.jsonl"
    history.write_text("".join(json.dumps(dict(row, case_id=entry.CASE, arm=arm)) + "\n"
                               for arm, row in (("N", nn), ("S", ss))), encoding="utf-8")
    binding = dict(case=dict(case_id=entry.CASE, fold="C", normalization=norm,
                            reference=prior.record(root / "ref.npz"), point_file=prior.record(root / "point.npz"),
                            target_array_sha256=pilot.sha(s.tobytes())),
                   members=members, archive=prior.record(tar_path),
                   assets=dict(archive=prior.record(tar_path), scorer=scorer_file, metrics=metric_file),
                   score_outputs={"model_scores.jsonl": prior.record(history)})
    e = gr.freeze_exchange(ids, ids, reverse, graph.offsets)
    case = dict(case=binding["case"], donors=members, parent_atoms=mother, mother_score=result,
                rr_scored=rr_record, a1_rows=len(centers), csr_edges=len(graph.faces),
                precondition=dict(line=e.limit, h=e.high_count, q=e.minimum, k=len(e.removed),
                              A=len(e.eligible), A_S=int(np.count_nonzero(e.eligible >= 8192))))
    plan = put("plan.json", {"artificial": True})
    anchors = dict(plan=plan, gr_manifest=put("manifest.json", dict(plan=plan, pilot=entry.CASE, cases=[case])),
                   rr_request=put("rr_request.json", dict(binding=binding)))
    modules = (entry, entry.audit, gr, entry.single, entry.fold, pilot, rr, prior, entry.single.audit)
    return dict(case_id=entry.CASE, arms=list(entry.ARMS), scope=entry.SCOPE,
                binding=binding, case=case, rr_result=rr_result, anchors=anchors,
                sources=[prior.record(Path(module.__file__).resolve()) for module in modules],
                runtime=entry.runtime(), output=str(root / "once"), single_attempt=True, automatic_retry=False,
                limits=dict(seconds=180, ram_bytes=8*entry.GIB, disk_bytes=4*entry.GIB,
                            rss_bytes=4*entry.GIB, output_bytes=64*2**20))


def verify(root):
    q = fixture(root)

    def run(tag, value=q, failure=None, bad_hash=False, bad_auth=False, work=root):
        request = work / (tag + "_request.json")
        auth = work / (tag + "_auth.json")
        request_sha = pilot.save(request, value)
        auth_sha = pilot.save(auth, dict(scope=entry.SCOPE, request_sha256=request_sha,
                                         explicit_user_authorization=not bad_auth))
        args = [sys.executable, "-I", "-B", entry.__file__, "--request", str(request),
                "--request-sha256", ("0"*64 if bad_hash else request_sha),
                "--authorization", str(auth), "--authorization-sha256", auth_sha]
        proc = subprocess.run(args, capture_output=True, timeout=90)
        if failure:
            assert proc.returncode != 0 and failure in proc.stderr.decode(errors="replace"), proc
        else:
            assert proc.returncode == 0, proc.stderr.decode(errors="replace")

    run("bad_hash", failure="request SHA256 mismatch", bad_hash=True)
    run("bad_auth", failure="separate authorization", bad_auth=True)
    run("escape", dict(q, output=str(root.parent / "escape")), failure="fresh sibling output")
    run("ram", dict(q, limits=dict(q["limits"], ram_bytes=1000*entry.GIB)), failure="available RAM below reserve")
    run("disk", dict(q, limits=dict(q["limits"], disk_bytes=100000*entry.GIB)), failure="free disk below reserve")
    out = Path(q["output"])
    assert not out.exists()
    timed = root / "timeout"
    run("elapsed", dict(q, output=str(timed), limits=dict(q["limits"], seconds=1e-6)), failure="pilot wall clock cap")
    assert (timed / "failure.json").is_file() and not (timed / "pilot.json").exists()
    run("normal")
    report = json.loads((out / "pilot.json").read_bytes())
    assert report["status"] == "PILOT_COMPLETE_AWAITING_FREEZE"
    assert len(report["certificates"]) == report["counts"]["k"] == 8
    assert report["counts_execution"] == dict(cases=1, primary_scores=2, independent_scores=2,
                                              model_calls=0, fc_replays=0, optimizer_steps=0)
    arrays = pilot.exact(dict(report["arrays"], path=str(out / "arrays.npz")))
    with np.load(BytesIO(arrays), allow_pickle=False) as z:
        assert z["native"].shape == (4, z["base"].shape[1])
        legacy = entry.read_arrays(q["case"]["parent_atoms"], ("native", "distance_N"))
        assert legacy["native"].shape == (2, z["base"].shape[1])
        assert np.array_equal(z["native"], entry.bitmaps(legacy["distance_N"]))
        assert np.array_equal(z["native"][2:], legacy["native"])
        for tag in entry.ARMS:
            assert np.unique(z[tag + "_selected"]).size == 8192
            assert np.all(z[tag + "_mask"] | ~z["base"])
        assert not np.array_equal(z["GR-R_added"], z["GR-C_added"])
        for region in "EJ":
            assert np.all(z["GR-C_" + region + "_tail_weights"] > 0)
    run("repeat", failure="fresh sibling output")
    assert sorted(x.name for x in out.iterdir()) == ["arrays.npz", "pilot.json"]
    mask_contract = "frozen N 2/3 mm coverage differs from frozen distances"
    failures = {"native_bits": mask_contract, "native_shape": mask_contract, "native_dtype": mask_contract,
                "parent": "retained coverage differs from frozen F-RR",
                "historical_f": "retained coverage misses frozen F"}
    for tag, message in failures.items():
        case_root = root / tag
        case_root.mkdir()
        bad = fixture(case_root, fault=tag)
        run(tag, bad, failure=message, work=case_root)
        output = Path(bad["output"])
        assert [p.name for p in output.iterdir()] == ["failure.json"]
        report = json.loads((output / "failure.json").read_bytes())
        assert report["reason"] == message
        assert not any("select" in phase or "score" in phase for phase in report["phases_s"])

    probe = """import pathlib, sys
sys.path.insert(0, sys.argv[1])
import cpr_gr_p0_c001_once_v1 as entry
root = pathlib.Path(sys.argv[2])
out = root / 'probe'
protected = root / 'plan.json'
entry.single.guard([protected], out, {out/'proof', out/'proof.tmp'})
out.mkdir()
assert protected.read_bytes()
for operation in (lambda: protected.write_bytes(b'x'), lambda: (root/'unknown').read_bytes(),
                  lambda: (root/'unknown').mkdir()):
    try:
        operation()
    except ValueError:
        pass
    else:
        raise AssertionError('guard accepted forbidden path')
entry.single.publish(out, 'proof', b'first')
try:
    entry.single.publish(out, 'proof', b'overwrite')
except ValueError:
    assert (out/'proof').read_bytes() == b'first'
else:
    raise AssertionError('guard accepted overwrite')
"""
    result = subprocess.run([sys.executable, "-I", "-B", "-c", probe, str(HERE), str(root)],
                            capture_output=True, timeout=25)
    assert result.returncode == 0, result.stderr.decode(errors="replace")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temporary:
        verify(Path(temporary).resolve())
    print(json.dumps(dict(status="PASS", fake_cases=1, primary_scores=2, independent_scores=2,
                          certified_steps=8, negative_startup_checks=7, file_guard_checks=4,
                          legacy_native_rows=2, working_native_rows=4, negative_coverage_checks=5)))
