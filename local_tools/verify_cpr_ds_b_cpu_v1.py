"""Synthetic DS-B checks. No study asset is read."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cpr_ds_b_probe_v1 import Support, capacity, probe, protection_key, radius_graph, weights
from cpr_ds_b_truth_v1 import responsibility


def synthetic_geometry():
    p = np.array([[0., 0, 0], [2, 0, 0], [4, 0, 0], [4, 0, 0]])
    anchors = np.array([[-2., 0, 0], [0, 0, 0], [4, 0, 0], [7, 0, 0]])
    w = np.array([2, 3, 5, 7])
    for t in (2., 3.):
        brute = np.linalg.norm(anchors[:, None] - p, axis=2) <= t
        graph = radius_graph(anchors, p, t)
        np.testing.assert_array_equal(graph.toarray(), brute)
        state = Support(graph, w)
        active = np.ones(len(p), bool)
        for j in (1, 2, 3, 0):
            before = state.lost
            marginal = state.cost[j]
            state.delete(j)
            state.verify()
            active[j] = False
            np.testing.assert_array_equal(state.count, brute[:, active].sum(axis=1))
            assert state.lost - before == marginal
    label = np.array([False, True, False, True])
    value, count = responsibility(anchors, w.astype(float), label, p)
    for ti, t in enumerate((2., 3.)):
        adjacent = np.linalg.norm(anchors[:, None] - p, axis=2) <= t
        np.testing.assert_array_equal(count[:, ti], adjacent.sum(axis=1))
        for ri, mask in enumerate((~label, label)):
            expected = 100 * ((adjacent & ((adjacent.sum(1) == 1) & mask)[:, None]).T @ w) / w[mask].sum()
            np.testing.assert_allclose(value[:, 2 * ti + ri], expected)
    single, _ = responsibility(anchors, w.astype(float), label, p[:1])
    assert np.all(single >= 0)
    xyz = np.array([[-.1, 0, 0], [-.9, 0, 0], [0, 0, 0]])
    np.testing.assert_array_equal(weights(xyz, np.ones(3)), [2**23, 2**23, 2**24])
    assert protection_key([2**40, 2**30], [2**34, 2**35]) == 2**75


def matching_geometry():
    rng = np.random.default_rng(521)
    for _ in range(100):
        a = rng.integers(0, 6, 9).astype(float)
        eligible = np.arange(6)
        insertion = np.arange(6, 9)
        deletion = np.argsort(-a[:6], kind="stable")[:3]
        if not np.all(np.sort(a[deletion]) > np.sort(a[insertion])):
            continue
        can_add, can_drop, count = capacity(a, eligible, deletion, insertion)
        add, drop = set(), set()
        for e in set(eligible) - set(deletion):
            for i, j in enumerate(deletion):
                modified = deletion.copy()
                modified[i] = e
                if any(np.all(a[list(order)] > a[insertion]) for order in itertools.permutations(modified)):
                    add.add(e)
                    drop.add(j)
        assert set(can_add) == add and set(can_drop) == drop
        assert count == np.count_nonzero(a[eligible] > a[insertion].min())


def record(path):
    raw = path.read_bytes()
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def child(mode, **job):
    return subprocess.run([sys.executable, "-I", "-B", str(HERE / "cpr_ds_b_case_v1.py"), mode],
                          input=json.dumps(job), text=True, capture_output=True, timeout=60)


def isolated_phases(root):
    case = dict(case_id="artificial-case")
    u = np.zeros((16384, 3))
    u[:, 0] = np.arange(len(u)) % 8192 * 12
    u[8192:, 1] = .25
    u[1] = [2., 0, 0]
    u[8193] = [2., .25, 0]
    f = np.arange(8192)
    a, r, b = (np.full(len(u), .5) for _ in range(3))
    a[:4], r[:4], b[:4] = [3, 2, 4, 1], .8, .1
    a[8192:8195], r[8192:8195] = [.1, .2, .3], 0
    inputs = dict(u=u, f=f, a=a, r=r, b=b, historical_t=np.array([2, 0, 1]),
                  historical_l=np.arange(8192, 8195))
    v, ref, out1, out2, truth = (root / (name + ".npz") for name in
                                ("visible", "reference", "one", "two", "truth"))
    np.savez(v, **case, **inputs)
    refs = dict(A1=np.array([[2., 0, 0], [4., 0, 0], [24., 0, 0]]),
                A1_area=np.array([1., 2., 4.]), A1_is_J=np.array([True, False, True]))
    np.savez(ref, **case, **refs)
    result = child("visible", **case, visible=record(v), output=str(out1))
    assert result.returncode == 0, result.stderr
    ref.unlink()
    result = child("visible", **case, visible=record(v), output=str(out2))
    assert result.returncode == 0, result.stderr
    assert record(out1)["sha256"] == record(out2)["sha256"]
    refs["A1_area"] *= 2
    np.savez(ref, **case, **refs)
    result = child("truth", **case, frozen=record(out1), reference=record(ref), output=str(truth))
    assert result.returncode == 0, result.stderr
    with np.load(truth) as result:
        assert result["emergent"].any()
        assert result["final_loss"].any()
    blocked = root / "blocked.npz"
    extra = child("visible", **case, visible=record(v), reference=record(ref), output=str(blocked))
    assert extra.returncode != 0 and "exact phase job schema" in extra.stderr and not blocked.exists()
    denied = child("visible", **case, visible=record(v), output=str(out1))
    assert denied.returncode != 0 and "fresh isolated output" in denied.stderr
    guard_test = """
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from cpr_ds_b_case_v1 import guard
guard([], Path(sys.argv[3]))
Path(sys.argv[2]).read_bytes()
"""
    denied = subprocess.run([sys.executable, "-I", "-B", "-c", guard_test,
                             str(HERE), str(ref), str(blocked)], capture_output=True, text=True)
    assert denied.returncode != 0 and "outside exact DS-B read paths" in denied.stderr
    np.savez(v, **case, **inputs, hidden_reference=refs["A1"])
    denied = child("visible", **case, visible=record(v), output=str(blocked))
    assert denied.returncode != 0 and "exact NPZ schema" in denied.stderr and not blocked.exists()
    np.savez(v, **case, **(inputs | {"historical_t": np.array([0, 2, 1])}))
    denied = child("visible", **case, visible=record(v), output=str(blocked))
    assert denied.returncode != 0 and "GD51 replay mismatch" in denied.stderr and not blocked.exists()
    k0 = probe(u[:6], np.arange(5), np.ones(6), np.zeros(6), np.ones(6),
               np.array([], int), np.array([], int), production=False)
    assert k0["k"] == 0 and not len(k0["ids"]) and np.array_equal(k0["states"], [0])


if __name__ == "__main__":
    synthetic_geometry()
    matching_geometry()
    with TemporaryDirectory() as tmp:
        isolated_phases(Path(os.path.realpath(tmp)))
    print("PASS DS-B geometry, matching, guarded visible/truth subprocesses")
