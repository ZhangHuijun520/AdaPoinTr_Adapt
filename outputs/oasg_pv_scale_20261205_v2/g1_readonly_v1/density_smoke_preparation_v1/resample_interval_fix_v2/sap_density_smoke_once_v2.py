"""Measure the target rows the unmodified SAP point loss actually consumes."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path("/home/jovyan/pv_scale_sap")
SRC = ROOT/"shape_as_points"
STAGE = Path("/tmp/pv_scale_sap_nv0dr7_v1/g1_density_smoke_transport_v1")
OUT = ROOT/"g1_density_smoke_v2"
CONTROL = STAGE.parent/"g1_density_smoke_control_v2"
RESAMPLE_INTERVAL = 200
PYTHON = ROOT/"env/bin/python"
SITE = ROOT/"ipdb_toml_v1/site"
LIB = ROOT/"open3d_abi_v1/usr/lib/x86_64-linux-gnu"
COUNTS = [8192, 16384, 32768]
LIMITS = dict(per_arm_seconds=180, wall_seconds=600, disk_floor_bytes=8*2**30,
              output_bytes=128*2**20, min_free_gpu_mib=20480)


def identity(path):
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"expected regular file: {path}")
    raw = path.read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def save(path, record):
    with path.open("x", encoding="utf-8") as out:
        json.dump(record, out, indent=2, allow_nan=False)
        out.write("\n")


def inspect_rows(actual, expected, n, np):
    if actual.shape != (1,n,3) or actual.dtype != np.float32:
        raise ValueError("Chamfer target shape or dtype changed")
    coords = actual[0]
    unique = len(np.unique(coords,axis=0))
    if unique != n or not np.isfinite(coords).all() or not np.array_equal(coords,expected):
        raise ValueError("Chamfer target duplicates, missing rows or coordinate order changed")
    return dict(consumed_rows=n, unique_rows=unique, order_matches_input=True,
                effective_indices="0..{}".format(n-1), normalized_target_sha256=hashlib.sha256(coords.tobytes()).hexdigest())


def worker(n, data_path):
    sys.path[:0] = [str(SITE),str(SRC)]
    import numpy as np
    import torch
    from plyfile import PlyData
    from src import optimization
    import optim

    if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
        raise RuntimeError("frozen CUDA device unavailable")
    source = PlyData.read(str(data_path))["vertex"]
    if len(source) != n or any(np.count_nonzero(source[key]) for key in ("nx","ny","nz")):
        raise ValueError("unexpected synthetic input")
    xyz = np.stack([source[k] for k in ("x","y","z")],axis=1)
    if len(np.unique(xyz,axis=0)) != n:
        raise ValueError("synthetic input rows are duplicated")
    center = xyz.mean(0)
    expected = xyz.copy()
    expected -= center
    expected /= np.max(np.max(np.abs(expected),axis=0))
    expected *= .9
    real_chamfer = optimization.chamfer_distance
    real_step = optimization.Trainer.train_step
    consumption = []
    steps = []

    def observed_chamfer(predicted, target, *args, **kwargs):
        if consumption or not predicted.is_cuda or not target.is_cuda:
            raise ValueError("unexpected Chamfer call count or device")
        rec = inspect_rows(target.detach().cpu().numpy(),expected,n,np)
        if predicted.ndim != 3 or predicted.shape[1] == 0:
            raise ValueError("no mesh vertices reached Chamfer")
        rec["mesh_vertex_rows_in_loss"] = int(predicted.shape[1])
        consumption.append(rec)
        return real_chamfer(predicted,target,*args,**kwargs)

    def observed_step(self, data, inputs, model, it):
        if steps or it != 0 or model is not None:
            raise ValueError("unexpected optimizer updates")
        config = self.cfg["train"]
        if config["n_sup_point"] != 20000 or config["subsample_vertex"] or config["resample_every"] != RESAMPLE_INTERVAL:
            raise ValueError("loss or resampling configuration changed")
        value, details = real_step(self,data,inputs,model,it)
        if not np.isfinite(value):
            raise ValueError("nonfinite SAP objective")
        steps.append(float(value))
        return value, details

    def unexpected_resampling(*args, **kwargs):
        raise RuntimeError("point resampling entered in epoch-zero smoke")

    optimization.Trainer.point_resampling = unexpected_resampling
    optimization.chamfer_distance = observed_chamfer
    optimization.Trainer.train_step = observed_step
    sys.argv = [str(SRC/"optim.py"),"configs/optim_based/teaser.yaml","--seed","1457",
                "--data:data_path",str(data_path),"--data:num_points","2048",
                "--model:grid_res","32","--train:total_epochs","0","--train:resample_every",str(RESAMPLE_INTERVAL),
                "--train:exp_mesh","false","--train:exp_pcl","false",
                "--train:out_dir",str(OUT/f"n{n}"/"sap")]
    optim.main()
    if len(consumption)!=1 or len(steps)!=1:
        raise RuntimeError("one complete CUDA optimization step required")
    save(OUT/f"n{n}"/"result.json",dict(submitted_rows=n,imported_unique_rows=n,call_count=1,updates=1,
         source_initialization_rows=2048,supervision_config_n_sup_point=20000,target_normals="zero placeholders",
         source_resampling_occurrences=0,target_resampling_occurrences=0,resample_interval=RESAMPLE_INTERVAL,trained_neural_networks=0,loss=steps[0],**consumption[0]))


def run(req,digest):
    if (req["schema"]!="PV_SCALE_G1_SAP_DENSITY_SMOKE_V2" or req["counts"]!=COUNTS
            or req["output"]!=str(OUT) or req["stage"]!=str(STAGE) or req["control"]!=str(CONTROL)
            or req["resample_interval"] != RESAMPLE_INTERVAL or req["limits"]!=LIMITS or req["automatic_retry"] is not False
            or identity(Path(__file__))!=req["entry"]):
        raise ValueError("run scope differs")
    gpu,free = [x.strip() for x in subprocess.check_output(
        ["nvidia-smi","--query-gpu=uuid,memory.free","--format=csv,noheader,nounits"],
        text=True,timeout=20).strip().split(",")]
    if (platform.node()!=req["hostname"] or os.getuid()!=1000 or gpu!=req["gpu_uuid"]
            or int(free)<LIMITS["min_free_gpu_mib"] or STAGE.resolve()!=STAGE or ROOT.resolve()!=ROOT
            or CONTROL.resolve()!=CONTROL or CONTROL.stat().st_dev!=210
            or ROOT.stat().st_dev!=197 or STAGE.stat().st_dev!=210 or os.path.lexists(OUT)
            or min(shutil.disk_usage(ROOT).free,shutil.disk_usage(STAGE).free)<LIMITS["disk_floor_bytes"]):
        raise RuntimeError("identity, resources or output changed")
    for path, expected in req["pins"].items():
        if identity(Path(path))["sha256"] != expected:
            raise ValueError(f"prior asset differs: {path}")
    for name, rec in json.loads((ROOT/"open3d_abi_v1/completion.json").read_bytes())["libraries"].items():
        p = (LIB/name).resolve()
        if p!=ROOT/"open3d_abi_v1"/rec["path"] or identity(p)["sha256"]!=rec["sha256"]:
            raise ValueError("ELF overlay changed")
    for n in COUNTS:
        if identity(STAGE/f"sphere_{n}.ply")!=req["inputs"][str(n)]:
            raise ValueError("synthetic fixture differs")
    OUT.mkdir()
    started = time.monotonic()
    error = None
    results = {}
    try:
        save(OUT/"started.json",dict(request_sha256=digest))
        cache = OUT/"cache"
        cache.mkdir()
        env = os.environ.copy()
        for key in ("PYTHONPATH","PYTHONHOME","LD_PRELOAD","DISPLAY","WAYLAND_DISPLAY"):
            env.pop(key,None)
        env.update(LD_LIBRARY_PATH=str(LIB), CUDA_VISIBLE_DEVICES=gpu, MPLCONFIGDIR=str(cache),
                   XDG_CACHE_HOME=str(cache), CUDA_CACHE_PATH=str(cache), TMPDIR=str(cache),
                   OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_SERVICE_FORCE_INTEL="1")
        for n in COUNTS:
            left = LIMITS["wall_seconds"] - (time.monotonic()-started)
            if left <= 0 or shutil.disk_usage(ROOT).free < LIMITS["disk_floor_bytes"]:
                raise RuntimeError("wall or disk cap")
            cell = OUT/f"n{n}"
            cell.mkdir()
            with (cell/"worker.log").open("xb") as log:
                subprocess.run([str(PYTHON),"-I","-B","-u",str(Path(__file__)),"worker",digest,str(n)],
                               stdout=log,stderr=subprocess.STDOUT,env=env,cwd=SRC,check=True,
                               timeout=min(left,LIMITS["per_arm_seconds"]))
            result = json.loads((cell/"result.json").read_bytes())
            if result["consumed_rows"]!=n or result["unique_rows"]!=n or result["updates"]!=1:
                raise ValueError("case result mismatch")
            results[str(n)] = dict(result=result, identity=identity(cell/"result.json"))
            if sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) > LIMITS["output_bytes"]:
                raise RuntimeError("output cap")
    except BaseException as exc:
        error=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        save(OUT/"completion.json",dict(status="DENSITY_CONSUMPTION_PASS" if error is None else "FAILED_STOP",
             request_sha256=digest,error=error,arms=results,wall_seconds=time.monotonic()-started,
             official_demo_calls=0,real_cases=0,automatic_retry=False))


if __name__=="__main__":
    path = CONTROL/"density_smoke_request.json"
    digest = identity(path)["sha256"]
    if sys.argv[1:]==["run",digest]:
        run(json.loads(path.read_bytes()),digest)
    elif len(sys.argv)==4 and sys.argv[1:3]==["worker",digest]:
        n = int(sys.argv[3])
        cell = OUT/f"n{n}"
        if n not in COUNTS or json.loads((OUT/"started.json").read_bytes())!={"request_sha256":digest}:
            raise ValueError("invalid worker scope")
        with (cell/"worker_started").open("x") as marker:
            marker.write(digest)
        worker(n,STAGE/f"sphere_{n}.ply")
    else:
        raise SystemExit("complete separately authorized request SHA256 required")
