"""An isolated, one-forward observer for a caller-supplied frozen D2 A model."""
from contextlib import ExitStack
import hashlib
from pathlib import Path
from unittest.mock import patch

import torch


CHECKPOINT_SHA256 = "90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048"


def load_final_state(model, path):
    with Path(path).open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
        if digest.hexdigest() != CHECKPOINT_SHA256:
            raise ValueError("D2 A checkpoint hash")
        stream.seek(0)
        saved = torch.load(stream, map_location="cpu", weights_only=True)
    if (saved.get("scq_prime_run_identity") != dict(variant="A", fold="D", seed=2026112102)
            or saved.get("epoch") != 99 or saved.get("updates") != 3900
            or saved.get("stage") != "BCSP_INPUT_DENSITY_V1"):
        raise ValueError("D2 A checkpoint identity")
    model.load_state_dict(saved["base_model"], strict=True)
    return model


def observe_8k(model, xyz):
    if (any(module.training for module in model.modules())
            or tuple(xyz.shape) != (1, 8192, 3) or xyz.dtype != torch.float32
            or not torch.isfinite(xyz).all()):
        raise ValueError("one finite FP32 8K eval input required")
    base = model.base_model
    decoder = base.decoder
    # This is the provider reference used by the frozen DGCNN fps_downsample.
    provider = base.grouper.fps_downsample.__globals__["pointnet2_utils"]
    old_fps = provider.furthest_point_sample
    snapshots, fps = {}, []

    def once(key, *values):
        if key in snapshots:
            raise ValueError(f"duplicate observer call: {key}")
        snapshots[key] = tuple(v.detach().cpu().clone() for v in values)

    def fps_probe(points, count, *args, **kwargs):
        idx = old_fps(points, count, *args, **kwargs)
        fps.append((int(count), tuple(points.shape), idx.detach().cpu().clone()))
        return idx

    def anchors(_module, args, result):
        once("oasg", args[1], args[2], *result)

    def lqi_inputs(_module, args):
        once("lqi_indices", *args[6:11])

    def fc(_module, args, result):
        once("fc", args[0], result)

    with ExitStack() as stack, torch.inference_mode():
        stack.enter_context(patch.object(provider, "furthest_point_sample", fps_probe))
        stack.callback(base.coarse_pred.register_forward_hook(anchors).remove)
        stack.callback(decoder.blocks[0].register_forward_pre_hook(lqi_inputs).remove)
        stack.callback(decoder.register_forward_hook(lambda _m, _a, o: once("decoder", o)).remove)
        stack.callback(model.decode_head.register_forward_hook(fc).remove)
        coarse, dense = model(xyz)
        once("points", coarse, dense)

    if len(fps) < 2 or [(n, shape) for n, shape, _ in fps[:2]] != [
        (512, (1, 8192, 3)), (256, (1, 512, 3))
    ]:
        raise ValueError("missing two genuine DGCNN FPS calls")
    if len(fps) > 3 or (len(fps) == 3 and fps[2][:2] != (128, (1, 8192, 3))):
        raise ValueError("unexpected additional FPS call")
    for count, shape, indices in fps:
        if tuple(indices.shape) != (1, count) or not ((0 <= indices) & (indices < shape[1])).all():
            raise ValueError("invalid FPS indices")
    indices512, indices256 = fps[0][2].long(), fps[1][2].long()
    original = indices512.gather(1, indices256)
    anchor_rows = xyz.detach().cpu().gather(1, original[..., None].expand(-1, -1, 3))
    memory, anchors, queries, delta = snapshots["oasg"]
    coarse, dense = snapshots["points"]
    q_order, q_inverse, m_order, self_neighbours, cross_neighbours = snapshots["lqi_indices"]
    _, relative = snapshots["fc"]
    canonical = torch.arange(256).unsqueeze(0)
    if (tuple(memory.shape) != (1, 256, 384) or tuple(relative.shape) != (1, 256, 32, 3)
            or tuple(snapshots["decoder"][0].shape) != (1, 256, 384)
            or any(tuple(v.shape) != (1, 256, 8) or not ((0 <= v) & (v < 256)).all()
                   for v in (self_neighbours, cross_neighbours))
            or not torch.equal(anchor_rows, anchors) or not torch.equal(anchors + delta, queries)
            or not torch.equal(coarse, queries)
            or not torch.equal(q_order.gather(1, q_inverse), canonical)
            or not torch.equal(m_order.sort(dim=1).values, canonical)
            or not torch.equal((relative + coarse[:, :, None, :]).reshape(1, 8192, 3), dense)):
        raise ValueError("8K native coordinate, ordering or child-slot identity")
    if not all(torch.isfinite(value).all() for tensors in snapshots.values() for value in tensors):
        raise ValueError("nonfinite intermediate tensor")
    return dict(fps512=indices512, fps256=indices256, fps256_input_rows=original,
                memory=memory, anchors=anchors, coarse=coarse, delta=delta,
                query_order=q_order, inverse_query_order=q_inverse, memory_order=m_order,
                self_knn=self_neighbours, cross_knn=cross_neighbours,
                decoder=snapshots["decoder"][0], fc_input=snapshots["fc"][0], relative=relative, dense=dense)


def compare_saved_geometry(observed, saved):
    """Compare only the geometric fields actually present in the Native archive."""
    values = {"S": "anchors", "delta": "delta", "coarse": "coarse", "prediction": "dense"}
    errors = {}
    for key, node in values.items():
        actual = observed[node][0].numpy()
        reference = saved[key]
        if actual.shape != reference.shape:
            raise ValueError(f"historical {key} changed shape")
        errors[key] = float(abs(actual - reference).max())
    return {"max_abs_normalized": errors, "passed_coordinates": max(errors.values()) <= 1e-5}
