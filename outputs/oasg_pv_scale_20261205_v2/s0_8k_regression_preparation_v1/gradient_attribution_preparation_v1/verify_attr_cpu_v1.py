"""Test exact runner-up ranks, gradients, and matching-only effect on an exact tie."""
import json
from pathlib import Path
import sys

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from s0_chamfer_v1 import nearest_indices, cd_euclidean
from attribution_math_v1 import analyze_term


def verify():
    torch.set_num_threads(1)
    rng = torch.Generator().manual_seed(20261206)
    x = torch.randn(2, 9, 3, generator=rng, dtype=torch.float64, requires_grad=True)
    y = torch.randn(2, 17, 3, generator=rng, dtype=torch.float64, requires_grad=True)
    calls = []
    rows, values = analyze_term(x, y, nearest_indices, tile=4, on_grad=lambda: calls.append(1))
    assert len(calls) == 3
    oracle = torch.cdist(x, y)
    for key, dist in (("pred_to_gt", oracle), ("gt_to_pred", oracle.transpose(1, 2))):
        pair, ids = dist.sort(dim=2)
        for backend in ("old", "candidate"):
            assert torch.equal(rows[f"{key}_{backend}_index"], ids[:, :, 0])
            torch.testing.assert_close(rows[f"{key}_{backend}_gap"], pair[:, :, 1] - pair[:, :, 0])
    candidate = cd_euclidean(x, y, 4)
    assert candidate.item() == values["candidate"]
    for key, reference in zip(("pred", "gt"), torch.autograd.grad(candidate, (x, y))):
        torch.testing.assert_close(rows[key + "_candidate_gradient"], reference, rtol=0, atol=0)

    a = torch.tensor([[[0., 0., 0.], [3., 0., 0.]]], dtype=torch.float64)
    b = torch.tensor([[[-1., 0., 0.], [1., 0., 0.], [4., 0., 0.]]], dtype=torch.float64)

    def other_tie(x, y, tile):
        ix, iy = nearest_indices(x, y, tile)
        ix[0, 0] = 1
        return ix, iy

    out, tied_losses = analyze_term(a, b, other_tie, tile=1, dense_weighted=True)
    assert out["pred_to_gt_old_index"][0, 0].item() == 0 and out["pred_to_gt_candidate_index"][0, 0].item() == 1
    assert out["pred_to_gt_old_gap"][0, 0].item() == out["pred_to_gt_candidate_gap"][0, 0].item() == 0
    assert len(set(tied_losses.values())) == 1
    expected = out["pred_candidate_gradient"] - out["pred_fixed_old_index_gradient"]
    numeric = out["pred_fixed_old_index_gradient"] - out["pred_old_gradient"]
    assert expected.abs().max().item() > .1 and numeric.abs().max().item() < 1e-15
    coincident, _ = analyze_term(a, a, nearest_indices, tile=1)
    assert coincident["pred_candidate_gradient"].abs().max().item() == 0
    return {"status": "PASS", "torch": torch.__version__, "asymmetric_batched_four_direction_readouts": True,
            "same_index_numeric_delta_in_exact_tie_fixture": numeric.abs().max().item(),
            "pure_match_delta_in_exact_tie_fixture": expected.abs().max().item(),
            "equal_tied_scalar_losses": True, "coincident_gradients_finite": True, "grad_calls_per_term": 3}


if __name__ == "__main__":
    receipt = verify()
    with (HERE / "cpu_contract_receipt_v1.json").open("x", encoding="utf-8") as f:
        json.dump(receipt, f, indent=2)
        f.write("\n")
    print(json.dumps(receipt))
