"""One official SAP level or an independent CPU mesh scoring process."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from g1q_transform_v1 import load_optimizer, normalize

ROOT = Path("/home/jovyan/pv_scale_sap")
SRC = ROOT / "shape_as_points"
SITE = ROOT / "ipdb_toml_v1/site"
LEVELS = ((32, ".002"), (64, ".0014"), (128, ".00098"))
LAST_EPOCH = 1000


def save(path, record):
    with path.open("x", encoding="utf-8") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")


def optimize(args):
    sys.path[:0] = [str(SITE), str(SRC)]
    import torch
    from plyfile import PlyData
    from src import optimization

    if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
        raise RuntimeError("exactly one CUDA device must be visible")
    vertices = PlyData.read(str(args.input))["vertex"]
    xyz = np.stack([vertices[k] for k in "xyz"], axis=1)
    if (len(vertices) != args.count or len(np.unique(xyz, axis=0)) != args.count
            or any(np.count_nonzero(vertices[k]) for k in ("nx", "ny", "nz"))):
        raise ValueError("unexpected PLY rows or supplied normals")
    expected = normalize(xyz, np.zeros(3), args.scale)
    normalized_sha = hashlib.sha256(expected.tobytes()).hexdigest()
    if normalized_sha != args.expected_sha:
        raise ValueError("normalized rows differ from the frozen CPU replay")
    optim = load_optimizer(SRC / "optim.py", np.zeros(3), args.scale)
    real_loss = optimization.chamfer_distance
    real_step = optimization.Trainer.train_step
    real_resample = optimization.Trainer.point_resampling
    real_export = optimization.Trainer.save_mesh_pointclouds
    target_id = None
    consumed = 0
    losses, source_points, resample_after, snapshots = [], [], [], []

    def audited_loss(pred, target, *a, **kw):
        nonlocal target_id, consumed
        if (tuple(target.shape) != (1, args.count, 3) or target.dtype != torch.float32
                or not target.is_cuda or not pred.is_cuda or pred.shape[1] == 0):
            raise ValueError("Chamfer target/mesh contract changed")
        key = (target.data_ptr(), target._version)
        if target_id is None:
            np.testing.assert_array_equal(target.detach().cpu().numpy()[0], expected)
            target_id = key
        elif key != target_id:
            raise ValueError("Chamfer target storage or version changed")
        consumed += 1
        return real_loss(pred, target, *a, **kw)

    def audited_step(self, data, inputs, model, it):
        if it != len(losses) or model is not None:
            raise ValueError("unexpected update order or learned model")
        cfg = self.cfg
        train = cfg["train"]
        if (train["subsample_vertex"] or train["resample_every"] != 200
                or cfg["data"]["zero_level"] != 0 or cfg["model"]["grid_res"] != args.res):
            raise ValueError("step config differs")
        before = consumed
        loss, details = real_step(self, data, inputs, model, it)
        if consumed != before + 1 or not np.isfinite(loss):
            raise ValueError("expected one finite full-target loss per update")
        losses.append(float(loss))
        source_points.append(int(inputs.shape[1]))
        return loss, details

    def audited_resample(self, inputs):
        resample_after.append(len(losses) - 1)
        return real_resample(self, inputs)

    def audited_export(self, inputs, epoch, center, scale):
        np.testing.assert_array_equal(center, np.zeros(3, dtype=np.float32))
        np.testing.assert_allclose(scale, [args.scale / .9], rtol=2e-7, atol=0)
        snapshots.append(epoch)
        return real_export(self, inputs, epoch, center, scale)

    optimization.chamfer_distance = audited_loss
    optimization.Trainer.train_step = audited_step
    optimization.Trainer.point_resampling = audited_resample
    optimization.Trainer.save_mesh_pointclouds = audited_export
    lr = dict(LEVELS)[args.res]
    sys.argv = [str(SRC / "optim.py"), "configs/optim_based/teaser.yaml", "--seed", "1457",
                "--model:grid_res", str(args.res), "--model:psr_sigma", "2",
                "--train:total_epochs", str(LAST_EPOCH), "--train:save_every", str(LAST_EPOCH),
                "--train:checkpoint_every", str(LAST_EPOCH + 1),
                "--train:lr_pcl", lr, "--train:exp_mesh", "true", "--train:exp_pcl", "false",
                "--train:resample_every", "200", "--data:num_points", "20000",
                "--train:input_mesh", str(args.previous) if args.previous else "None",
                "--train:out_dir", str(args.out), "--data:object_id", "0",
                "--data:data_path", str(args.input)]
    optim.main()
    if consumed != LAST_EPOCH + 1 or snapshots != [0, LAST_EPOCH] or resample_after != [200, 400, 600, 800]:
        raise RuntimeError("incomplete loss, export or resampling ledger")
    mesh = args.out / f"vis/mesh/{LAST_EPOCH:04d}.ply"
    raw = mesh.read_bytes()
    if not raw.startswith(b"ply\n") or b"end_header\n" not in raw[:4096]:
        raise ValueError("missing final PLY")
    save(args.out / "ledger.json", {"normalized_xyz_sha256": normalized_sha,
         "target_rows": args.count, "full_target_losses": consumed, "losses": losses,
         "source_rows": source_points, "resample_after_epoch": resample_after,
         "exports_at_epoch": snapshots, "mesh_sha256": hashlib.sha256(raw).hexdigest(),
         "peak_torch_cuda_allocated_bytes": torch.cuda.max_memory_allocated(),
         "peak_torch_cuda_reserved_bytes": torch.cuda.max_memory_reserved()})


def score_mesh(args):
    sys.path.insert(0, str(SITE))
    import open3d as o3d
    from g1q_geometry_v1 import grid, score
    from g1q_mesh_v1 import InvalidMesh, occupancy

    shape, _, _, axes, origin = grid(args.name)
    mesh = o3d.io.read_triangle_mesh(str(args.mesh), enable_post_processing=False)
    try:
        mask, evidence = occupancy(mesh, shape, axes, origin, o3d)
    except InvalidMesh as exc:
        save(args.out / "geometry.json", {"status": "INVALID_MESH", "reason": str(exc),
                                          "evidence": exc.evidence})
        return
    with (args.out / "occupancy.npy").open("xb") as fd:
        np.save(fd, mask, allow_pickle=False)
    result = score(args.name, mask)
    save(args.out / "geometry.json", {"status": "PASS" if result["pass"] else "GEOMETRY_FAIL",
         "mesh_mm_sha256": hashlib.sha256(args.mesh.read_bytes()).hexdigest(), "mesh_evidence": evidence,
         "occupancy_sha256": hashlib.sha256(mask.tobytes()).hexdigest(), "metrics": result})


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="mode", required=True)
    cuda = commands.add_parser("optimize")
    cuda.add_argument("--input", type=Path, required=True)
    cuda.add_argument("--count", type=int, required=True)
    cuda.add_argument("--scale", type=float, required=True)
    cuda.add_argument("--expected-sha", required=True)
    cuda.add_argument("--res", type=int, required=True, choices=[r for r, _ in LEVELS])
    cuda.add_argument("--previous", type=Path)
    cpu = commands.add_parser("score")
    cpu.add_argument("--name", required=True)
    cpu.add_argument("--mesh", type=Path, required=True)
    for command in (cuda, cpu):
        command.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "optimize":
        optimize(args)
    else:
        score_mesh(args)


if __name__ == "__main__":
    main()
