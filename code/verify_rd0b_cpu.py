"""RD-0b artificial CPU fixture using the pinned historical P0C helpers."""
import copy
import json
import os
import random
import runpy
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
OUT = HERE / "RD0b_cpu_contract_v2"
ID = {"fold": "fixture", "step": 2, "case_ids": ["A", "B"]}


class Small(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.first = torch.nn.Linear(3, 3)
        self.second = torch.nn.Linear(3, 3)
        self.bn = torch.nn.BatchNorm1d(3)
        self.upsample_net = torch.nn.Module()
        self.upsample_net.folding_seed = torch.arange(6, dtype=torch.float32)

    def forward(self, x):
        return self.second(self.bn(self.first(x)))


def receipt(path, value):
    temp = path.with_suffix(".tmp")
    with temp.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, allow_nan=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    if os.name == "nt":
        temp.rename(path)
    else:
        os.link(temp, path)
        temp.unlink()
    return json.loads(path.read_bytes())


def signature(model, opt, rng, identity, mode=None):
    names = {id(p): n for n, p in model.named_parameters()}
    return {
        "parameter_groups": [[names[id(p)] for p in g["params"]] for g in opt.param_groups],
        "group_options": [{k:v for k,v in g.items() if k != "params"} for g in opt.param_groups],
        "mode": {n:m.training for n,m in model.named_modules()} if mode is None else mode,
        "grad_none": {n:p.grad is None for n,p in model.named_parameters()},
        "rng_sources": sorted(rng),
        "grid": dict(shape=list(model.upsample_net.folding_seed.shape),
                     dtype=str(model.upsample_net.folding_seed.dtype)),
        "identity": identity,
    }


def guard(cp, expected, found, original):
    for name in ("model", "optimizer", "grid", "rng", "identity", "loss"):
        original["need"](name in cp, "missing " + name)
    for key in expected:
        original["need"](expected[key] == found[key], key)
    original["need"](sorted(cp["rng"]) == expected["rng_sources"], "RNG fields")
    original["need"](cp["identity"] == expected["identity"], "case order")
    grid = cp["grid"]
    original["need"](list(grid.shape) == expected["grid"]["shape"]
                     and str(grid.dtype) == expected["grid"]["dtype"], "grid schema")


def train_step(model, opt, x):
    opt.zero_grad(set_to_none=True)
    objective = model(x).square().mean()
    objective.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 10., error_if_nonfinite=True)
    opt.step()
    opt.zero_grad(set_to_none=True)
    return float(objective.detach())


def main():
    assert torch.version.cuda is None and not torch.cuda.is_initialized()
    torch.set_num_threads(1)
    random.seed(97)
    np.random.seed(97)
    torch.manual_seed(97)
    b = json.loads((HERE / "RD0a_comparator_binding_v1.json").read_bytes())
    import hashlib
    for key in ("comparison", "failure_evidence_comparator"):
        f = b[key]["file"]
        assert hashlib.sha256(Path(f["path"]).read_bytes()).hexdigest() == f["sha256"]
    old = runpy.run_path(b["comparison"]["file"]["path"])
    witness = runpy.run_path(b["failure_evidence_comparator"]["file"]["path"])
    check = old["need"]
    OUT.mkdir()
    results = []

    def rejected(label, invoke, expected):
        try:
            invoke()
        except (ValueError, FileExistsError) as exc:
            assert expected in str(exc), (label, str(exc))
            results.append(dict(case=label, outcome="EXPECTED_REJECTION", reason=expected))
        else:
            raise AssertionError(label)

    m = Small()
    opt = old["optimizer"](m, torch)
    x = torch.randn(8, 3)
    loss = train_step(m, opt, x)
    loss = train_step(m, opt, x)
    state = old["snapshot"](m, opt, ID, loss, torch, np)
    want = signature(m, opt, state["rng"], ID)
    checkpoint = OUT / "fixture_step2.pt"
    pin = old["write_checkpoint"](checkpoint, state, torch)
    cp = torch.load(checkpoint, map_location="cpu", weights_only=True)
    assert old["sha_file"](checkpoint) == pin["sha256"]
    base_loss = train_step(m, opt, x)
    ref = copy.deepcopy(old["snapshot"](m, opt, dict(ID, step=3), base_loss, torch, np))
    restored = Small()
    restored_opt = old["optimizer"](restored, torch)
    signature_of = lambda: signature(restored, restored_opt, cp["rng"], ID)
    guard(cp, want, signature_of(), old)
    old["restore"](restored, restored_opt, cp, ID, torch, np)
    before = old["snapshot"](restored, restored_opt, ID, loss, torch, np)
    assert old["comparison"](before, cp, torch)["max_abs"] == 0
    assert torch.equal(before["grid"], cp["grid"])
    got_loss = train_step(restored, restored_opt, x)
    observed = old["snapshot"](restored, restored_opt, dict(ID, step=3), got_loss, torch, np)
    equality = old["comparison"](observed, ref, torch)
    assert equality["max_abs"] == equality["max_rel_l2"] == equality["loss_error"] == 0
    results.append(dict(case="cpu_save_close_read_restore_and_step", outcome="PASS", **{
        key: equality[key] for key in ("float_tensor_keys", "max_abs", "max_rel_l2", "loss_error")
    }))

    group = next(g for g in restored_opt.param_groups if len(g["params"]) >= 2)
    assert group["params"][0].shape == group["params"][1].shape
    group["params"][0], group["params"][1] = group["params"][1], group["params"][0]
    rejected("same_shape_parameter_order", lambda: guard(cp, want, signature_of(), old), "parameter_groups")
    group["params"][0], group["params"][1] = group["params"][1], group["params"][0]
    group["eps"] *= 2
    rejected("optimizer_group_option", lambda: guard(cp, want, signature_of(), old), "group_options")
    group["eps"] /= 2
    restored.eval()
    rejected("eval_mode", lambda: guard(cp, want, signature_of(), old), "mode")
    restored.train()
    restored.first.bias.grad = torch.zeros_like(restored.first.bias)
    rejected("zero_is_not_none", lambda: guard(cp, want, signature_of(), old), "grad_none")
    restored.first.bias.grad = None
    for field in ("rng", "grid"):
        bad = {key: val for key, val in cp.items() if key != field}
        rejected("missing_" + field, lambda: guard(bad, want, signature_of(), old), "missing " + field)
    partial_rng = dict(cp, rng={k:v for k,v in cp["rng"].items() if k != "python"})
    rejected("partial_rng", lambda: guard(partial_rng, want, signature_of(), old), "RNG fields")
    wrong_batch = dict(ID, case_ids=["B", "A"])
    rejected("reordered_batch", lambda: old["restore"](restored, restored_opt, cp, wrong_batch, torch, np),
             "checkpoint batch/step identity")
    rejected("checkpoint_no_overwrite", lambda: old["write_checkpoint"](checkpoint, cp, torch), "File exists")
    wrong_pin = dict(pin, path=str(checkpoint), sha256="0" * 64)
    rejected("hash_mismatch_before_read", lambda: old["exact"](wrong_pin), "asset ")
    def check_access(path):
        resolved = path.resolve()
        check(resolved == checkpoint.resolve(), "outside fixture read scope")
        return old["exact"](dict(pin, path=str(resolved)))
    assert check_access(checkpoint) == checkpoint
    rejected("outside_fixture_read_scope", lambda: check_access(HERE / "RD0a_frozen_batches_v1.json"),
             "outside fixture read scope")

    tensor = lambda v: torch.tensor([v], dtype=torch.float64)
    for label, a, r, passes in (
        ("absolute_at_limit", 1e-4, 0., False),
        ("relative_at_limit", 1e-12, 0., True),
        ("relative_over_limit", float(np.nextafter(1e-12, 1)), 0., False),
        ("absolute_over_with_relative_ok", 10.00011, 10., False),
        ("both_below_limit", 1.00009, 1., True),
    ):
        pair = dict(value=tensor(a), loss=0.), dict(value=tensor(r), loss=0.)
        if passes:
            old["comparison"](*pair, torch)
            results.append(dict(case=label, outcome="PASS"))
        else:
            rejected(label, lambda: old["comparison"](*pair, torch), "recovery tolerance")
    for label, a, r in (("loss_abs_only", 2e-6, 0.), ("loss_rel_only", 1.00009, 1.)):
        old["comparison"](dict(loss=a), dict(loss=r), torch)
        results.append(dict(case=label, outcome="PASS"))
    rejected("integer_step", lambda: old["comparison"](dict(state={"step":tensor(3.)},loss=0.),
             dict(state={"step":tensor(2.)},loss=0.),torch), "step exact")
    rejected("dtype", lambda: old["comparison"](dict(value=tensor(0).float(),loss=0.),
             dict(value=tensor(0),loss=0.),torch), "tensor identity")
    rejected("shape", lambda: old["comparison"](dict(value=tensor(0).reshape(1,1),loss=0.),
             dict(value=tensor(0),loss=0.),torch), "tensor identity")
    rejected("unexpected_key", lambda: old["comparison"](dict(value=tensor(0),loss=0.),
             dict(loss=0.),torch), "checkpoint schema")

    obs = dict(value=tensor(1.01), bad=tensor(float("nan")), loss=0.)
    reference = dict(value=tensor(1), bad=tensor(0), extra=tensor(0), loss=0.)
    replay_checkpoint = OUT / "fixture_negative_checkpoint.pt"
    negative_pin = old["write_checkpoint"](replay_checkpoint, obs, torch)
    observed_bad = torch.load(replay_checkpoint, map_location="cpu", weights_only=True)
    assert old["sha_file"](replay_checkpoint) == negative_pin["sha256"]
    assert torch.isnan(observed_bad["bad"]).all()
    table = witness["compare_replay"](observed_bad, reference, torch)
    raw = receipt(OUT / "failure_before_gate.json", table)
    assert raw == table and set(raw["failed_keys"]) == {"value", "bad", "extra"}
    assert raw["per_key"]["bad"]["reason"] == "nonfinite tensor"
    rejected("reject_after_atomic_evidence_readback", lambda: check(raw["passed"],"fixture failed gate"),
             "fixture failed gate")
    marker = OUT / "step_attempt.json"
    with patch.object(old["time"], "monotonic_ns", return_value=1_000_000_000):
        old["publish_step_attempt"](marker, ID)
    os.utime(marker, (10, 10))
    with patch.object(old["time"], "monotonic_ns", return_value=181_000_000_000), patch.object(old["time"], "time", return_value=3):
        old["check_step_budget"](marker, 180)
    results.append(dict(case="wall_clock_and_file_mtime_independent", outcome="PASS"))
    with patch.object(old["time"], "monotonic_ns", return_value=181_000_000_001):
        rejected("monotonic_timeout", lambda: old["check_step_budget"](marker, 180), "step budget")
    with patch.object(old["time"], "monotonic_ns", return_value=999_999_999):
        rejected("future_monotonic_marker", lambda: old["check_step_budget"](marker, 180), "step monotonic clock marker")
    assert not torch.cuda.is_initialized()
    receipt(OUT / "RD0b_cpu_fixture_receipt_v1.json", dict(
        status="PASS", torch=torch.__version__, python=os.sys.version.split()[0],
        cuda_initialized=False, cpu_fixture_adamw_steps=4, true_historical_checkpoints_opened=0,
        execution_scope="artificial CPU contract; historical source functions and fixture-only state guard",
        tests=results, checkpoint=pin, negative_checkpoint=negative_pin,
        fixture_sha256=old["sha_file"](Path(__file__)), comparator_binding=b,
        hashes={p.name:old["sha_file"](p) for p in OUT.iterdir() if p.is_file()},
    ))
    print("PASS", len(results), "checks,", sum(r["outcome"]=="EXPECTED_REJECTION" for r in results),
          "expected rejections", torch.__version__)


if __name__ == "__main__":
    main()
