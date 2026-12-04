"""Evaluate already frozen DS-B states against physical A1 surface elements."""
import numpy as np
from scipy.spatial import cKDTree

from cpr_ds_b_probe_v1 import RADII, radius_graph, require


def responsibility(centers, area, is_j, points):
    tree = cKDTree(points)
    distance, ids = tree.query(centers, k=2, eps=0, workers=1)
    valid = ids < len(points)
    distance[valid] = np.linalg.norm(points[ids[valid]] - np.broadcast_to(
        centers[:, None, :], (*ids.shape, 3))[valid], axis=1)
    area_sum = np.asarray([area[~is_j].sum(), area[is_j].sum()])
    values, masks = [], []
    for radius in RADII:
        single = (distance[:, 0] <= radius) & (distance[:, 1] > radius)
        nearest = ids[:, 0].copy()
        count = np.empty(len(centers), dtype=np.int32)
        for start in range(0, len(centers), 4096):
            block = slice(start, start + 4096)
            graph = radius_graph(centers[block], points, radius)
            count[block] = np.diff(graph.indptr)
            # Use the closed-ball recount for numerically ambiguous neighbors.
            near = np.any(np.abs(distance[block] - radius) <= 8 * np.spacing(radius), axis=1)
            local_single = single[block]
            local_single[near] = count[block][near] == 1
            local_nearest = nearest[block]
            local_nearest[near & local_single] = graph.indices[
                graph.indptr[:-1][near & local_single]]
            require(np.array_equal(local_single, count[block] == 1) and
                    np.array_equal(local_nearest[local_single],
                                   graph.indices[graph.indptr[:-1][local_single]]),
                    "nearest-two / independent radius recount mismatch")
        for region, mask in enumerate((~is_j, is_j)):
            use = single & mask
            summed = np.bincount(nearest[use], weights=area[use], minlength=len(points))
            require(np.isclose(summed.sum(), area[use].sum(), atol=0, rtol=1e-12),
                    "unique area conservation")
            values.append(100 * summed / area_sum[region])
        masks.append(count)
    return np.stack(values, axis=1), np.stack(masks, axis=1)


def evaluate(p, centers, area, is_j):
    n = len(centers)
    require(centers.shape == (n, 3) and centers.dtype == np.float64 and np.isfinite(centers).all(),
            "physical A1 centers")
    require(area.shape == (n,) and area.dtype == np.float64 and np.isfinite(area).all() and
            np.all(area > 0), "physical A1 areas")
    require(is_j.shape == (n,) and is_j.dtype == bool and is_j.any() and (~is_j).any(),
            "both A1 surface partitions")
    f, t = p["f"], p["t"]
    rows, emergent, depleted, new_unique = [], [], [], []
    for i, prefix in enumerate(p["states"]):
        ids = p["ids"][p["offsets"][i]:p["offsets"][i + 1]]
        retained = np.setdiff1d(f, t[:prefix], assume_unique=True)
        require(np.array_equal(ids, np.intersect1d(retained, p["eligible"], assume_unique=True)),
                "frozen probe row alignment")
        values, counts = responsibility(centers, area, is_j, p["u"][retained])
        if i == 0:
            initial, initial_counts = values, counts
        current = values[np.searchsorted(retained, ids)]
        original = initial[np.searchsorted(f, ids)]
        require(np.all(current >= original - 1e-12), "true responsibility decreased")
        rows.append(current)
        emergent.append((original == 0) & (current > 0) & (prefix > 0))
        depleted.append((initial_counts >= 2) & (counts == 0))
        new_unique.append((initial_counts >= 2) & (counts == 1))
    retained = np.setdiff1d(f, t, assume_unique=True)
    _, final_counts = responsibility(centers, area, is_j, p["u"][retained])
    return dict(ids=p["ids"], states=p["states"], offsets=p["offsets"],
                true_pp=np.concatenate(rows), emergent=np.concatenate(emergent),
                depleted_count=np.count_nonzero(depleted, axis=1),
                new_unique_count=np.count_nonzero(new_unique, axis=1),
                final_loss=(initial_counts > 0) & (final_counts == 0))
