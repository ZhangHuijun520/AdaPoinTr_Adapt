"""The original P0 gradient gate with the two frozen Ada encoder names added."""

ADA_UNUSED_ENCODER_NORM = ("base_model.encoder.norm.weight", "base_model.encoder.norm.bias")


def gradient_parameters(arm, model, torch):
    named = dict(model.named_parameters())
    allowed_missing = set()
    if arm == "Ada8-DN":
        allowed_missing.update(id(p) for p in model.base_model.query_ranking.parameters())
        norm = model.base_model.encoder.norm
        if not isinstance(norm, torch.nn.LayerNorm) or any(
            named.get(name) is not getattr(norm, name.rsplit(".", 1)[-1])
            for name in ADA_UNUSED_ENCODER_NORM
        ):
            raise ValueError("frozen Ada encoder norm parameter identity mismatch")
        allowed_missing.update(id(named[name]) for name in ADA_UNUSED_ENCODER_NORM)
    for name, parameter in named.items():
        gradient = parameter.grad
        if gradient is None:
            if id(parameter) not in allowed_missing:
                raise ValueError(f"unexpected missing gradient: {name}")
        elif not torch.isfinite(gradient).all().item():
            raise ValueError(f"nonfinite gradient: {name}")
    return list(named.values())
