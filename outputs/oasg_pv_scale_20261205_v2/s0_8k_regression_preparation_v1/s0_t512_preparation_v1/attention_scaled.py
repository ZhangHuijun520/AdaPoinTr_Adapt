"""Replace only the frozen full-Mamba global mixers for a resource comparison."""
import ast
import hashlib
import inspect
import textwrap
from types import MethodType

import torch
from torch import nn
from torch.nn.functional import scaled_dot_product_attention


class SDPA(nn.Module):
    def __init__(self, causal):
        super().__init__()
        self.causal = causal
        self.qkv = nn.Linear(384, 1152, bias=True)
        self.output = nn.Linear(384, 384, bias=True)

    def forward(self, x):
        batch, rows, width = x.shape
        if width != 384:
            raise ValueError("expected 384-channel mixer input")
        q, k, v = self.qkv(x).reshape(batch, rows, 3, 6, 64).permute(2, 0, 3, 1, 4).unbind(0)
        mixed = scaled_dot_product_attention(q, k, v, dropout_p=0., is_causal=self.causal)
        return self.output(mixed.transpose(1, 2).reshape(batch, rows, 384))


def bind_single_scan(obj, original, replacement):
    fn = obj.forward.__func__
    source = getattr(fn, "_s0_scaled_source", None)
    if source is None:
        source = textwrap.dedent(inspect.getsource(fn))
    if source.count(original) != 1:
        raise ValueError("frozen global calculation differs")
    namespace = dict(fn.__globals__)
    exec(compile(ast.parse(source.replace(original, replacement, 1)), fn.__code__.co_filename, "exec"), namespace)
    obj.forward = MethodType(namespace[fn.__name__], obj)


def common_digest(model):
    h = hashlib.sha256()
    for name, state in model.state_dict().items():
        sub = name.split(".")
        if (name.startswith("base_model.encoder.blocks.blocks.") and "attn" in sub
                or name.startswith("base_model.decoder.blocks.") and ({"self_ssm", "cond_ssm"} & set(sub))):
            continue
        h.update(name.encode()+b"\0")
        h.update(state.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def attention_arm(model):
    base = model.base_model
    encoder, decoder = base.encoder.blocks.blocks, base.decoder.blocks
    if (len(encoder),len(decoder)) != (6,8) or any(x.device.type!="cpu" for x in model.parameters()):
        raise ValueError("frozen 8K CPU constructor expected")
    shared = common_digest(model)
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(2026120502)
        for block in encoder:
            branch=block.attn
            bind_single_scan(branch,
                "reverse = self.mixer(sorted_x.flip(1).contiguous()).flip(1)\n"
                "    if forward.shape != x.shape or reverse.shape != x.shape:\n"
                "        raise ValueError('SSM output shape drift')\n"
                "    result = gather_tokens((forward + reverse) * 0.5, inverse)",
                "if forward.shape != x.shape:\n"
                "        raise ValueError('attention output shape drift')\n"
                "    result = gather_tokens(forward, inverse)")
            branch.mixer=SDPA(False)
        for block in decoder:
            bind_single_scan(block,
                "y = (self.self_ssm(u) + self.self_ssm(u.flip(1).contiguous()).flip(1)) * .5",
                "y = self.self_ssm(u)")
            block.self_ssm=SDPA(False)
            block.cond_ssm=SDPA(True)
    if common_digest(model)!=shared:
        raise RuntimeError("shared OASG/LQI/FC state changed")
    return shared


def mixers(model):
    base=model.base_model
    return tuple(b.attn.mixer for b in base.encoder.blocks.blocks) + tuple(
        m for b in base.decoder.blocks for m in (b.self_ssm,b.cond_ssm))
