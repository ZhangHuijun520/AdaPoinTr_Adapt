"""Run the frozen SAP teaser hierarchy once with isolated paths and fail-fast stages."""
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
import time

ROOT = Path("/home/jovyan/pv_scale_sap")
SRC = ROOT / "shape_as_points"
SITE = ROOT / "ipdb_toml_v1/site"
ELF = ROOT / "open3d_abi_v1"
STAGE = Path("/tmp/pv_scale_sap_nv0dr7_v1/g1_official_demo_transport_v1")
OUT = ROOT / "g1_official_demo_v1"
LEVELS = [(32, 1000, 0.002), (64, 1000, 0.002*0.7), (128, 1000, 0.002*0.7**2)]
LIMITS = dict(wall_seconds=5400, output_bytes=2**30, disk_floor_bytes=8*2**30,
              start_gpu_free_mib=20480)


def identity(path):
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"not an ordinary bound file: {path}")
    with path.open("rb") as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(2**20), b""):
            h.update(block)
    return {"sha256": h.hexdigest(), "bytes": path.stat().st_size}


def save(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write("\n")


def query(argv):
    return subprocess.check_output(argv, text=True, timeout=20).strip()


def gpu_state():
    line = query(["nvidia-smi","--query-gpu=uuid,memory.total,memory.used,memory.free",
                  "--format=csv,noheader,nounits"])
    uuid, total, used, free = [x.strip() for x in line.split(",")]
    return uuid, int(total), int(used), int(free)


def preflight(r):
    if (r["schema"] != "PV_SCALE_G1_SAP_OFFICIAL_DEMO_V1" or r["output"] != str(OUT)
            or r["stage"] != str(STAGE) or r["limits"] != LIMITS
            or r["levels"] != [list(x) for x in LEVELS] or r["seed"] != 1457
            or r["automatic_retry"] is not False or r["official_demo_calls"] != 1):
        raise ValueError("request scope differs")
    uuid, _, _, free = gpu_state()
    if (platform.node() != r["hostname"] or os.getuid() != 1000 or uuid != r["gpu_uuid"]
            or ROOT.resolve() != ROOT or STAGE.resolve() != STAGE or ROOT.stat().st_dev != 197
            or STAGE.stat().st_dev != 210 or os.path.lexists(OUT)
            or free < LIMITS["start_gpu_free_mib"]
            or min(shutil.disk_usage(ROOT).free,shutil.disk_usage(STAGE).free) < LIMITS["disk_floor_bytes"]):
        raise RuntimeError("container, mount or resource guard")
    if identity(Path(__file__)) != r["entry"] or identity(STAGE/"wheel.ply") != r["demo_input"]:
        raise ValueError("entry or official demo payload differs")
    for path, digest in r["pins"].items():
        if identity(Path(path))["sha256"] != digest:
            raise ValueError(f"frozen input differs: {path}")
    prior = json.loads((ROOT/"open3d_import_v2/completion.json").read_bytes())
    if prior["status"] != "HEADLESS_IMPORT_PASS":
        raise ValueError("headless import prerequisite failed")
    for name, item in json.loads((ELF/"completion.json").read_bytes())["libraries"].items():
        p = (ELF/"usr/lib/x86_64-linux-gnu"/name).resolve()
        if p != ELF/item["path"] or identity(p)["sha256"] != item["sha256"]:
            raise ValueError("Open3D runtime library changed")


def ply_header(path, mesh):
    with path.open("rb") as f:
        rows = []
        for _ in range(128):
            row = f.readline(512).strip()
            if row == b"end_header":
                break
            rows.append(row)
        else:
            raise ValueError("invalid PLY header")
        if rows[0] != b"ply" or not f.read(1):
            raise ValueError("empty PLY")
    counts = {x[1].decode():int(x[2]) for line in rows if line.startswith(b"element ")
              for x in [line.split()]}
    if counts.get("vertex",0) < 1 or (mesh and counts.get("face",0) < 1):
        raise ValueError("empty PLY geometry")
    return dict(identity=identity(path), elements=counts)


def run_level(res, epochs, lr, previous, env, deadline, gpu):
    target = OUT/f"res_{res}"
    code = ("import runpy,sys,torch; assert torch.cuda.is_available() and torch.cuda.device_count()==1; "
            "sys.path[:0]=sys.argv[1:3]; sys.argv=sys.argv[3:]; runpy.run_path(sys.argv[0],run_name='__main__')")
    cli = [str(SRC/"optim.py"),"configs/optim_based/teaser.yaml","--seed","1457",
           "--model:grid_res",str(res),"--model:psr_sigma","2",
           "--train:total_epochs",str(epochs),"--train:lr_pcl",f"{lr:f}",
           "--train:input_mesh",str(previous) if previous else "None",
           "--train:out_dir",str(target),"--data:object_id","0","--data:data_path",str(STAGE/"wheel.ply")]
    log = OUT/f"res_{res}.log"
    peak = 0
    with log.open("xb") as f:
        proc = subprocess.Popen([str(ROOT/"env/bin/python"),"-I","-B","-u","-c",code,str(SITE),str(SRC),*cli],
                                cwd=SRC,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            while True:
                uuid, _, used, _ = gpu_state()
                peak = max(peak,used)
                disk = int(query(["du","-sB1",str(OUT)]).split()[0])
                if (uuid != gpu or time.monotonic() >= deadline or disk > LIMITS["output_bytes"]
                        or shutil.disk_usage(ROOT).free < LIMITS["disk_floor_bytes"]):
                    raise RuntimeError(f"runtime resource guard at resolution {res}")
                try:
                    if proc.wait(timeout=5):
                        raise RuntimeError(f"official optim.py exited {proc.returncode} at resolution {res}")
                    break
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
    losses = [(int(i),float(v)) for i,v in re.findall(r"\[Epoch (\d+)\] loss=([^\s]+)",log.read_text(errors="replace"))]
    if [i for i,_ in losses] != list(range(0,epochs+1,10)) or not all(math.isfinite(v) for _,v in losses):
        raise RuntimeError(f"incomplete or non-finite logged losses at resolution {res}")
    point = target/f"vis/pointcloud/{epochs:04d}.ply"
    mesh = target/f"vis/mesh/{epochs:04d}.ply"
    return point, dict(resolution=res, log=identity(log), last_logged_loss=losses[-1][1],
                        logged_epochs=len(losses), gpu_peak_device_used_mib_sampled=peak,
                        final_mesh=ply_header(mesh,True),final_point_cloud=ply_header(point,False))


def run(req, digest):
    preflight(req)
    OUT.mkdir()
    started = time.monotonic()
    ledger = []
    error = None
    try:
        save(OUT/"started.json",dict(request_sha256=digest))
        cache = OUT/"cache"
        cache.mkdir()
        env = os.environ.copy()
        for key in ("PYTHONPATH","PYTHONHOME","LD_PRELOAD","DISPLAY","WAYLAND_DISPLAY"):
            env.pop(key,None)
        env.update(LD_LIBRARY_PATH=str(ELF/"usr/lib/x86_64-linux-gnu"),
                   CUDA_VISIBLE_DEVICES=req["gpu_uuid"], PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
                   OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MPLCONFIGDIR=str(cache), XDG_CACHE_HOME=str(cache),
                   CUDA_CACHE_PATH=str(cache), TMPDIR=str(cache), MKL_SERVICE_FORCE_INTEL="1")
        previous = None
        for res,epochs,lr in LEVELS:
            previous, result = run_level(res,epochs,lr,previous,env,started+LIMITS["wall_seconds"],req["gpu_uuid"])
            ledger.append(result)
    except BaseException as exc:
        error = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        save(OUT/"completion.json",dict(status="OFFICIAL_DEMO_PASS" if error is None else "FAILED_STOP",
             request_sha256=digest,error=error,levels=ledger,wall_seconds=time.monotonic()-started,
             three_density_smoke_calls=0,case_payload_reads=0,automatic_retry=False))


if __name__ == "__main__":
    path = STAGE/"official_demo_request.json"
    digest = identity(path)["sha256"]
    if sys.argv[1:] != [digest]:
        raise SystemExit("complete separately authorized request SHA256 required")
    run(json.loads(path.read_bytes()),digest)
