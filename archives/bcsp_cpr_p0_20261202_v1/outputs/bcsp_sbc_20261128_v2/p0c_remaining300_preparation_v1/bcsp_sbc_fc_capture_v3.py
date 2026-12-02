"""SBC native FC boundary. No model construction or external file access."""
import hashlib
import pickle
import random

import numpy as np
import torch

FC_SHAPES = {"decode_head.layer.fc1.weight": (512, 768),
             "decode_head.layer.fc1.bias": (512,),
             "decode_head.layer.fc2.weight": (96, 512),
             "decode_head.layer.fc2.bias": (96,)}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(t):
    return hashlib.sha256(t.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def fingerprint(model):
    rng = [random.getstate(), np.random.get_state(), torch.get_rng_state().numpy()]
    if torch.cuda.is_initialized():
        rng.extend(t.cpu().numpy() for t in torch.cuda.get_rng_state_all())
    return {"state": {k: digest(v) for k, v in model.state_dict().items()},
            "buffers": {k: digest(v) for k, v in model.named_buffers()},
            "modes": {k: v.training for k, v in model.named_modules()},
            "requires_grad": {k: v.requires_grad for k, v in model.named_parameters()},
            "rng": hashlib.sha256(pickle.dumps(rng, protocol=4)).hexdigest()}


def check_fc(model):
    require(model.decoder_type == "fc" and model.num_query == 256 and model.factor == 32,
            "wrong native FC model")
    got = {k: tuple(v.shape) for k, v in model.named_parameters() if k.startswith("decode_head.")}
    require(got == FC_SHAPES, "FC parameter boundary mismatch")
    require(sum(p.numel() for p in model.decode_head.parameters()) == 442976,
            "FC parameter count mismatch")
    require(not list(model.decode_head.named_buffers()), "unexpected FC buffers")
    require(all(not m.training for m in model.modules()), "whole model must remain eval")
    require(all(p.dtype == torch.float32 for p in model.parameters()), "FP32 only")
    require(all(not isinstance(m, torch.nn.Dropout) or m.p == 0
                for m in model.decode_head.modules()), "FC stochastic dropout")


def replay_fc(model, feature, coarse):
    check_fc(model)
    require(not torch.is_autocast_enabled() and not torch.is_autocast_cpu_enabled(),
            "AMP/autocast forbidden")
    if feature.is_cuda:
        require(not torch.backends.cuda.matmul.allow_tf32 and not torch.backends.cudnn.allow_tf32,
                "TF32 forbidden")
    require(feature.shape == (coarse.shape[0], 256, 384)
            and coarse.shape == (feature.shape[0], 256, 3), "FC cached shape mismatch")
    for t in (feature, coarse):
        require(t.dtype == torch.float32 and t.is_contiguous() and not t.requires_grad
                and not torch.is_inference(t) and bool(torch.isfinite(t).all()),
                "invalid frozen FC input")
    require(feature.device == coarse.device == next(model.decode_head.parameters()).device,
            "FC input device mismatch")
    relative = model.decode_head(feature)
    require(relative.shape == (feature.shape[0], 256, 32, 3)
            and relative.dtype == torch.float32, "FC relative layout/dtype changed")
    return (relative + coarse.unsqueeze(-2)).reshape(feature.shape[0], 8192, 3).contiguous()


def capture_native(model, partial, provenance, *, verify_replay=True):
    """One native eval/no-grad call; capture actual reduce_map->decode_head consumer.

    Artificial CPU fixtures verify this observer here. Real prefix compatibility is
    a separate GPU admission, never implied by successful CPU tests.
    """
    require(type(verify_replay) is bool, "explicit replay policy required")
    check_fc(model)
    require(not any(p.requires_grad for p in model.parameters()), "freeze donor before capture")
    require(partial.ndim == 3 and partial.shape[0] == 1 and partial.shape[1:] == (8192, 3)
            and partial.dtype == torch.float32 and partial.is_contiguous()
            and bool(torch.isfinite(partial).all()), "invalid native partial")
    required = {"case_id", "source_id", "partial_sha256", "donor_sha256", "source_sha256",
                "center", "scale"}
    require(set(provenance) == required, "incomplete cache provenance")
    require(digest(partial[0]) == provenance["partial_sha256"], "partial row identity mismatch")
    require(len(provenance["center"]) == 3
            and all(np.isfinite(provenance["center"])) and np.isfinite(provenance["scale"])
            and provenance["scale"] > 0, "invalid D-only transform")
    for k in ("partial_sha256", "donor_sha256", "source_sha256"):
        require(isinstance(provenance[k], str) and len(provenance[k]) == 64
                and all(c in "0123456789abcdef" for c in provenance[k]), "invalid identity hash")
    before = fingerprint(model)
    trace, cache, hooks = [], {}, []
    def coarse_hook(module, args, output):
        require(isinstance(output, tuple) and len(output) == 4 and output[2] == 0,
                "unexpected native base_model return")
        cache["Q_object"] = output[1]
        cache["Q"] = output[1].detach().clone().contiguous()
        trace.append("coarse")
    def reduced_hook(module, args, output):
        cache["H_object"] = output
        cache["H"] = output.detach().clone().contiguous()
        trace.append("reduce_map")
    def fc_pre(module, args):
        require(len(args) == 1 and args[0] is cache["H_object"], "FC did not consume captured H")
        require(digest(args[0]) == digest(cache["H"]), "H mutated before FC")
        trace.append("FC_input")
    def fc_post(module, args, output):
        require(digest(args[0]) == digest(cache["H"]), "FC mutated H")
        cache["relative"] = output.detach().clone()
        trace.append("FC_output")
    try:
        hooks.append(model.base_model.register_forward_hook(coarse_hook))
        hooks.append(model.reduce_map.register_forward_hook(reduced_hook))
        hooks.append(model.decode_head.register_forward_pre_hook(fc_pre))
        hooks.append(model.decode_head.register_forward_hook(fc_post))
        with torch.no_grad():
            output = model(partial)
        require(isinstance(output, tuple) and len(output) == 2, "native eval return mismatch")
        q, p = output
        require(trace == ["coarse", "reduce_map", "FC_input", "FC_output"], "native hook order changed")
        require(q is cache["Q_object"] and torch.equal(q, cache["Q"]), "native Q identity changed")
        expected = (cache["relative"] + q.unsqueeze(-2)).reshape(1, 8192, 3)
        require(torch.equal(p, expected), "native parent-major reconstruction mismatch")
        # Native identity hooks must not observe the separate cache replay.
        for hook in hooks:
            hook.remove()
        hooks.clear()
        if verify_replay:
            with torch.no_grad():
                replay = replay_fc(model, cache["H"], cache["Q"])
            require(torch.equal(p, replay), "native FC replay not byte-equal")
        require(fingerprint(model) == before, "native capture changed donor state/RNG")
        result = {"H": cache["H"], "Q": cache["Q"], "P0": p.detach().clone().contiguous(),
                  "parent_id": torch.arange(256).repeat_interleave(32),
                  "provenance": dict(provenance), "trace": trace}
        result["hashes"] = {k: digest(result[k]) for k in ("H", "Q", "P0", "parent_id")}
        return result
    finally:
        for hook in hooks:
            hook.remove()


def merge_fc_state(donor, trained):
    require(set(donor) == set(trained), "full state keys changed")
    require({k: tuple(donor[k].shape) for k in FC_SHAPES} == FC_SHAPES,
            "donor FC shape mismatch")
    for k in donor:
        require(donor[k].shape == trained[k].shape and donor[k].dtype == trained[k].dtype,
                "state shape/dtype changed")
        require(bool(torch.isfinite(trained[k]).all()), "nonfinite trained state")
        if k not in FC_SHAPES:
            require(digest(donor[k]) == digest(trained[k]), "non-FC state changed: " + k)
    return {k: (trained[k] if k in FC_SHAPES else donor[k]).detach().clone()
            for k in donor}
