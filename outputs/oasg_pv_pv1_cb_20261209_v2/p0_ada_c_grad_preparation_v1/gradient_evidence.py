"""Summarize gradient and Chamfer evidence without adding model or distance calls."""
from contextlib import contextmanager

import torch


def summary(value):
    if value is None:
        return {"state": "missing"}
    t = value.detach()
    finite = torch.isfinite(t)
    zeros = int((t==0).sum())
    nan = int(torch.isnan(t).sum())
    inf = int(torch.isinf(t).sum())
    worst = t.abs().masked_fill(~finite,0).max().item() if t.numel() else 0.
    state = "nonfinite" if nan or inf else "zero" if zeros==t.numel() else "finite"
    result = dict(state=state, shape=list(t.shape), dtype=str(t.dtype), elements=t.numel(),
                  zero=zeros, nan=nan, inf=inf, max_finite_abs=worst)
    if t.ndim==0:
        result["value"] = None if nan or inf else t.item()
    return result


def parameter_rows(model, rank_ids):
    return [dict(name=name, expected_missing=id(p) in rank_ids, **summary(p.grad))
            for name,p in model.named_parameters()]


def guard_decision(rows):
    # Match the original guard, which permitted finite gradients in rank parameters.
    failed = [r["name"] for r in rows if r["state"]=="nonfinite" or
              (r["state"]=="missing" and not r["expected_missing"])]
    return dict(original_guard_passed=not failed,failing_names=failed)


@contextmanager
def observe_chamfer(module, loss, captures):
    """Retain actual squared nearest vectors and scalars from the original calls."""
    original = module._torch_chamfer_forward

    def tap(x,y):
        result=original(x,y)
        captures.append(dict(shapes=[list(x.shape),list(y.shape)],
                             squared_nearest=[d.detach() for d in result]))
        return result

    def loss_tap(_,inputs,result):
        captures[-1]["scalar"]=result.detach()

    handle=loss.register_forward_hook(loss_tap)
    module._torch_chamfer_forward=tap
    try:
        yield
    finally:
        module._torch_chamfer_forward=original
        handle.remove()


def chamfer_rows(captures):
    expected=("auxiliary_unweighted","coarse","dense")
    if len(captures)!=3:
        raise ValueError("expected exactly three original Chamfer calls")
    return [dict(term=key, shapes=r["shapes"], scalar=summary(r["scalar"]),
                 per_example=[[
                     summary(vector[i]) for vector in r["squared_nearest"]]
                     for i in range(r["shapes"][0][0])])
            for key,r in zip(expected,captures)]
