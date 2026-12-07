"""Read-only validation and independent occupancy conversion of SAP's mm mesh."""

import numpy as np


class InvalidMesh(ValueError):
    def __init__(self, reason, evidence):
        super().__init__(reason)
        self.evidence = evidence


def occupancy(mesh, shape, axes, origin, o3d):
    vertices = np.asarray(mesh.vertices)
    faces = np.asarray(mesh.triangles)
    evidence = {"vertices": len(vertices), "triangles": len(faces)}
    if (len(vertices) < 4 or len(faces) < 4 or not np.isfinite(vertices).all()
            or faces.min() < 0 or faces.max() >= len(vertices)):
        raise InvalidMesh("EMPTY_OR_INVALID_ARRAYS", evidence)
    if len(np.unique(vertices, axis=0)) != len(vertices):
        raise InvalidMesh("DUPLICATE_VERTICES", evidence)
    if len(np.unique(np.sort(faces, axis=1), axis=0)) != len(faces):
        raise InvalidMesh("DUPLICATE_FACES", evidence)
    a, b, c = vertices[faces].transpose(1, 0, 2)
    doubled_area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    if np.any(doubled_area <= 1e-12):
        raise InvalidMesh("DEGENERATE_TRIANGLES", evidence)
    ijk = np.linalg.solve(axes, (vertices - origin).T).T
    evidence["vertex_index_min"] = ijk.min(axis=0).tolist()
    evidence["vertex_index_max"] = ijk.max(axis=0).tolist()
    if np.any(ijk.min(axis=0) <= 0) or np.any(ijk.max(axis=0) >= np.array(shape) - 1):
        raise InvalidMesh("MESH_AT_OR_OUTSIDE_GRID_BOUNDARY", evidence)
    edge_open = mesh.is_edge_manifold(allow_boundary_edges=True)
    edge_closed = mesh.is_edge_manifold(allow_boundary_edges=False)
    vertex_manifold = mesh.is_vertex_manifold()
    orientable = mesh.is_orientable()
    evidence.update(edge_manifold=edge_open, edge_manifold_closed=edge_closed,
                    vertex_manifold=vertex_manifold, orientable=orientable)
    if not (edge_closed and vertex_manifold and orientable):
        raise InvalidMesh("OPEN_NONMANIFOLD_OR_NONORIENTABLE", evidence)
    evidence["self_intersecting"] = mesh.is_self_intersecting()
    if evidence["self_intersecting"]:
        raise InvalidMesh("SELF_INTERSECTION", evidence)
    component_ids, _, _ = mesh.cluster_connected_triangles()
    evidence["surface_components"] = len(np.unique(np.asarray(component_ids)))
    scene = o3d.t.geometry.RaycastingScene(nthreads=4)
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    flat = np.empty(int(np.prod(shape)), dtype=np.bool_)
    ray_disagreements = 0
    boundary_voxels = 0
    for start in range(0, len(flat), 65536):
        stop = min(start + 65536, len(flat))
        grid = np.column_stack(np.unravel_index(np.arange(start, stop), shape))
        xyz = o3d.core.Tensor(np.asarray(grid @ axes.T + origin, dtype=np.float32))
        distance = scene.compute_distance(xyz, nthreads=4).numpy()
        inside = scene.compute_occupancy(xyz, nthreads=4, nsamples=5).numpy()
        check = scene.compute_occupancy(xyz, nthreads=4, nsamples=3).numpy()
        if not np.isfinite(distance).all() or not np.isin(inside, (0, 1)).all():
            raise InvalidMesh("NONFINITE_OCCUPANCY_QUERY", evidence)
        on_boundary = distance <= 1e-5
        boundary_voxels += int(on_boundary.sum())
        ray_disagreements += int(np.count_nonzero((inside != check) & ~on_boundary))
        flat[start:stop] = (inside == 1) | on_boundary
    evidence.update(ray_disagreements=ray_disagreements, boundary_voxels=boundary_voxels,
                    occupied_voxels=int(flat.sum()), occupancy_rule="5-ray odd parity; 3-ray cross-check")
    if ray_disagreements or not flat.any():
        raise InvalidMesh("AMBIGUOUS_OR_EMPTY_OCCUPANCY", evidence)
    return flat.reshape(shape), evidence
