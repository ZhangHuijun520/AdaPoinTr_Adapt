"""Shared SAP PLY transform, with a hash-pinned adapter applied only in memory."""

import hashlib
import types

import numpy as np


OPTIM_SHA256 = "1fb6c986d555b795e4c35b37072fb30cc70b98ba697aafb4e4ef0107fd5e53b2"
ORIGINAL = ("            center = vertices.mean(0)\n"
            "            scale = np.max(np.max(np.abs(vertices - center), axis=0))\n")
SHARED = ("            center = _g1q_center.copy()\n"
          "            scale = _g1q_scale\n")


def normalize(xyz, center, scale):
    normalized = np.asarray(xyz, dtype=np.float32).copy()
    normalized -= np.asarray(center, dtype=np.float32)
    normalized /= np.float32(scale)
    normalized *= .9
    if not np.isfinite(normalized).all() or np.abs(normalized).max() >= .9:
        raise ValueError("fixture exceeds the bound physical domain")
    return normalized


def world_from_export_grid(unit_vertices, center, scale):
    return (np.asarray(unit_vertices, dtype=np.float64) * 2 - 1) * (scale / .9) + center


def source_code(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != OPTIM_SHA256:
        raise ValueError("SAP optim.py differs")
    source = raw.decode("utf-8").replace("\r\n", "\n")
    if source.count(ORIGINAL) != 1:
        raise ValueError("SAP PLY normalization site differs")
    return compile(source.replace(ORIGINAL, SHARED, 1), str(path), "exec")


def load_optimizer(path, center, scale):
    optimizer = types.ModuleType("g1q_sap_optim")
    optimizer.__file__ = str(path)
    optimizer._g1q_center = np.asarray(center, dtype=np.float32)
    optimizer._g1q_scale = np.float32(scale)
    exec(source_code(path), optimizer.__dict__)
    return optimizer
