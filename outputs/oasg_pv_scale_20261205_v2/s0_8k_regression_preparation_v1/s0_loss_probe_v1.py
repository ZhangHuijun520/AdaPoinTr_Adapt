"""Comparison on one already-computed native training graph, without a parameter update."""
import torch

from s0_chamfer_v1 import reconstruction_loss


def compare_loss(model, ret, target, partial, named_shared_parameters, *, epoch=0, tile=256, on_call=None):
    names, parameters = zip(*named_shared_parameters)
    if len(set(names)) != len(names) or not all(value.requires_grad for value in parameters):
        raise ValueError("shared trainable parameters must be explicitly selected")
    if on_call is not None:
        on_call("get_loss")
    denoise, original = model.get_loss(ret, target, epoch, partial=partial)
    if denoise.ndim or original.ndim or denoise.detach().item() != 0:
        raise ValueError("frozen no-denoise training loss contract")
    coarse, _, _, dense = ret[:4]
    if on_call is not None:
        on_call("candidate_loss")
    candidate = reconstruction_loss(coarse, dense, target, tile)
    if on_call is not None:
        on_call("autograd_grad")
    original_grads = torch.autograd.grad(original, parameters, retain_graph=True)
    if on_call is not None:
        on_call("autograd_grad")
    candidate_grads = torch.autograd.grad(candidate, parameters)
    details = {}
    for name, old, new in zip(names, original_grads, candidate_grads):
        if not (torch.isfinite(old).all() and torch.isfinite(new).all()):
            raise ValueError(f"nonfinite gradient for {name}")
        delta = new.detach().double() - old.detach().double()
        magnitude = torch.linalg.vector_norm(old.detach().double()).item()
        details[name] = {"max_abs": delta.abs().max().item(),
                         "relative_l2": torch.linalg.vector_norm(delta).item() / magnitude if magnitude else None}
    old_loss, new_loss = original.item(), candidate.item()
    error = abs(new_loss - old_loss)
    relative = error / abs(old_loss) if old_loss else None
    return {"old": old_loss, "candidate": new_loss, "absolute": error, "relative": relative,
            "gradients": details,
            "pass": error <= 2e-5 and (relative is None or relative <= 1e-4)
            and all(g["max_abs"] <= 1e-4 and (g["relative_l2"] is None or g["relative_l2"] <= 1e-3)
                    for g in details.values())}
