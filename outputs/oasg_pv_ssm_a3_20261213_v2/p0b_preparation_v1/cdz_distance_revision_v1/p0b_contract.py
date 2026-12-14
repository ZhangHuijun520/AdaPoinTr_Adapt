"""P0B training objective and bound, read-only training input loader."""
import hashlib
import io
import json
from pathlib import Path

MST = ((16, 0.5, 0.10), (64, 1.2, 0.05))
SCOPE = {"full_loss_forward": 6, "full_loss_backward": 6, "optimizer_step": 0,
         "additional_component_forward": 0, "additional_component_gradient_call": 0,
         "case_exposures": 34, "retry": False}


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def load_pair(pin):
    import numpy as np

    path = Path(pin["path"])
    need(path.resolve() == path and path.is_file(), "training input identity")
    raw = path.read_bytes()
    need(len(raw) == pin["bytes"] and hashlib.sha256(raw).hexdigest() == pin["sha256"], "training file hash")
    with np.load(io.BytesIO(raw), allow_pickle=False) as z:
        need(z.files == ["partial", "implant"] or z.files == ["implant", "partial"], "NPZ member contract")
        d, g = z["partial"], z["implant"]
    for array, name in ((d, "d8_sha256"), (g, "g8_sha256")):
        need(array.shape == (8192, 3) and array.dtype == np.float32
             and array.flags.c_contiguous and np.isfinite(array).all(), name + " layout")
        need(hashlib.sha256(array.tobytes()).hexdigest() == pin[name], name + " hash")
    return d, g


def objective(q512, p16, g8, cdz, penalty):
    batch = len(g8)
    need(tuple(q512.shape) == (batch, 512, 3) and tuple(p16.shape) == (batch, 16384, 3)
         and tuple(g8.shape) == (batch, 8192, 3), "Q512/P16/G8 shapes")
    q128 = q512[:, 128:256].contiguous()
    dense = p16.contiguous()
    cq, cp = cdz(q128, g8), cdz(dense, g8)
    penalties = [penalty(p, group, alpha)
                 for p, (group, alpha, _) in zip((q128, dense), MST)]
    terms = (cq, cp, penalties[0][0].mean(), penalties[1][0].mean())
    total = terms[0] + terms[1] + MST[0][2] * terms[2] + MST[1][2] * terms[3]
    return total, terms, (q128, dense), penalties


def exact_minima(x, y):
    """Brute-force FP64 minima on both directed sets with bounded scratch."""
    import numpy as np

    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    left, right = np.full(len(x), np.inf), np.full(len(y), np.inf)
    for i in range(0, len(x), 64):
        a = x[i:i + 64]
        for j in range(0, len(y), 2048):
            b = y[j:j + 2048]
            delta = a[:, None] - b[None, :]
            dist = np.einsum("ijk,ijk->ij", delta, delta)
            left[i:i + len(a)] = np.minimum(left[i:i + len(a)], dist.min(1))
            right[j:j + len(b)] = np.minimum(right[j:j + len(b)], dist.min(0))
    return left, right


def distance_errors(observed, reference):
    import numpy as np

    delta = observed.astype(np.float64) - reference
    norm = float(np.linalg.norm(reference))
    return dict(max_abs=float(np.max(np.abs(delta))),
                rel_l2=float(np.linalg.norm(delta) / max(norm, 1e-8)), reference_l2=norm)


def measure_distances(x, y, observations):
    import numpy as np

    left, right = exact_minima(x, y)
    out = []
    for direction, a, b, ref, (observed, indices) in (
            ("prediction_to_G8", x, y, left, observations[0]),
            ("G8_to_prediction", y, x, right, observations[1])):
        checks = dict(distance_shape=observed.shape == ref.shape,
                      index_shape=indices.shape == ref.shape,
                      distance_finite=bool(np.isfinite(observed).all()),
                      distance_nonnegative=bool((observed >= 0).all()),
                      index_integer=bool(np.issubdtype(indices.dtype, np.integer)),
                      index_in_bounds=bool(((indices >= 0) & (indices < len(b))).all()))
        index_error = squared = euclidean = None
        if checks["index_shape"] and checks["index_integer"] and checks["index_in_bounds"]:
            delta = a.astype(np.float64) - b[indices].astype(np.float64)
            selected = np.einsum("ij,ij->i", delta, delta)
            index_error = float(np.max(np.abs(selected-ref)))
        if checks["distance_shape"] and checks["distance_finite"]:
            squared = distance_errors(observed, ref)
            if checks["distance_nonnegative"]:
                euclidean = distance_errors(np.sqrt(observed), np.sqrt(ref))
        out.append(dict(direction=direction, index_max_abs=index_error, squared=squared,
                        euclidean=euclidean, input_checks=checks))
    return out


def enforce_distance_gates(branches):
    for directions in branches.values():
        for row in directions:
            need(all(row["input_checks"].values()), "Chamfer distances/indices")
            need(row["index_max_abs"] <= 2e-6, "Chamfer squared index residual gate")
            distance = row["euclidean"]
            need(distance["max_abs"] <= 2e-6
                 and (distance["reference_l2"] <= 1e-8 or distance["rel_l2"] <= 1e-4),
                 "Chamfer Euclidean FP64 distance gate")


def save_b1_comparison(root, index, arrays, observed_cd):
    import numpy as np

    need(len(observed_cd) == 2, "B1 Chamfer arrays")
    branches = ("q128", "p16")
    for j, values in enumerate(observed_cd):
        for label, value in zip(("dx", "dy", "ix", "iy"), values, strict=True):
            arrays[f"cd{j}_{label}"] = value
    with (root / f"{index:02d}_arrays.npz").open("xb") as handle:
        np.savez(handle, **arrays)
    metrics = {}
    for branch, (dx, dy, ix, iy) in zip(branches, observed_cd, strict=True):
        metrics[branch] = measure_distances(arrays[branch][0], arrays["g8"][0], ((dx, ix), (dy, iy)))
    record = dict(coordinates="normalized", raw_distance_unit="squared_euclidean",
                  distance_gate_unit="euclidean", branches=metrics,
                  limits=dict(squared_index_max_abs=2e-6, euclidean_max_abs=2e-6,
                              euclidean_rel_l2=1e-4, euclidean_reference_l2_floor=1e-8))
    with (root / f"{index:02d}_chamfer_reference.json").open("x", encoding="utf-8") as handle:
        json.dump(record, handle, sort_keys=True, allow_nan=False)
    enforce_distance_gates(metrics)
    return metrics

