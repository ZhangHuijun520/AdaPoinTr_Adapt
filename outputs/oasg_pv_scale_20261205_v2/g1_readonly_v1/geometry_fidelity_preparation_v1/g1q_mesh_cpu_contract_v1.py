"""Synthetic Open3D CPU contract used with the frozen mesh converter."""

import json
import time

import numpy as np
import open3d as o3d

from g1q_mesh_v1 import InvalidMesh, occupancy


def box(low, high):
    return o3d.geometry.TriangleMesh.create_box(*(np.array(high) - low)).translate(low)


def contract():
    start = time.monotonic()
    shape = (49, 49, 31)
    theta = np.pi / 6
    rotation = np.array([[np.cos(theta), -np.sin(theta), 0.],
                         [np.sin(theta), np.cos(theta), 0.], [0., 0., 1.]])
    step = np.array([.25, .25, .4])
    axes = rotation * step
    origin = -axes @ (np.array(shape) // 2)
    x, y, z = np.ogrid[-24:25, -24:25, -15:16]
    x, y, z = x * step[0], y * step[1], z * step[2]
    cases = [
        ("thin_plate", box((-3., -3., -.375), (3., 3., .375)),
         (abs(x) <= 3.) & (abs(y) <= 3.) & (abs(z) <= .375)),
        ("nested_cavity", box((-4., -4., -4.), (4., 4., 4.)) + box((-2., -2., -2.), (2., 2., 2.)),
         ((abs(x) <= 4.) & (abs(y) <= 4.) & (abs(z) <= 4.)) &
         ~((abs(x) < 2.) & (abs(y) < 2.) & (abs(z) < 2.))),
        ("separated_boxes", box((-4., -2., -2.), (-1., 2., 2.)) + box((1., -2., -2.), (4., 2., 2.)),
         (abs(x) <= 4.) & (abs(x) >= 1.) & (abs(y) <= 2.) & (abs(z) <= 2.)),
    ]
    passing = {}
    for name, mesh, expected in cases:
        mask, evidence = occupancy(mesh.rotate(rotation, center=(0., 0., 0.)), shape, axes, origin, o3d)
        np.testing.assert_array_equal(mask, expected)
        passing[name] = evidence["occupied_voxels"]
    solid = box((-2., -2., -2.), (2., 2., 2.))
    open_mesh = o3d.geometry.TriangleMesh(solid)
    open_mesh.remove_triangles_by_index([0])
    failures = {}
    for name, mesh, reason in [
        ("open_mesh", open_mesh, "OPEN_NONMANIFOLD_OR_NONORIENTABLE"),
        ("intersecting_shells", solid + box((-1., -.5, -.75), (3., 2.5, 3.25)), "SELF_INTERSECTION"),
        ("grid_escape", box((-1., -1., -1.), (12., 1., 1.)), "MESH_AT_OR_OUTSIDE_GRID_BOUNDARY"),
        ("empty_mesh", o3d.geometry.TriangleMesh(), "EMPTY_OR_INVALID_ARRAYS"),
    ]:
        try:
            occupancy(mesh, shape, axes, origin, o3d)
        except InvalidMesh as exc:
            if str(exc) != reason:
                raise
            failures[name] = str(exc)
        else:
            raise AssertionError(f"{name}: invalid mesh accepted")
    return {"status": "PASS", "open3d": o3d.__version__, "positive_exact_voxels": passing,
            "negative_rejections": failures, "elapsed_s": time.monotonic() - start}


if __name__ == "__main__":
    print(json.dumps(contract()))
