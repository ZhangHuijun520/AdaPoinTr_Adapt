"""Three coordinate-gradient paths of one bidirectional Euclidean Chamfer term."""
import torch


@torch.no_grad()
def runnerup(d2, indices, tile):
    parts = []
    for start in range(0, d2.shape[1], tile):
        end = start + tile
        block = d2[:, start:end].clone()
        block.scatter_(2, indices[:, start:end, None], float("inf"))
        parts.append(block.min(2).values)
    return torch.cat(parts, 1)


def frozen_distance(x, y, ix, iy):
    ymatch = y.gather(1, ix[..., None].expand(-1, -1, 3))
    xmatch = x.gather(1, iy[..., None].expand(-1, -1, 3))
    return .5 * (torch.linalg.vector_norm(x - ymatch, dim=-1).mean()
                 + torch.linalg.vector_norm(y - xmatch, dim=-1).mean())


@torch.no_grad()
def direct_runnerup(x, y, ix, iy, tile):
    """Minimum among all slots other than the selected slot, in bounded tiles."""
    other_x = x.new_full(x.shape[:2], float("inf"))
    other_y = y.new_full(y.shape[:2], float("inf"))
    for i in range(0, x.shape[1], tile):
        a = slice(i, i + tile)
        arange = torch.arange(i, min(i + tile, x.shape[1]), device=x.device)
        for j in range(0, y.shape[1], tile):
            b = slice(j, j + tile)
            brange = torch.arange(j, min(j + tile, y.shape[1]), device=y.device)
            squared = (x[:, a, None] - y[:, None, b]).square().sum(-1)
            ax = squared.masked_fill(ix[:, a, None] == brange, float("inf")).min(2).values
            ay = squared.masked_fill(iy[:, None, b] == arange[:, None], float("inf")).min(1).values
            other_x[:, a] = torch.minimum(other_x[:, a], ax)
            other_y[:, b] = torch.minimum(other_y[:, b], ay)
    return other_x, other_y


@torch.no_grad()
def direct_first(x, y, ix, iy):
    xm = x.gather(1, iy[..., None].expand(-1, -1, 3))
    ym = y.gather(1, ix[..., None].expand(-1, -1, 3))
    return ((x - ym).square().sum(-1), (y - xm).square().sum(-1))


def analyze_term(x, y, nearest_indices, *, tile=256, on_grad=lambda: None, dense_weighted=False):
    """Return both directional matches and three gradient pairs for the same leaves.

    Term gradients use the full batch mean, including for both G endpoints.
    Historical uses the exact torch.cdist fallback and the recorded (1, 1) weights.
    """
    if min(x.shape[1], y.shape[1]) < 2:
        raise ValueError("two neighbours are required in both directions")
    x = x.detach().requires_grad_(True)
    y = y.detach().requires_grad_(True)
    d2 = torch.cdist(x, y, p=2) ** 2
    hx, ix = d2.min(dim=2)
    hy, iy = d2.min(dim=1)
    # The frozen dense path puts both unit weights before the divisor.
    old = (1.0 * hx.sqrt().mean() + 1.0 * hy.sqrt().mean()) / 2.0 if dense_weighted else (
        hx.sqrt().mean() + hy.sqrt().mean()) / 2.0
    second_h = (runnerup(d2.detach(), ix, tile), runnerup(d2.detach().transpose(1, 2), iy, tile))
    first_h = (hx.detach(), hy.detach())
    on_grad()
    historical_grad = torch.autograd.grad(old, (x, y))
    historical_value = old.item()
    del d2, old, hx, hy
    jx, jy = nearest_indices(x, y, tile)
    first_c = direct_first(x, y, jx, jy)
    second_c = direct_runnerup(x, y, jx, jy, tile)

    fixed = frozen_distance(x, y, ix, iy)
    on_grad()
    fixed_grad = torch.autograd.grad(fixed, (x, y))
    candidate = frozen_distance(x, y, jx, jy)
    on_grad()
    candidate_grad = torch.autograd.grad(candidate, (x, y))

    def cpu(t):
        return t.detach().cpu()
    records = {}
    for k, axis in enumerate(("pred_to_gt", "gt_to_pred")):
        records[axis + "_old_index"] = cpu((ix, iy)[k])
        records[axis + "_candidate_index"] = cpu((jx, jy)[k])
        for label, first, second in (("old", first_h[k], second_h[k]),
                                      ("candidate", first_c[k], second_c[k])):
            d1, d2nd = first.double().sqrt(), second.double().sqrt()
            gap = d2nd - d1
            if not torch.isfinite(gap).all() or not (gap >= 0).all():
                raise ValueError(f"invalid {label} runner-up gap")
            for key, value in (("d1", d1), ("d2", d2nd), ("gap", gap)):
                records[f"{axis}_{label}_{key}"] = cpu(value)
    for i, endpoint in enumerate(("pred", "gt")):
        for label, value in (("old", historical_grad[i]), ("fixed_old_index", fixed_grad[i]),
                             ("candidate", candidate_grad[i])):
            if not torch.isfinite(value).all():
                raise ValueError(f"nonfinite {label} {endpoint} coordinate gradient")
            records[f"{endpoint}_{label}_gradient"] = cpu(value)
    return records, {"old": historical_value, "fixed_old_index": fixed.item(), "candidate": candidate.item()}
