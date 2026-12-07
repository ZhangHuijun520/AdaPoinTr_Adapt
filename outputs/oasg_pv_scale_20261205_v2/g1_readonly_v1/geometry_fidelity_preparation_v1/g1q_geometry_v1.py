"""Synthetic surface sampling and independent physical-grid occupancy scoring."""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage


SEED = 2026120517
COUNTS = (8192, 16384, 32768)
NAMES = (
    "old_shell", "old_plate", "old_boxes", "closed_shell", "curved_plate",
    "thickness_transition", "separated_boxes", "adjacent_layers",
)
SHELLS = {
    "old_shell": ((10., 10., 10.), (8., 8., 8.)),
    "closed_shell": ((9., 8., 7.), (7., 6., 5.)),
}
BOXES = {
    "old_boxes": ((-7., 0., 0.), (7., 0., 0.), (3., 3., 3.)),
    "separated_boxes": ((-4.5, 0., 0.), (4.5, 0., 0.), (3., 3., 3.)),
    "adjacent_layers": ((0., 0., -1.125), (0., 0., 1.125), (5., 5., .375)),
}
PLATES = {
    "old_plate": (7., 0, 40., .5, 0.),
    "curved_plate": (6., 0, 36., 1., 0.),
    "thickness_transition": (6., 1, 48., 1.4, .1),
}
STRUCT6 = ndimage.generate_binary_structure(3, 1)
STRUCT26 = ndimage.generate_binary_structure(3, 3)


def geometry_seed(name):
    key = f"{SEED}/{name}".encode("ascii")
    return int.from_bytes(hashlib.sha256(key).digest()[:8], "big")


def grid(name):
    """Axes are columns. Indices refer to voxel centers. Units are millimetres."""
    extent, spacing = (13., 13., 13.), (.25, .25, .25)
    angle = 0.
    if name == "old_boxes":
        extent = (13., 8., 8.)
    if name == "separated_boxes":
        extent, spacing, angle = (10., 6., 6.), (.25, .25, .4), np.pi / 6
    if name in PLATES:
        extent = (9., 9., 6.)
    if name == "adjacent_layers":
        extent = (8., 8., 5.)
    rotation = np.array([[np.cos(angle), -np.sin(angle), 0.],
                         [np.sin(angle), np.cos(angle), 0.], [0., 0., 1.]])
    step = np.array(spacing)
    half = np.rint(np.array(extent) / step).astype(int)
    shape = tuple((2 * half + 1).tolist())
    axes = rotation * step
    return shape, step, rotation, axes, -axes @ half


def plate_center_thickness(name, x, y):
    _, axis, curvature, mid_thickness, slope = PLATES[name]
    return (x, y)[axis] ** 2 / curvature, mid_thickness + slope * x


def draw_surface(name, rng, count):
    """Area sampling by rejection from analytic surface parameterizations."""
    if name in SHELLS:
        axes = np.array(SHELLS[name])
        weights = np.prod(axes, axis=1) / axes.min(axis=1)
        part = rng.choice(2, count, p=weights / weights.sum())
        unit = rng.normal(size=(count, 3))
        unit /= np.linalg.norm(unit, axis=1, keepdims=True)
        a = axes[part]
        accept = np.linalg.norm(unit / a, axis=1) * a.min(axis=1)
        return (unit * a)[rng.random(count) < accept]
    if name in BOXES:
        left, right, half = np.array(BOXES[name])
        p = (.75, .25) if name == "adjacent_layers" else (.5, .5)
        part = rng.choice(2, count, p=p)
        weights = 1 / half
        axis = rng.choice(3, count, p=weights / weights.sum())
        sign = rng.choice((-1., 1.), count)
        point = rng.uniform(-half, half, size=(count, 3))
        point[np.arange(count), axis] = sign * half[axis]
        return point + np.array([left, right])[part]
    length, axis, curvature, max_mid, slope = PLATES[name]
    derivative_bound = 2 * length / curvature + abs(slope) / 2
    skin_bound = np.hypot(1., derivative_bound)
    side_bound = max_mid + abs(slope) * length
    weights = np.array([4 * length**2 * skin_bound] * 2 + [2 * length * side_bound] * 4)
    face = rng.choice(6, count, p=weights / weights.sum())
    x, y = rng.uniform(-length, length, size=(2, count))
    x[face == 2], x[face == 3] = -length, length
    y[face == 4], y[face == 5] = -length, length
    center, thickness = plate_center_thickness(name, x, y)
    sign = np.where(face == 0, -1., 1.)
    solid_side = rng.uniform(-.5, .5, count)
    z = center + thickness * np.where(face < 2, sign * .5, solid_side)
    dx = (2 * x / curvature if axis == 0 else 0.) + sign * slope / 2
    dy = 2 * y / curvature if axis == 1 else 0.
    accept = np.where(face < 2, np.sqrt(1 + dx**2 + dy**2) / skin_bound, thickness / side_bound)
    return np.column_stack((x, y, z))[rng.random(count) < accept]


def points(name):
    rng = np.random.Generator(np.random.PCG64(geometry_seed(name)))
    # One bounded draw is sufficient for the frozen primitives and tested seed.
    local = draw_surface(name, rng, 2 * COUNTS[-1])
    if len(local) < COUNTS[-1]:
        raise ValueError(f"sampling shortfall for {name}")
    _, _, rotation, _, _ = grid(name)
    world = np.asarray(local[:COUNTS[-1]] @ rotation.T, dtype="<f4")
    if len(np.unique(world, axis=0)) != COUNTS[-1]:
        raise ValueError(f"duplicate float32 coordinates for {name}")
    return world


def reference(name):
    shape, step, _, _, _ = grid(name)
    axes = [(np.arange(n) - n // 2) * s for n, s in zip(shape, step)]
    x, y, z = np.broadcast_arrays(*np.ix_(*axes))
    xyz = np.stack((x, y, z), axis=-1)
    rho = np.linalg.norm(step) / 2
    negative = np.zeros(shape, dtype=bool)
    cavity = np.zeros(shape, dtype=bool)
    cores, lines = {}, []
    if name in SHELLS:
        outer, inner = map(np.asarray, SHELLS[name])
        fo = np.linalg.norm(xyz / outer, axis=-1)
        fi = np.linalg.norm(xyz / inner, axis=-1)
        occupied = (fo <= 1) & (fi >= 1)
        # Reverse triangle inequality gives conservative physical clearances.
        cores["shell"] = (fo <= 1 - rho / outer.min()) & (fi >= 1 + rho / inner.min())
        cavity = fi <= 1 - rho / inner.min()
        negative = cavity
    elif name in BOXES:
        left, right, half = np.array(BOXES[name])
        supports = [np.all(np.abs(xyz - c) <= half, axis=-1) for c in (left, right)]
        occupied = supports[0] | supports[1]
        for label, c in (("first", left), ("second", right)):
            cores[label] = np.all(np.abs(xyz - c) <= half - rho, axis=-1)
        q, u, v, dim = (z, x, y, 2) if name == "adjacent_layers" else (x, y, z, 0)
        negative = ((q >= left[dim] + half[dim] + rho) &
                    (q <= right[dim] - half[dim] - rho) &
                    (np.abs(u) <= half[1] - rho) &
                    (np.abs(v) <= half[2 if dim == 0 else 0] - rho))
    else:
        half, _, curvature, _, slope = PLATES[name]
        center, thickness = plate_center_thickness(name, x, y)
        residual = np.abs(z - center)
        occupied = (np.abs(x) <= half) & (np.abs(y) <= half) & (residual <= thickness / 2 + 1e-12)
        clearance = rho * np.hypot(1., 2 * (half + rho) / curvature + abs(slope) / 2)
        core = (np.abs(x) <= half - rho) & (np.abs(y) <= half - rho) & (residual <= thickness / 2 - clearance)
        if name == "thickness_transition":
            cores = {"thin_side": core & (x < 0), "thick_side": core & (x >= 0)}
        elif core.any():
            cores = {"plate": core}
        negative = ((np.abs(x) <= half - .5) & (np.abs(y) <= half - .5)
                    & (residual > thickness / 2 + clearance) & (residual <= 2))
    if name in PLATES or name == "adjacent_layers":
        extent = 4.5 if name == "adjacent_layers" else (6. if name == "old_plate" else 5.5)
        for lx in (-extent, -4., -2., 0., 2., 4., extent):
            for ly in (-4., 0., 4.):
                ix = int(np.flatnonzero(np.isclose(axes[0], lx))[0])
                iy = int(np.flatnonzero(np.isclose(axes[1], ly))[0])
                if name == "adjacent_layers":
                    for label, target in (("lower", -1.125), ("upper", 1.125)):
                        lines.append((label, lx, ly, ix, iy, np.abs(axes[2] - target) <= 1., .75))
                else:
                    target, thickness = plate_center_thickness(name, lx, ly)
                    label = "thin_side" if lx < 0 else "thick_side"
                    lines.append((label, lx, ly, ix, iy, np.abs(axes[2] - target) <= 2., thickness))
    return occupied, cores, cavity, negative, lines


def score(name, mask):
    occupied, cores, cavity, negative, lines = reference(name)
    if mask.dtype != np.bool_ or mask.shape != occupied.shape:
        raise ValueError("expected Boolean occupancy on the exact xyz grid")
    passed = bool(mask.any())
    core_scores = {}
    for label, core in cores.items():
        if not core.any():
            continue
        recall = float(mask[core].mean())
        core_scores[label] = {"voxels": int(core.sum()), "recall": recall}
        passed &= recall >= .95
    if not negative.any():
        raise ValueError("fixture has empty negative ROI")
    fill = float(mask[negative].mean())
    passed &= fill <= .05
    foreground, count = ndimage.label(mask, STRUCT6)
    merge = None
    if name in BOXES:
        if name == "adjacent_layers":
            z_center = mask.shape[2] // 2
            halves = (np.s_[:, :, :z_center], np.s_[:, :, z_center + 1:])
            supports = [set(np.unique(foreground[q][occupied[q]])) - {0} for q in halves]
        else:
            supports = [set(np.unique(foreground[q])) - {0} for q in cores.values()]
        merge = bool(supports[0] & supports[1])
        # Fragmenting one expected entity cannot be counted as two preserved entities.
        passed &= not merge and all(len(s) == 1 for s in supports)
    background, _ = ndimage.label(~mask, STRUCT26)
    faces = [np.take(background, index, axis=axis).ravel() for axis in range(3) for index in (0, -1)]
    exterior = set(np.unique(np.concatenate(faces))) - {0}
    passed &= not any(np.take(mask, index, axis=axis).any()
                      for axis in range(3) for index in (0, -1))
    cavity_connected = None
    if cavity.any():
        # Require the remaining cavity core to lie in one enclosed background component.
        ids = set(np.unique(background[cavity])) - {0}
        cavity_connected = len(ids) == 1 and not bool(ids & exterior)
        passed &= cavity_connected
    elif name in PLATES:
        # Detect enclosed background reaching the frozen near-plate negative region.
        passed &= not bool((set(np.unique(background[negative])) - {0}) - exterior)
    records = []
    for label, lx, ly, ix, iy, window, thickness in lines:
        observed = mask[ix, iy] & window
        expected = occupied[ix, iy] & window
        missed = not bool(np.any(observed & expected))
        error = abs(float(observed.sum()) * grid(name)[1][2] - thickness)
        records.append({"zone": label, "x_mm": lx, "y_mm": ly, "miss": missed,
                        "thickness_error_mm": error, "occupied_voxels": int(observed.sum())})
        passed &= not missed and error <= .5
    return {"pass": bool(passed), "cores": core_scores, "foreground_components": int(count),
            "negative_roi_voxels": int(negative.sum()), "negative_fill": fill, "merged": merge,
            "enclosed_connected_cavity": cavity_connected, "lines": records}


def write_ply(path, xyz):
    # SAP's reader expects XYZ plus normal fields. The latter contain only zeros.
    header = (f"ply\nformat binary_little_endian 1.0\nelement vertex {len(xyz)}\n"
              "property float x\nproperty float y\nproperty float z\n"
              "property float nx\nproperty float ny\nproperty float nz\nend_header\n")
    with path.open("xb") as handle:
        handle.write(header.encode("ascii"))
        handle.write(np.column_stack((xyz, np.zeros_like(xyz))).astype("<f4").tobytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def freeze(destination):
    destination.mkdir()
    manifest = {"schema": "PV_SCALE_G1Q_SYNTHETIC_GEOMETRY_V1", "units": "mm",
                "root_seed": SEED, "numpy": np.__version__, "formal_cells": 24,
                "fixed_repeat": [NAMES[0], COUNTS[0]], "cases": {}}
    for name in NAMES:
        data = points(name)
        shape, step, rotation, axes, origin = grid(name)
        truth = reference(name)[0]
        result = score(name, truth)
        if not result["pass"]:
            raise ValueError(f"analytic occupancy violates its scoring contract for {name}")
        payloads = {}
        for n in COUNTS:
            path = destination / f"{name}_{n}.ply"
            write_ply(path, data[:n])
            payloads[str(n)] = {"file": path.name, "bytes": path.stat().st_size,
                                "sha256": sha(path.read_bytes()), "xyz_f32le_sha256": sha(data[:n].tobytes())}
        manifest["cases"][name] = {
            "seed": geometry_seed(name), "shape": shape, "spacing_mm": step.tolist(),
            "rotation": rotation.tolist(), "axis_columns_mm": axes.tolist(), "origin_center_mm": origin.tolist(),
            "optimization_center_mm": [0., 0., 0.],
            "optimization_scale_mm_proposed": float(max(np.abs(origin).max(), 1.)),
            "truth_mask_sha256": sha(truth.tobytes()), "truth_contract": result, "inputs": payloads,
        }
    with (destination / "manifest.json").open("x", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    freeze(Path(sys.argv[1]))
