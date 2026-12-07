"""CPU regressions for the distance candidate and hook/slot boundary."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import torch
from torch import nn

from s0_chamfer_v1 import cd_euclidean, nearest_indices, reconstruction_loss
from s0_loss_probe_v1 import compare_loss
from s0_native_observer_v1 import observe_8k


HERE = Path(__file__).resolve().parent


def assert_close(a, b, tolerance):
    torch.testing.assert_close(a, b, atol=tolerance, rtol=tolerance)


def full_distance(x, y):
    pair = torch.cdist(x, y, compute_mode="donot_use_mm_for_euclid_dist")
    return (pair.min(1).values.mean() + pair.min(2).values.mean()) / 2


def check_distances():
    rng = torch.Generator().manual_seed(2026120511)
    result = {}
    for dtype, tolerance in ((torch.float64, 1e-12), (torch.float32, 1e-6)):
        x = torch.randn(2, 11, 3, dtype=dtype, generator=rng, requires_grad=True)
        y = torch.randn(2, 17, 3, dtype=dtype, generator=rng, requires_grad=True)
        reference = full_distance(x, y)
        g_ref = torch.autograd.grad(reference, (x, y))
        distances = torch.cdist(x.detach(), y.detach(), compute_mode="donot_use_mm_for_euclid_dist")
        loss_error, grad_error = 0., 0.
        for size in (1, 4, 7, 32):
            ix, iy = nearest_indices(x, y, size)
            assert torch.equal(ix, distances.argmin(2)) and torch.equal(iy, distances.argmin(1))
            value = cd_euclidean(x, y, size)
            grads = torch.autograd.grad(value, (x, y))
            assert_close(value, reference, tolerance)
            loss_error = max(loss_error, abs((value - reference).item()))
            for actual, expected in zip(grads, g_ref):
                assert_close(actual, expected, tolerance)
                grad_error = max(grad_error, (actual - expected).abs().max().item())
        result[str(dtype)] = {"max_abs_loss": loss_error, "max_abs_gradient": grad_error}
    q = torch.tensor([[[0., 0., 0.]]], dtype=torch.float64, requires_grad=True)
    z = torch.tensor([[[0., 0., 0.]]], dtype=torch.float64, requires_grad=True)
    grads = torch.autograd.grad(cd_euclidean(q, z, 1), (q, z))
    assert all(torch.equal(value, torch.zeros_like(value)) for value in grads)
    tie = torch.tensor([[[1., 0., 0.], [3., 0., 0.], [-1., 0., 0.]]], dtype=torch.float64)
    assert nearest_indices(q, tie, 2)[0].item() == 0
    tie[0, 2, 0] += 1e-8
    assert nearest_indices(q, tie, 2)[0].item() == 2
    for invalid in (q[:, :0], q.detach().fill_(float("nan")), q.detach().fill_(float("inf"))):
        try:
            nearest_indices(invalid, z)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid distance input accepted")
    result.update(zero_gradient="zero_on_both_endpoints", ties="first_global_index",
                  near_tie="strictly_closer_later_tile", invalid_input="rejected")
    return result


def check_historical_loss():
    j0 = json.loads((HERE.parent / "j0_readonly_v1/PV_SCALE_J0_asset_delta_manifest_v1.json").read_bytes())
    entry = Path(j0["parent_sources"]["extensions/chamfer_dist/__init__.py"]["path"])
    spec = importlib.util.spec_from_file_location("s0_historical_chamfer", entry)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.chamfer = None  # CPU use of the historical source's actual fallback branch.
    coarse = module.ChamferDistanceL1()
    fine = module.ChamferDistanceL1Directional(1., 1.)

    class Fixture:
        @staticmethod
        def get_loss(ret, target, epoch, partial=None):
            q, _, _, p = ret
            return p.new_zeros(()), coarse(q, target) + fine(p, target)

    gen = torch.Generator().manual_seed(840)
    anchor = torch.randn(1, 7, 3, generator=gen, requires_grad=True)
    pred = torch.randn(1, 13, 3, generator=gen, requires_grad=True)
    target = torch.randn(1, 19, 3, generator=gen)
    calls = []
    evidence = compare_loss(Fixture(), (anchor, None, None, pred), target, None,
                            (("coarse_fixture", anchor), ("dense_fixture", pred)), tile=4, on_call=calls.append)
    assert evidence["pass"]
    assert calls == ["get_loss", "candidate_loss", "autograd_grad", "autograd_grad"]
    a = torch.zeros(1, 1, 3, requires_grad=True)
    b = torch.zeros(1, 1, 3, requires_grad=True)
    old = torch.autograd.grad(coarse(a, b), (a, b))
    return dict(fp32_cpu_fallback=evidence, call_order=calls, old_fallback_coincident_gradients_finite=
                all(torch.isfinite(g).all().item() for g in old))


def fake_fps(points, count):
    return (torch.arange(count)[None, :] * 2 + 1).to(torch.int32)


pointnet2_utils = SimpleNamespace(furthest_point_sample=fake_fps)


class Grouper(nn.Module):
    @staticmethod
    def fps_downsample(points, count):
        idx = pointnet2_utils.furthest_point_sample(points, count).long()
        return points.gather(1, idx[..., None].expand(-1, -1, 3))


class Head(nn.Module):
    def forward(self, global_feature, memory, anchors):
        delta = torch.full_like(anchors, .125)
        return anchors + delta, delta


class Block(nn.Module):
    def forward(self, *args):
        return args[0]


class Decoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.blocks = nn.ModuleList([Block()])

    def forward(self, q, positions):
        order = torch.arange(255, -1, -1)[None, :]
        indices = torch.zeros((1, 256, 8), dtype=torch.long)
        return self.blocks[0](q, q, positions, positions, q, q, order, order, order, indices, indices)


class FC(nn.Module):
    def forward(self, query):
        return torch.zeros((1, 256, 32, 3), dtype=query.dtype)


class FakeModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.base_model = nn.Module()
        self.base_model.grouper = Grouper()
        self.base_model.coarse_pred = Head()
        self.base_model.decoder = Decoder()
        self.decode_head = FC()
        self.calls = 0

    def forward(self, xyz):
        self.calls += 1
        b = self.base_model
        anchors = b.grouper.fps_downsample(b.grouper.fps_downsample(xyz, 512), 256)
        memory = torch.zeros(1, 256, 384)
        coarse, _ = b.coarse_pred(None, memory, anchors)
        pointnet2_utils.furthest_point_sample(xyz, 128)
        decoder = b.decoder(memory, coarse)
        dense = (self.decode_head(decoder) + coarse[:, :, None, :]).reshape(1, 8192, 3)
        return coarse, dense


def check_observer():
    fixture = FakeModel().eval()
    xyz = torch.arange(8192 * 3, dtype=torch.float32).reshape(1, 8192, 3)
    result = observe_8k(fixture, xyz)
    assert fixture.calls == 1 and pointnet2_utils.furthest_point_sample is fake_fps
    assert torch.equal(result["fps256_input_rows"], (torch.arange(256) * 4 + 3)[None, :])
    assert not fixture.base_model.coarse_pred._forward_hooks and not fixture.decode_head._forward_hooks
    assert result["dense"].shape == xyz.shape
    fixture.train()
    try:
        observe_8k(fixture, xyz)
    except ValueError:
        pass
    else:
        raise AssertionError("observer accepted training state")
    return {"fixture_forwards": fixture.calls, "probe_cleanup": True, "captured": sorted(result)}


if __name__ == "__main__":
    torch.set_num_threads(1)
    tests = dict(status="PASS", torch=torch.__version__, execution_device="cpu",
                 distance=check_distances(), historical_loss=check_historical_loss(), observer=check_observer())
    with (HERE / "artificial_cpu_receipt_v2.json").open("x", encoding="utf-8") as f:
        json.dump(tests, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(tests, allow_nan=False))
