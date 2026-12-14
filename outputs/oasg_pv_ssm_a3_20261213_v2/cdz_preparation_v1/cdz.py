"""Exact-zero protection for the original Chamfer L1 reduction."""


def sqrt_zero_subgradient(distance_sq):
    import torch

    if not bool((torch.isfinite(distance_sq) & (distance_sq >= 0)).all()):
        raise ValueError("Chamfer squared distances must be finite and nonnegative")
    positive = distance_sq > 0
    safe = torch.where(positive, distance_sq, torch.ones_like(distance_sq))
    return torch.where(positive, safe.sqrt(), torch.zeros_like(distance_sq))


def chamfer_l1_cdz(prediction, target):
    from extensions.chamfer_dist import ChamferFunction

    d1, d2 = ChamferFunction.apply(prediction, target)
    return (sqrt_zero_subgradient(d1).mean() + sqrt_zero_subgradient(d2).mean()) / 2
