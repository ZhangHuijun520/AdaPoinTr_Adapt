"""Audit the original D2 A execution closure without making any model or CUDA call."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path("/home/jovyan/adapointr_work/PoinTr")
OLD = ROOT / "third_party/bcsp_oasg_seed2_ba_d_native_20261125_v1/OASG_seed2_BA_D_native_execution_request_v1.json"
OLD_SHA = "53a194dea2be360f457fd8ed4254aae453ecbd39fa133cddb0c4d2ce481b53b3"
STAGE = Path("/tmp/pv_scale_s0_8k_nv0dr7_v1")
OUT = Path("/home/jovyan/pv_scale_s0_8k_v1")


def sha(path):
    with path.open("rb") as src:
        h = hashlib.sha256()
        for block in iter(lambda: src.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def exact(row):
    p = Path(row["path"])
    if p.resolve() != p or not p.is_file() or p.stat().st_size != row["bytes"] or sha(p) != row["sha256"]:
        raise ValueError("historical binding changed: " + str(p))
    return p


def verify_assets(old, inputs):
    assets = [old[key] for key in ("worker", "p2_support", "parent_scope", "static_config", "initialization")]
    assets += old["dependencies"] + old["provider"] + list(old["implementation"].values())
    assets += [old["checkpoints"]["A"], old["training_receipts"]["A"]]
    scope = json.loads(Path(old["parent_scope"]["path"]).read_bytes())["bindings"]
    root = Path(old["model_root"])
    assets += [dict(x, path=str(root / x["relative_target"])) for x in scope["candidate"]]
    assets += [dict(x, path=str(root / x["relative_path"])) for x in scope["isolated_model_project_sources"]]
    assets += [dict(scope["base_config"], path=str(root / "base_model.yaml"))]
    for row in assets + inputs:
        exact(row)
    return len({x["path"] for x in assets})


def backend(old):
    import importlib.util
    sys.path[:0] = [str(Path(old["provider"][0]["path"]).parent.parent), old["site_packages"]]
    import numpy
    import torch
    import timm
    import mamba_ssm
    import selective_scan_cuda
    import causal_conv1d
    import causal_conv1d_cuda
    import pointnet2_ops._ext as pointnet
    path = Path(old["model_root"]) / "extensions/chamfer_dist/__init__.py"
    spec = importlib.util.spec_from_file_location("s0_original_chamfer", path)
    chamfer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(chamfer)
    if chamfer.chamfer is not None or importlib.util.find_spec("chamfer") is not None or torch.cuda.is_initialized():
        raise ValueError("expected no compiled Chamfer and no CUDA initialization")
    if Path(pointnet.__file__).resolve() != Path(old["provider"][2]["path"]):
        raise ValueError("PointNet2 resolved wrong provider")
    native = [selective_scan_cuda, causal_conv1d_cuda, pointnet]
    pins = {x["path"]: x["sha256"] for x in old["provider"] + old["dependencies"]}
    if any(str(Path(x.__file__).resolve()) not in pins for x in native):
        raise ValueError("native binary path differs")
    versions = [torch.__version__, numpy.__version__, timm.__version__, torch.version.cuda]
    if versions != [old["identity"][k] for k in ("torch_version", "numpy_version", "timm_version", "torch_cuda_version")]:
        raise ValueError("historical stack version changed")
    python = Path(sys.executable).resolve()
    return dict(versions=versions, mamba_version=mamba_ssm.__version__,
                causal_conv1d_version=causal_conv1d.__version__,
                native={Path(x.__file__).name: str(Path(x.__file__).resolve()) for x in native},
                chamfer_backend="torch.cdist (compiled chamfer absent)",
                original_chamfer_source_sha256=sha(path), python=str(python),
                python_sha256=sha(python), cuda_initialized=False)


def ready():
    assert not os.path.lexists(STAGE) and not os.path.lexists(OUT)
    return {str(p): dict(dev=p.stat().st_dev, free_bytes=shutil.disk_usage(p).free)
            for p in (STAGE.parent, OUT.parent)}
