"""Frozen upstream models with a shared 8K interface and loss binding."""

from dataclasses import dataclass
import importlib
import io
from pathlib import Path
import sys

from easydict import EasyDict
import numpy as np
import torch
import yaml

HERE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Output:
    coarse: torch.Tensor
    dense: torch.Tensor
    children: int
    raw: tuple

    def parent_index(self):
        return torch.arange(self.coarse.shape[1], device=self.coarse.device).repeat_interleave(self.children)


def pcn_alpha(completed):
    if not 0 <= completed < 3900:
        raise ValueError("update outside PCN8 schedule")
    if completed < 390:
        return .01
    if completed < 780:
        return .1
    if completed < 1950:
        return .5
    return 1.


def construct(arm, *, default=False):
    if arm == "PCN8":
        from pcn_port import PCN
        return PCN(num_dense=16384 if default else 8192)
    if arm != "Ada8-DN":
        raise ValueError(f"Unknown core arm: {arm}")
    src = HERE/"ada_source"
    sys.path.insert(0,str(src))
    try:
        frozen = importlib.import_module("models.AdaPoinTr")
        if Path(frozen.__file__).resolve() != src/"models/AdaPoinTr.py":
            raise RuntimeError("Ada resolved outside frozen source directory")
        with (src/"cfgs/PCN_models/AdaPoinTr.yaml").open(encoding="utf-8") as f:
            cfg = EasyDict(yaml.safe_load(f)["model"])
        if not default:
            cfg.num_query, cfg.num_points = 256,8192
        return frozen.build_model_from_cfg(cfg)
    finally:
        sys.path.remove(str(src))


def normalize_output(arm, raw, training):
    if arm=="PCN8":
        q,p = raw
        children = 16
    elif arm=="Ada8-DN":
        q,p = (raw[0],raw[3]) if training else raw
        children = 32
        if training and (raw[1].shape[1:]!=(64,3) or raw[2].shape[1:]!=(2048,3)):
            raise ValueError("unexpected Ada auxiliary branch")
    else:
        raise ValueError(f"Unknown core arm: {arm}")
    parents = 8192//children
    if q.shape!=(q.shape[0],parents,3) or p.shape!=(q.shape[0],8192,3):
        raise ValueError("output cardinality mismatch")
    return Output(q,p,children,raw)


def loss(arm, model, output, target, completed, distance):
    if target.shape!=output.dense.shape:
        raise ValueError("invalid training target")
    if arm=="PCN8":
        alpha = pcn_alpha(completed)
        coarse,dense = distance(output.coarse,target),distance(output.dense,target)
        return coarse+alpha*dense,dict(coarse=coarse,dense=dense,alpha=alpha)
    if arm!="Ada8-DN" or not model.training or len(output.raw)!=4 or model.loss_func is not distance:
        raise ValueError("Ada loss requires the bound Native CD in training mode")
    auxiliary,reconstruction = model.get_loss(output.raw,target)
    return auxiliary+reconstruction,dict(auxiliary=auxiliary,reconstruction=reconstruction)


def prediction_data(case_id, inputs):
    """The caller provides a D-only allowlist of independent, input-only files."""
    if case_id not in inputs:
        raise PermissionError(f"case outside prediction allowlist: {case_id}")
    raw = Path(inputs[case_id]).read_bytes()
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        if set(z.files)!={"D8"}:
            raise PermissionError("prediction payload must contain only D8")
        d = z["D8"]
    if d.shape!=(8192,3) or d.dtype!=np.float32 or not np.isfinite(d).all():
        raise ValueError("bad D8 input")
    return torch.from_numpy(d.copy()).unsqueeze(0)


def training_data(case_id, inputs):
    """Load a paired payload from the current fold's training allowlist."""
    if case_id not in inputs:
        raise PermissionError(f"case outside training allowlist: {case_id}")
    with np.load(io.BytesIO(Path(inputs[case_id]).read_bytes()),allow_pickle=False) as z:
        if set(z.files)!={"D8","G8"}:
            raise ValueError("paired D8/G8 training payload required")
        arrays = (z["D8"],z["G8"])
    if any(a.shape!=(8192,3) or a.dtype!=np.float32 or not np.isfinite(a).all() for a in arrays):
        raise ValueError("bad paired training payload")
    return tuple(torch.from_numpy(a.copy()).unsqueeze(0) for a in arrays)


def predict(arm, model, case_id, inputs):
    if model.training:
        raise ValueError("prediction requires eval mode")
    with torch.no_grad():
        return normalize_output(arm,model(prediction_data(case_id,inputs)),False)
