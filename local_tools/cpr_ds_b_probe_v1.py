"""DS-B single-case probe using only frozen visible inputs."""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree

from cpr_p1_ho55_visible_score_v1 import policy


RADII = (2.0, 3.0)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def radius_graph(anchors, points, radius):
    tree = cKDTree(points)
    columns, offsets = [], [0]
    for start in range(0, len(anchors), 128):
        block = anchors[start:start + 128]
        rows = tree.query_ball_point(block, np.nextafter(radius, np.inf), workers=1)
        for xyz, candidates in zip(block, rows):
            ids = np.asarray(sorted(candidates), dtype=np.int32)
            ids = ids[np.linalg.norm(points[ids] - xyz, axis=1) <= radius]
            columns.extend(ids)
            offsets.append(len(columns))
    return csr_matrix(
        (np.ones(len(columns), dtype=bool), columns, offsets),
        shape=(len(anchors), len(points)),
    )


def row(graph, i):
    return graph.indices[graph.indptr[i]:graph.indptr[i + 1]]


class Support:
    def __init__(self, graph, weight):
        self.graph = graph
        self.reverse = graph.T.tocsr()
        self.weight = weight
        self.active = np.ones(graph.shape[1], dtype=bool)
        self.count = np.diff(graph.indptr).copy()
        self.z = int(weight[self.count > 0].sum())
        require(self.z > 0, "zero initial covered weight")
        self.cost = np.zeros(graph.shape[1], dtype=np.int64)
        self.lost = 0
        single = self.count == 1
        np.add.at(self.cost, graph.indices[graph.indptr[:-1][single]], weight[single])

    def delete(self, j):
        require(self.active[j], "duplicate deletion")
        self.active[j] = False
        for i in row(self.reverse, j):
            old = self.count[i]
            require(old > 0, "invalid adjacency count")
            self.count[i] -= 1
            if old == 2:
                ids = row(self.graph, i)
                survivor = ids[self.active[ids]]
                require(len(survivor) == 1, "invalid surviving support")
                self.cost[survivor[0]] += self.weight[i]
            elif old == 1:
                self.lost += int(self.weight[i])
        self.cost[j] = 0

    def verify(self):
        filtered = self.graph[:, self.active].tocsr()
        counts = np.diff(filtered.indptr)
        single = counts == 1
        expected = np.zeros_like(self.cost)
        ids = np.flatnonzero(self.active)
        np.add.at(expected, ids[filtered.indices[filtered.indptr[:-1][single]]], self.weight[single])
        require(np.array_equal(counts, self.count) and np.array_equal(expected, self.cost),
                "incremental/full mismatch")
        require(self.z - int(self.weight[counts > 0].sum()) == self.lost, "loss conservation")


def weights(points, b):
    voxel = np.floor(points)
    _, inverse, counts = np.unique(voxel, axis=0, return_inverse=True, return_counts=True)
    return np.floor((2**24) * b.astype(np.float64) / counts[inverse] + 0.5).astype(np.int64)


def feasible(a, deletion, insertion):
    return len(deletion) == len(insertion) and bool(
        np.all(np.sort(a[deletion]) > np.sort(a[insertion]))
    )


def protection_key(cost, z):
    return max(int(cost[0]) * int(z[1]), int(cost[1]) * int(z[0]))


def capacity(a, eligible, deletion, insertion):
    external = np.setdiff1d(eligible, deletion)
    if not len(deletion):
        return np.empty(0, dtype=int), np.empty(0, dtype=int), 0
    require(feasible(a, deletion, insertion), "original matching infeasible")
    drop = np.lexsort((deletion, a[deletion]))[0]
    rest = np.delete(deletion, drop)
    # Replacing the weakest member maximizes every sorted distance order statistic.
    alternatives = [e for e in external if feasible(a, np.append(rest, e), insertion)]
    replaceable = []
    if alternatives:
        strongest = max(alternatives, key=lambda j: (a[j], -int(j)))
        replaceable = [j for i, j in enumerate(deletion)
                       if feasible(a, np.append(np.delete(deletion, i), strongest), insertion)]
    return (np.asarray(alternatives, dtype=int), np.asarray(replaceable, dtype=int),
            int(np.count_nonzero(a[eligible] > a[insertion].min())))


def probe(u, f, a, r, b, historical_t, historical_l, *, production=True):
    n = len(u)
    require(u.shape == (n, 3) and u.dtype == np.float64 and np.isfinite(u).all(), "world FP64")
    if production:
        require(n == 16384 and len(f) == 8192, "fixed pool/point budget")
    require(f.ndim == 1 and f.dtype.kind in "iu" and len(f) > 0 and
            np.all((0 <= f) & (f < n)) and np.all(f[1:] > f[:-1]), "sorted unique F IDs")
    for scores in (a, r, b):
        require(scores.shape == (n,) and scores.dtype.kind == "f" and np.isfinite(scores).all(),
                "finite score vector")
    require(np.all(a >= 0) and np.all((0 <= r) & (r <= 1)) and
            np.all((0 <= b) & (b <= 1)), "score range")
    for ids in (historical_t, historical_l):
        require(ids.ndim == 1 and ids.dtype.kind in "iu", "frozen GD IDs")
    t, l, k = policy(a[None], r[None], b[None], f, [(0, .70, .20, .05)])
    k = int(k[0])
    t, l = t[0, :k], l[0, :k]
    require(np.array_equal(t, historical_t) and np.array_equal(l, historical_l), "GD51 replay mismatch")
    eligible = f[(r[f] >= .70) & (b[f] <= .20)]
    alternatives, replaceable, m_capacity = capacity(a, eligible, t, l)
    w = weights(u, b)
    support = [Support(radius_graph(u, u[f], radius), w) for radius in RADII]
    initial = np.stack([s.cost.copy() for s in support])
    z = np.asarray([s.z for s in support], dtype=np.int64)
    offsets = [0]
    rows, dynamic, pairable, lost = [], [], [], []
    states = sorted({0, k // 2, max(k - 1, 0)})
    seen = 0
    for prefix in states:
        for j in t[seen:prefix]:
            for s in support:
                s.delete(int(np.searchsorted(f, j)))
        seen = prefix
        cols = np.searchsorted(f, eligible)
        cols = cols[support[0].active[cols]]
        for s in support:
            s.verify()
        current = np.stack([s.cost[cols] for s in support], axis=1)
        require(np.all(current >= initial[:, cols].T), "proxy responsibility decreased")
        rows.extend(cols)
        dynamic.append(current)
        pairable.extend(a[f[cols]] > a[l[prefix:]].min() if prefix < k else np.zeros(len(cols), bool))
        offsets.append(len(rows))
        lost.append([s.lost for s in support])
    for j in t[seen:]:
        for s in support:
            s.delete(int(np.searchsorted(f, j)))
    for s in support:
        s.verify()
    cols = np.asarray(rows, dtype=np.int64)
    return dict(u=u, f=f, t=t, l=l, k=np.asarray(k), eligible=eligible, z=z,
                states=np.asarray(states), offsets=np.asarray(offsets), ids=f[cols], b=b[f[cols]],
                initial=initial[:, cols].T, dynamic=np.concatenate(dynamic),
                pairable=np.asarray(pairable, dtype=bool), lost=np.asarray(lost, dtype=np.int64),
                final_lost=np.asarray([s.lost for s in support], dtype=np.int64),
                alternatives=alternatives, replaceable=replaceable, m_capacity=np.asarray(m_capacity))
