"""Isolated synthetic P0A contract. No model or CUDA runtime is imported."""
import encodings.cp437
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
from pathlib import Path

import numpy as np


def require(value, message):
    if not value:
        raise ValueError(message)


def xyz(a, n):
    require(a.shape == (n, 3) and a.dtype == np.float32 and np.isfinite(a).all(), "coordinate contract")
    return a


def indices(a, count, upper):
    require(a.shape == (count,) and a.dtype.kind in "iu" and np.all((a >= 0) & (a < upper))
            and len(np.unique(a)) == count, "row ID contract")
    return a


def fps_cpu(points, count):
    """Reference with first row 0 and smallest unused ID on a tie."""
    require(0 < count <= len(points) and np.isfinite(points).all(), "FPS inputs")
    p = points.astype(np.float64)
    nearest = np.full(len(p), np.inf)
    selected = np.empty(count, np.int64)
    i = 0
    for k in range(count):
        selected[k] = i
        delta = p - p[i]
        np.minimum(nearest, np.einsum("ij,ij->i", delta, delta), out=nearest)
        nearest[i] = -np.inf
        i = int(nearest.argmax())
    return selected


def adapt(d, i512, i128, tail256, anchors, shift, offsets, q512, p16, i8):
    s = xyz(d, 8192)[indices(i512, 512, 8192)][indices(i128, 128, 512)]
    parents = np.concatenate((s, xyz(anchors, 128) + xyz(shift, 128)))
    require(np.array_equal(xyz(q512, 512), np.concatenate((parents, d[indices(tail256, 256, 8192)]))), "Q512 provenance")
    require(offsets.shape == (256, 3, 64) and offsets.dtype == np.float32 and np.isfinite(offsets).all(), "offset contract")
    dense = (parents[:, :, None] + offsets).transpose(0, 2, 1).reshape(16384, 3)
    require(np.array_equal(dense, xyz(p16, 16384)), "P16 provenance")
    idx = indices(i8, 8192, 16384)
    return dict(coarse=parents[128:], prediction=dense[idx], parent_coordinates=parents,
                p16_row_id=idx, parent_index=idx // 64, child_slot=idx % 64)


def prediction_payload(raw, expected_normalization):
    with np.load(io.BytesIO(raw), allow_pickle=False) as a:
        require(set(a.files) == {"coarse", "dense", "p16_row_id", "center", "scale"}, "prediction schema")
        center = np.asarray(expected_normalization["center"])
        scale = a["scale"]
        require(a["center"].shape == (3,) and np.array_equal(a["center"], center)
                and scale.shape == () and float(scale) == expected_normalization["scale"] > 0, "transform identity")
        idx = indices(a["p16_row_id"], 8192, 16384)
        return dict(coarse=xyz(a["coarse"], 128), prediction=xyz(a["dense"], 8192),
                    p16_row_id=idx, parent_index=idx // 64, child_slot=idx % 64)


def score_s8(arr, norm, ref, gt, geometry, legacy, pv):
    """Use historical stage functions. A parent ID refers to Qparent256."""
    a2, weights, region = geometry.a2_reference(ref)
    np.testing.assert_array_equal(weights.reshape(-1, 4).sum(1), ref["a_weights"])
    np.testing.assert_array_equal(region, np.repeat(ref["a_is_j"], 4))
    shared = pv.WithSharedDistances(geometry)
    out = {}
    for name, key in (("coarse", "coarse"), ("dense", "prediction")):
        p = geometry.world_points(arr[key], norm)
        metrics, _, _ = legacy.endpoint(shared, p, ref, a2, gt, dense=name == "dense")
        result = pv.stage_metrics(p, ref, a2, gt, shared.nearest, metrics)
        result["metrics"].update(metrics)
        out[name] = result
    m = out["dense"]["metrics"]
    return dict(stages=out, severe_geometry=m["E_P95_mm"] > 20 or m["J_Cover_at_2"] == 0)


def d_only_load(path, pin):
    require(path.resolve(strict=True) == pin["path"], "D-only path denied")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == pin["sha256"], "D-only hash")
    with np.load(io.BytesIO(raw), allow_pickle=False) as a:
        require(a.files == ["partial"], "D-only members")
        return xyz(a["partial"], 8192)


def reject(call, message):
    try:
        call()
    except ValueError as e:
        require(message in str(e), str(e))
    else:
        raise AssertionError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_frozen(pin, name):
    p = Path(pin["path"])
    raw = p.read_bytes()
    require(len(raw) == pin["bytes"] and sha(raw) == pin["sha256"], "scorer pin")
    spec = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    exec(compile(raw, str(p), "exec"), vars(mod))
    return mod


def main():
    work = Path(__file__).resolve().parent
    j = json.loads((work.parent / "J0_本机只读差量核对回执_v1.json").read_bytes())
    pins = j["scorer"]["pinned"]
    load_frozen(pins["D.m0_helper"], "m0_geometry_replay_v1")
    geometry = load_frozen(pins["D.geometry"], "frozen_geometry")
    legacy = load_frozen(pins["D.legacy"], "frozen_legacy")
    pv = load_frozen(pins["D.pv_metric"], "frozen_pv_metric")
    rng = np.random.default_rng(20261213)
    d = rng.normal(size=(8192, 3)).astype(np.float32)
    i512 = rng.permutation(8192)[:512]
    i128 = rng.permutation(512)[:128]
    tail = rng.permutation(8192)[:256]
    anchors = rng.normal(size=(128, 3)).astype(np.float32)
    shift = np.full_like(anchors, .125)
    parents = np.concatenate((d[i512[i128]], anchors + shift))
    offsets = rng.uniform(-.25, .25, (256, 3, 64)).astype(np.float32)
    offsets[0, :, 1] = offsets[0, :, 0]
    q512 = np.concatenate((parents, d[tail]))
    p16 = np.stack([parents[i] + offsets[i, :, k] for i in range(256) for k in range(64)])
    idx = fps_cpu(p16, 8192)
    arr = adapt(d, i512, i128, tail, anchors, shift, offsets, q512, p16, idx)
    np.testing.assert_array_equal(arr["prediction"], p16[idx])
    np.testing.assert_array_equal(arr["coarse"], anchors + shift)
    require((idx // 64 < 128).any() and (idx // 64 >= 128).any(), "both parent kinds")
    wrong = q512.copy()
    wrong[[0, 1]] = wrong[[1, 0]]
    reject(lambda: adapt(d, i512, i128, tail, anchors, shift, offsets, wrong, p16, idx), "Q512")
    reject(lambda: adapt(d, i512, i128, tail, anchors, shift, offsets, q512, p16[::-1], idx), "P16")
    bad = idx.copy()
    bad[1] = bad[0]
    reject(lambda: adapt(d, i512, i128, tail, anchors, shift, offsets, q512, p16, bad), "row ID")
    bad[1] = 16384
    reject(lambda: indices(bad, 8192, 16384), "row ID")
    for samples, expected in [
        ([[0,0,0],[1,0,0],[4,0,0],[9,0,0]], [0,3,2,1]),
        ([[0,0,0],[1,0,0],[-1,0,0],[0,0,0]], [0,1,2,3]),
        ([[0,0,0]]*4,[0,1,2,3]),
    ]:
        for _ in range(3):
            np.testing.assert_array_equal(fps_cpu(np.array(samples,np.float32),4),expected)

    # Lock the only allowed input open at the audit hook and check a live mutation.
    active = [False]
    allowed = [None]
    accesses = []
    def guard(event, args):
        if active[0] and event == "open":
            target = args[0]
            accesses.append(str(target))
            if target != allowed[0]:
                raise PermissionError("open outside D-only contract")
    sys.addaudithook(guard)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        dpath, gpath = (Path(tmp) / n for n in ("d.npz","g.npz"))
        np.savez(dpath, partial=d)
        np.savez(gpath, implant=np.ones_like(d))
        pin = dict(path=dpath.resolve(),sha256=sha(dpath.read_bytes()))
        allowed[0] = str(dpath)
        active[0] = True
        try:
            baseline = d_only_load(dpath,pin)
            reject(lambda:d_only_load(gpath,pin),"D-only path")
            try:
                gpath.read_bytes()
            except PermissionError:
                pass
            else:
                raise AssertionError("raw G read did not fail")
        finally:
            active[0] = False
        gpath.unlink()
        np.testing.assert_array_equal(d_only_load(dpath,pin),baseline)
        np.savez(dpath,partial=d,implant=np.ones_like(d))
        reject(lambda:d_only_load(dpath,pin),"D-only hash")
        pin["sha256"] = sha(dpath.read_bytes())
        reject(lambda:d_only_load(dpath,pin),"D-only members")

    # Two normalized locations test physical conversion and duplicate coordinates.
    norm = dict(center=[10.,20.,30.],scale=2.)
    q_test = np.zeros((128,3),np.float32)
    p_test = np.zeros((8192,3),np.float32)
    q_test[64:,0] = .25
    p_test[4096:,0] = .25
    b = io.BytesIO()
    np.savez(b,coarse=q_test,dense=p_test,p16_row_id=np.arange(8192,16384),center=norm["center"],scale=norm["scale"])
    mapped = prediction_payload(b.getvalue(),norm)
    reject(lambda:prediction_payload(b.getvalue(),dict(center=[0,0,0],scale=2.)), "transform")
    require(mapped["parent_index"].max()==255, "parent IDs must span native slots")
    # Explicitly exercise the historical index assumption.
    ref = dict(affine=np.eye(3),a_centers=np.array([[10.,20.,30.],[10.,20.,32.]]),
               a_axes=np.array([2,2]),a_weights=np.array([1.,3.]),a_is_j=np.array([False,True]))
    gt = np.tile([10.,20.,30.],(8192,1))
    gt[4096:,0] += .5
    try:
        legacy.score_prediction(geometry,mapped,ref,geometry.a2_reference(ref)[0],gt,norm)
    except IndexError:
        pass
    else:
        raise AssertionError("historical coarse/parent mismatch was not detected")
    result = score_s8(mapped,norm,ref,gt,geometry,legacy,pv)
    for row in result["stages"].values():
        m=row["metrics"]
        for key,val in {"pc_cd_l1_mm":0.,"pc_cd_l2_mm2":0.,"pc_hd95_mm":0.,"pc_f_1mm":1.,"pc_f_2mm":1.,
                        "E_P95_mm":0.,"J_P95_mm":2.,"E_Cover_at_2":1.,"J_Cover_at_2":1.,"far20":0.}.items():
            require(m[key]==val,key)
    require(not result["severe_geometry"],"severe control")
    far = dict(mapped,prediction=np.full_like(p_test,50))
    result_bad = score_s8(far,norm,ref,gt,geometry,legacy,pv)
    require(result_bad["severe_geometry"] and result_bad["stages"]["dense"]["metrics"]["far20"]==1.,"severe case")
    require("torch" not in sys.modules,"unexpected model runtime")
    print(json.dumps(dict(status="PASS",numpy=np.__version__,seed=20261213,coarse=128,dense=8192,native_dense=16384,
                          fps_id_sha256=sha(idx.astype("<i8").tobytes()),
                          observed_parent_children=int((idx//64<128).sum()),learned_parent_children=int((idx//64>=128).sum()),
                          synthetic_checks=["lineage_and_rejections","fps_full_and_ties","d_only_open_guard_and_g_mutation",
                          "scorer_units_and_duplicates","severe_positive_and_negative","legacy_parent_mismatch_reproduced"],
                          successful_d_only_opens=1,blocked_g_open_attempts=1,legacy_parent_mapping="incompatible",
                          scorer_pins={key:pins[key]["sha256"] for key in ("D.m0_helper","D.geometry","D.legacy","D.pv_metric")},
                          cuda_calls=0,real_case_scores=0,updates=0),indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
