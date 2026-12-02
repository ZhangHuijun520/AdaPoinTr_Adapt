"""Exercise authorization, guarded output and resource checks using an artificial case."""
from datetime import datetime
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

import cpr_p0_core_v1 as core
import cpr_p0_pilot_v2 as pilot
import cpr_rr_p0_c001_once_v1 as entry
from verify_cpr_p0_cpu_v2 import fixture, record


def test(out):
    base = fixture(out)
    receipt = json.loads(pilot.exact(base["p0a"]))
    bind = receipt["folds"]["C"]
    bind.update(bind.pop("cases")[0])
    bind["case"]["fold"] = "C"
    bind["archive"] = bind["assets"]["archive"]
    scorer = pilot.load_bound(bind["assets"]["scorer"], "fixture_scorer")
    metric = pilot.load_bound(bind["assets"]["metrics"], "fixture_metric")
    n, s, ref, gt, norm, old = pilot.load_case(bind, entry.CASE)
    points = metric.world_points(np.concatenate((n["prediction"], s["prediction"])), norm)
    gt = metric.world_points(gt, norm)
    a2 = metric.a2_reference(ref)[0]
    graph = core.build_graph(points, ref["a_centers"])
    o_ids = np.arange(8192)
    f_ids = np.r_[np.arange(8191), 8192]
    n_dist = metric.nearest(ref["a_centers"], points[:8192])
    atoms = out / "parent_arrays.npz"
    np.savez_compressed(atoms, csr_offsets=graph.offsets, reverse=metric.nearest(points, a2),
                        ids_O1=o_ids, ids_F=f_ids, native=np.stack((n_dist <= 2, n_dist <= 3)))
    result = out / "parent_case.json"
    scores = {arm: {k: v for k, v in old[arm].items() if k not in ("case_id", "arm")} for arm in "NS"}
    for arm, ids in (("O1", o_ids), ("F", f_ids)):
        pred = np.concatenate((n["prediction"], s["prediction"]))[ids]
        scores[arm], _ = pilot.original_score(scorer, metric, dict(n, prediction=pred,
                                                    parent_index=(ids % 8192) // 32), ref, a2, gt, norm)
    pilot.save(result, dict(fold="C", case_id=entry.CASE, results=scores, array_sha256=record(atoms)["sha256"]))
    req, auth = out / "request.json", out / "authorization.json"
    here = Path(__file__).resolve().parent
    sources = [record(here / name) for name in ("cpr_rr_p0_c001_once_v1.py", "cpr_rr_p0_v1.py",
                   "audit_cpr_rr_p0_v1.py", "cpr_p0_pilot_v2.py", "audit_cpr_p0b_readonly_v1.py")]
    q = dict(scope=entry.SCOPE, case_id=entry.CASE, arms=["O1", "F"],
             binding=bind, parent_result=record(result), parent_arrays=record(atoms),
             single_attempt=True, automatic_retry=False, runtime=base["runtime"], sources=sources,
             anchors=[base["p0a"]], output=str(out / "test_run"),
             limits=dict(seconds=90, ram_bytes=8 * entry.GIB, disk_bytes=4 * entry.GIB,
                         rss_bytes=2 * entry.GIB, output_bytes=entry.GIB))

    def invoke(value, tag, expected=None, bad_hash=False):
        request = out / (tag + "_request.json")
        authorization = out / (tag + "_auth.json")
        h = pilot.save(request, value)
        ah = pilot.save(authorization, dict(scope=entry.SCOPE, request_sha256=h, explicit_user_authorization=True))
        cmd = [sys.executable, "-I", "-B", str(Path(entry.__file__).resolve()), "--request", str(request),
               "--request-sha256", "0"*64 if bad_hash else h, "--authorization", str(authorization),
               "--authorization-sha256", ah]
        run = subprocess.run(cmd, capture_output=True, timeout=100)
        if expected is None:
            assert run.returncode == 0, run.stderr.decode(errors="replace")
        else:
            assert run.returncode != 0 and expected in run.stderr, run.stderr.decode(errors="replace")

    invoke(q, "bad_hash", b"request SHA256 mismatch", bad_hash=True)
    invoke(dict(q, limits=dict(q["limits"], ram_bytes=100 * entry.GIB)), "ram", b"available RAM below reserve")
    invoke(dict(q, limits=dict(q["limits"], disk_bytes=100000 * entry.GIB)), "disk", b"free disk below reserve")
    invoke(dict(q, limits=dict(q["limits"], seconds=1e-6)), "timeout", b"validation already consumed time cap")
    invoke(dict(q, output=str(out.parent / "out_of_scope")), "escape", b"fresh sibling output")
    assert not Path(q["output"]).exists()
    invoke(q, "normal")
    report = json.loads((Path(q["output"]) / "pilot.json").read_bytes())
    assert set(report["arms"]) == {"O1", "F"} and report["status"] == "PILOT_COMPLETE_AWAITING_FREEZE"
    assert pilot.sha((Path(q["output"]) / "arrays.npz").read_bytes()) == report["arrays"]["sha256"]
    invoke(q, "repeat", b"fresh sibling output")
    probe = """from pathlib import Path
import sys
sys.path.insert(0, sys.argv[1])
from cpr_rr_p0_c001_once_v1 import guard, publish
root=Path(sys.argv[2])
out=root/'guard_output'
old=root/'base'
old.write_bytes(b'original')
guard([old],out,{out/'proof',out/'proof.tmp'})
out.mkdir()
assert old.read_bytes()==b'original'
for f in (lambda: old.write_bytes(b'x'),lambda: (root/'wrong').write_bytes(b'x'),
          lambda: (root/'wrong').read_bytes(), lambda: (root/'wrong_dir').mkdir()):
    try:
        f()
    except ValueError:
        continue
    raise AssertionError('guard accepted forbidden operation')
publish(out,'proof',b'ok')
assert (out/'proof').read_bytes()==b'ok'
try:
    publish(out,'proof',b'bad')
except ValueError:
    assert (out/'proof').read_bytes()==b'ok'
else:
    raise AssertionError('overwriting publish')
"""
    run = subprocess.run([sys.executable, "-I", "-B", "-c", probe, str(here), str(out)],
                         capture_output=True, timeout=20)
    assert run.returncode == 0, run.stderr.decode(errors="replace")
    return {"verified": ["successful dual-arm fixture and output reread", "request hash", "RAM reserve",
                         "disk reserve", "elapsed cap", "output escape", "duplicate launch",
                         "guarded read/write and no overwrite"], "fixture_scores": 2}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        print(json.dumps(test(Path(temp).resolve())))
