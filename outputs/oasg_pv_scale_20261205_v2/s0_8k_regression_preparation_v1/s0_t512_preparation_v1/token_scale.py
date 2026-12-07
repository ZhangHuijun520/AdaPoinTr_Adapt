"""Isolated, inference-only resize of the frozen OASG and LQI paths."""
import hashlib
import inspect
import textwrap
from pathlib import Path
from types import MethodType


SOURCE = {
    "head": "ee92fbca3ee04bfde3c2921526bef640ca6151354acfa64029beb84b6c7b5d93",
    "lqi": "92a52949ec037edd13bac7bfae7395bfafad84c5ffc204e1d178ea1f68507ea8",
}


def rewrite(obj, source_key, substitutions):
    fn = obj.forward.__func__
    path = Path(fn.__code__.co_filename)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE[source_key]:
        raise ValueError("unexpected frozen length-adaptation source")
    source = textwrap.dedent(inspect.getsource(fn))
    for old, new in substitutions:
        if source.count(old) != 1:
            raise ValueError(f"expected exactly one length site: {old}")
        source = source.replace(old, new, 1)
    namespace = dict(fn.__globals__)
    exec(compile(source, str(path), "exec"), namespace)
    forward = namespace[fn.__name__]
    forward._s0_scaled_source = source
    obj.forward = MethodType(forward, obj)


def scale_eval_512(model):
    """Retain checkpoint shape and parent-major 32 children per query."""
    base = model.base_model
    if (any(m.training for m in model.modules()) or model.num_query != 256 or model.num_points != 8192
            or model.factor != 32 or base.num_query != 256 or base.center_num != [512, 256]
            or base.query_selection != "learned_only" or base.use_denoise or len(base.decoder.blocks) != 8):
        raise ValueError("frozen 8K eval geometry required")
    rewrite(base.coarse_pred, "head", (
        ("batch = coordinates.shape[0]", "batch = coordinates.shape[0]\n    if self.training: raise ValueError('eval-only resize')"),
        ("(batch, 256, 3)", "(batch, 512, 3)"),
        ("(batch, 256, 384)", "(batch, 512, 384)"),
        ("expand(-1, 256, -1)", "expand(-1, 512, -1)"),
        ("256-token", "512-token"),
        ("super().forward(features)", "super(ObservationAnchoredHead, self).forward(features)"),
    ))
    rewrite(base.decoder, "lqi", (("tensor_input(t, 256, width)", "tensor_input(t, 512, width)"),))
    for block in base.decoder.blocks:
        rewrite(block, "lqi", (
            ("reshape(memory_tokens.shape[0], 512, 384)", "reshape(memory_tokens.shape[0], 1024, 384)"),
            ("(x.shape[0], 512, 384)", "(x.shape[0], 1024, 384)"),
        ))
    base.center_num = [1024, 512]
    base.num_query = model.num_query = 512
    model.num_points = 16384
