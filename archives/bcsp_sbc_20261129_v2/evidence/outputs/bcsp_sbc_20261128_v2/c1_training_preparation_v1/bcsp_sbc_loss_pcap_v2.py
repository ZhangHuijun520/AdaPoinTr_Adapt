"""SBC isolated objectives. No data loader, model, launch, or training side effects."""
from dataclasses import dataclass
import hashlib
import math
from pathlib import Path

import torch

CHAMFER_SHA256 = "6456934164750c2d326236effe4827dc37c77a7d6d915d3c28fa65a90a9b1c50"


def tensor_sha(tensor):
    return hashlib.sha256(tensor.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def finite(tensor, name):
    require(bool(torch.isfinite(tensor).all()), name + " is nonfinite")


class FrozenChamferBridge:
    """One original pairwise call per Q/G or P/G pair; retain original sqrt behavior."""
    def __init__(self, frozen_module):
        require(hashlib.sha256(Path(frozen_module.__file__).read_bytes()).hexdigest()
                == CHAMFER_SHA256, "unbound Chamfer source")
        self.module = frozen_module

    def pair(self, prediction, target):
        for t in (prediction, target):
            require(t.ndim == 3 and t.shape[-1] == 3 and t.shape[1] > 0,
                    "invalid point shape")
            require(t.dtype in (torch.float32, torch.float64), "invalid point dtype")
            finite(t, "point tensor")
        require(prediction.shape[0] == target.shape[0] > 0
                and prediction.device == target.device and prediction.dtype == target.dtype,
                "point batch/device/dtype mismatch")
        m = self.module
        if m.chamfer is None:
            a, b = m._torch_chamfer_forward(prediction, target)
        else:
            a, b = m.ChamferFunction.apply(prediction, target)
        a, b = torch.sqrt(a), torch.sqrt(b)
        # Same original symmetric Euclidean mean, no epsilon or stable replacement.
        return (a.mean() + b.mean()) / 2, b

    def l0(self, coarse, prediction, target):
        require(not coarse.requires_grad and not target.requires_grad,
                "coarse/GT must be frozen")
        coarse_cd, _ = self.pair(coarse, target)
        dense_cd, g_to_p = self.pair(prediction, target)
        return coarse_cd + dense_cd, coarse_cd, dense_cd, g_to_p


@dataclass(frozen=True)
class BoundRegions:
    labels: torch.Tensor
    case_ids: tuple
    target_hashes: tuple
    label_hashes: tuple

    def validate(self, target):
        require(self.labels.dtype == torch.uint8 and self.labels.shape == target.shape[:2]
                and self.labels.device == target.device, "region layout changed")
        require(len(self.case_ids) == target.shape[0]
                and len(set(self.case_ids)) == len(self.case_ids), "invalid case identities")
        require(len(self.target_hashes) == len(self.label_hashes) == target.shape[0],
                "region identity count mismatch")
        for i in range(target.shape[0]):
            require(tensor_sha(target[i]) == self.target_hashes[i], "GT row bytes changed")
            require(tensor_sha(self.labels[i]) == self.label_hashes[i], "label bytes changed")
            require(bool(((self.labels[i] == 0) | (self.labels[i] == 1)).all()),
                    "region must be uint8 E=0 / J=1")
            require(int((self.labels[i] == 0).sum()) >= 32
                    and int((self.labels[i] == 1).sum()) >= 32, "region support below 32")


def bind_regions(target, labels, case_ids, records):
    """Each record binds case ID, ordered FP32 target SHA and ordered label SHA."""
    require(target.dtype == torch.float32 and not target.requires_grad,
            "label binding requires frozen FP32 GT")
    require(len(case_ids) == len(records) == target.shape[0], "record count mismatch")
    for case, rec in zip(case_ids, records):
        require(rec["case_id"] == case, "case ID mismatch")
    result = BoundRegions(labels.detach().clone(), tuple(case_ids),
                          tuple(r["target_sha256"] for r in records),
                          tuple(r["labels_sha256"] for r in records))
    result.validate(target)
    return result


def tail_mean(distances):
    require(distances.ndim == 1 and distances.numel() > 0, "empty tail")
    finite(distances, "tail distances")
    # Original row order breaks exact ties; only the index selection is detached.
    index = torch.argsort(distances.detach(), descending=True, stable=True)
    return distances[index[:(distances.numel() + 9) // 10]].mean()


def band_phi(distance_mm):
    finite(distance_mm, "physical distances")
    require(bool((distance_mm >= 0).all()), "negative distance")
    u = ((distance_mm - 1.0) / 2.0).clamp(0.0, 1.0)
    return 3.0 * u.square() - 2.0 * u.pow(3)


def auxiliary(distances, target, arm, scale=None, regions=None):
    require(arm in ("H", "B", "S"), "no auxiliary for this arm")
    require(distances.shape == target.shape[:2], "G->P row layout mismatch")
    finite(distances, "G->P distances")
    require(bool((distances >= 0).all()), "negative distance")
    if arm in ("H", "S"):
        require(isinstance(regions, BoundRegions), "missing bound regions")
        regions.validate(target)
    if arm in ("B", "S"):
        require(isinstance(scale, torch.Tensor) and scale.shape == (target.shape[0],)
                and not scale.requires_grad and scale.device == distances.device,
                "scale must be frozen per-case D-only scalar")
        finite(scale, "scale")
        require(bool((scale > 0).all()), "nonpositive scale")
        values = band_phi(distances * scale[:, None])
    if arm == "B":
        return values.mean(dim=1).mean()  # all rows, including saturated rows
    per_case = []
    for i in range(target.shape[0]):
        e, j = regions.labels[i] == 0, regions.labels[i] == 1
        if arm == "H":
            per_case.append((tail_mean(distances[i, e]) + tail_mean(distances[i, j])) / 2)
        else:
            per_case.append((values[i, e].mean() + values[i, j].mean()) / 2)
    return torch.stack(per_case).mean()


def objective(bridge, coarse, prediction, target, arm, coefficient=0.0,
              scale=None, regions=None):
    require(arm in ("R", "H", "B", "S"), "invalid train arm")
    require(math.isfinite(coefficient) and coefficient >= 0, "invalid coefficient")
    require(arm != "R" or coefficient == 0, "R cannot use an auxiliary coefficient")
    l0, coarse_cd, dense_cd, distances = bridge.l0(coarse, prediction, target)
    aux = None if arm == "R" else auxiliary(distances, target, arm, scale, regions)
    # R never reads labels, scale or evaluates any auxiliary.
    total = l0 if aux is None else l0 + coefficient * aux
    finite(total, "loss")
    return {"loss": total, "L0": l0, "coarse_cd": coarse_cd,
            "dense_cd": dense_cd, "auxiliary": aux, "G_to_P": distances}


def freeze_lambdas(rows):
    """Pure calibration rule; rows are five separately measured training batches.

    Each row has L0, grad_L0_FC, grad_L0_P, and H/B/S entries with
    value, grad_FC, grad_P (unweighted norms). No real calibration is run here.
    """
    require(len(rows) == 5, "exactly five calibration batches required")
    ratios = {a: [] for a in ("H", "B", "S")}
    for row in rows:
        for key in ("L0", "grad_L0_FC", "grad_L0_P"):
            require(math.isfinite(row[key]) and row[key] > 1e-12,
                    "degenerate calibration denominator")
        for a in ratios:
            values = [row[a][k] for k in ("value", "grad_FC", "grad_P")]
            require(all(math.isfinite(v) and v >= 0 for v in values), "bad calibration value")
            ratios[a].append((values[0] / row["L0"], values[1] / row["grad_L0_FC"],
                              values[2] / row["grad_L0_P"]))
    def ceiling(limit, value):
        return limit / value if value > 0 else math.inf
    def choose(arms):
        return min(0.10, ceiling(0.20, max(v[0] for a in arms for v in ratios[a])),
                   ceiling(0.25, max(v[1] for a in arms for v in ratios[a])),
                   ceiling(0.50, max(v[2] for a in arms for v in ratios[a])))
    lh, lb = choose(("H",)), choose(("B", "S"))
    for a in ratios:
        lam = lh if a == "H" else lb
        require(sum(lam * v[1] >= .02 for v in ratios[a]) >= 4,
                "ineffective weighted FC gradient")
        require(max(lam * v[0] for v in ratios[a]) <= .20 + 1e-12
                and max(lam * v[1] for v in ratios[a]) <= .25 + 1e-12
                and max(lam * v[2] for v in ratios[a]) <= .50 + 1e-12,
                "weighted loss/gradient ceiling failed")
    return {"lambda_H": lh, "lambda_band": lb, "ratios": ratios}
