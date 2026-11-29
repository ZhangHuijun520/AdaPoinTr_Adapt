"""Minimal FC-only step adapter, not a launcher or authorized training entry."""
import math
import torch


class FCOnlyAdapter:
    def __init__(self, model, boundary):
        boundary.check_fc(model)
        self.model, self.boundary = model, boundary
        for name, p in model.named_parameters():
            p.requires_grad_(name in boundary.FC_SHAPES)
            p.grad = None
        self.initial = boundary.fingerprint(model)
        self.optimizer = torch.optim.AdamW(
            [p for n, p in model.named_parameters() if n in boundary.FC_SHAPES],
            lr=3e-5, betas=(.9, .999), eps=1e-8, weight_decay=.01)
        self.steps = 0
        self.validate()

    def validate(self):
        b, model = self.boundary, self.model
        b.check_fc(model)
        params = dict(model.named_parameters())
        b.require({n for n, p in params.items() if p.requires_grad} == set(b.FC_SHAPES),
                  "trainable names changed")
        groups = self.optimizer.param_groups
        b.require(len(groups) == 1 and len(groups[0]["params"]) == 4
                  and {id(p) for p in groups[0]["params"]} == {id(params[n]) for n in b.FC_SHAPES},
                  "optimizer parameter identities changed")
        g = groups[0]
        b.require(g["lr"] == 3e-5 and g["betas"] == (.9, .999) and g["eps"] == 1e-8
                  and g["weight_decay"] == .01, "optimizer contract changed")
        now = b.fingerprint(model)
        b.require(now["buffers"] == self.initial["buffers"], "buffer changed")
        b.require(now["rng"] == self.initial["rng"], "FC path changed RNG")
        b.require(all(now["state"][n] == v for n, v in self.initial["state"].items()
                      if n not in b.FC_SHAPES), "frozen upstream state changed")
        b.require(all(p.grad is None for n, p in params.items() if n not in b.FC_SHAPES),
                  "upstream gradient exists")

    def step(self, feature, coarse, loss_builder):
        """A caller must separately authorize real use; tests use artificial tensors."""
        self.validate()
        self.boundary.require(self.steps < 780, "780-step ceiling")
        self.optimizer.zero_grad(set_to_none=True)
        prediction = self.boundary.replay_fc(self.model, feature, coarse)
        terms = loss_builder(prediction)
        loss = terms["loss"]
        self.boundary.require(loss.ndim == 0 and loss.requires_grad and bool(torch.isfinite(loss)),
                              "invalid differentiable loss")
        loss.backward()
        params = [p for p in self.model.parameters() if p.requires_grad]
        self.boundary.require(all(p.grad is not None and bool(torch.isfinite(p.grad).all())
                                  for p in params), "missing/nonfinite FC gradient")
        norm = torch.nn.utils.clip_grad_norm_(params, 10., error_if_nonfinite=True)
        self.boundary.require(math.isfinite(float(norm)) and float(norm) > 0,
                              "zero/nonfinite total FC gradient")
        self.validate()
        self.optimizer.step()
        self.steps += 1
        self.validate()
        return {"step": self.steps, "loss": float(loss.detach()),
                "FC_gradient_norm_before_clip": float(norm), "clip_applied": float(norm) > 10.}
