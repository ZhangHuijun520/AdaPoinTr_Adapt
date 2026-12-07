"""Bounded exact-search candidate for the original bidirectional Euclidean CD."""
import torch


@torch.no_grad()
def nearest_indices(x, y, tile=256):
    if (x.ndim != 3 or y.ndim != 3 or x.shape[0] != y.shape[0] or x.shape[0] == 0
            or min(x.shape[1], y.shape[1]) == 0 or x.shape[2] != 3 or y.shape[2] != 3
            or x.dtype != y.dtype or x.dtype not in (torch.float32, torch.float64)
            or x.device != y.device or type(tile) is not int or tile < 1):
        raise ValueError("expected nonempty matching FP32/FP64 batched XYZ and a positive tile")
    if not (torch.isfinite(x).all() and torch.isfinite(y).all()):
        raise ValueError("nonfinite coordinates")
    batch, nx, _ = x.shape
    ny = y.shape[1]
    dx = x.new_full((batch, nx), float("inf"))
    dy = y.new_full((batch, ny), float("inf"))
    ix = torch.zeros((batch, nx), device=x.device, dtype=torch.long)
    iy = torch.zeros((batch, ny), device=x.device, dtype=torch.long)
    for i in range(0, nx, tile):
        a = slice(i, i + tile)
        for j in range(0, ny, tile):
            b = slice(j, j + tile)
            squared = (x[:, a, None] - y[:, None, b]).square().sum(-1)
            best_x, local_x = squared.min(2)
            best_y, local_y = squared.min(1)
            update_x = best_x < dx[:, a]
            update_y = best_y < dy[:, b]
            ix[:, a] = torch.where(update_x, local_x + j, ix[:, a])
            iy[:, b] = torch.where(update_y, local_y + i, iy[:, b])
            dx[:, a] = torch.minimum(dx[:, a], best_x)
            dy[:, b] = torch.minimum(dy[:, b], best_y)
    if not (torch.isfinite(dx).all() and torch.isfinite(dy).all()):
        raise ValueError("nonfinite nearest-pair search distance")
    return ix, iy


def cd_euclidean(x, y, tile=256):
    ix, iy = nearest_indices(x, y, tile)
    matched_y = y.gather(1, ix[..., None].expand(-1, -1, 3))
    matched_x = x.gather(1, iy[..., None].expand(-1, -1, 3))
    # vector_norm selects the finite zero subgradient at coincident coordinates.
    forward = torch.linalg.vector_norm(x - matched_y, dim=-1)
    reverse = torch.linalg.vector_norm(y - matched_x, dim=-1)
    return .5 * (forward.mean() + reverse.mean())


def reconstruction_loss(coarse, dense, target, tile=256):
    return cd_euclidean(coarse, target, tile) + cd_euclidean(dense, target, tile)
