"""Run two separate single updates restored from the same RD-2 checkpoint."""

import hashlib
import json
import os
import random
import runpy
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path, PurePosixPath


STAGE = "/home/jovyan/pv_ssm_a3_rd4_step_pair_inputs_v1"
OUTPUT = "/tmp/pv_ssm_a3_rd4_step_pair_results_v1"
LANES = ("A", "B")
SCOPE = dict(processes=2, forward=2, backward=2, isolated_adamw_updates=2,
             case_exposures=16, inference=0, retry=False)
GATE = dict(float_max_abs=1e-4, float_rel_l2=1e-4, reference_l2_floor=1e-8,
            loss_abs=2e-6, loss_rel=1e-4)
CALLS = dict(chamfer_forward=2, chamfer_backward=2, mst_forward=2, mst_backward=2)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for data in iter(lambda: f.read(4 << 20), b""):
            h.update(data)
    return h.hexdigest()


def exact(pin):
    p = Path(pin["path"])
    assert p.resolve(strict=True) == p and p.is_file()
    assert p.stat().st_size == pin["bytes"] and digest(p) == pin["sha256"], p
    return p


def validate(q):
    assert q["status"] == "AWAITING_EXPLICIT_EXECUTION_AUTHORIZATION" and q["scope"] == SCOPE
    assert q["lanes"] == list(LANES) and q["gate"] == GATE
    assert q["remote_request_path"] == STAGE + "/RD4_step_pair_request_v1.json" and q["output"] == OUTPUT
    assert q["step2_identity"]["fold"] == q["step3_identity"]["fold"] == "C"
    assert q["step2_identity"]["step"] == 2 and q["step3_identity"]["step"] == 3
    ids = q["step3_identity"]["case_ids"]
    assert len(ids) == len(set(ids)) == len(q["ordered_inputs"]) == 8
    for case, pin in zip(ids, q["ordered_inputs"], strict=True):
        p = PurePosixPath(pin["path"])
        assert case.startswith("train__") and p.name == case + "_8192.npz"
        assert p.parent.as_posix() == "/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points"
    assert q["step_seconds"] == 180 and q["worker_seconds"] == 360 and q["wall_seconds"] == 900


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def paired_prestate(own, reference):
    assert own == reference, "paired Step3 pre-state mismatch"


def watch(proc, deadline, marker, step_seconds):
    while proc.poll() is None:
        assert time.monotonic() < deadline, "worker wall limit"
        if marker is not None and marker.with_suffix(".ready").is_file():
            started = read(marker)["started_monotonic_ns"]
            now = time.monotonic_ns()
            assert type(started) is int and 0 < started <= now
            assert now - started <= step_seconds * 1_000_000_000, "step wall limit"
        time.sleep(.2)
    return proc.returncode


def worker(q, request_sha, lane, construction):
    assert lane in LANES and os.environ["CUDA_VISIBLE_DEVICES"] == q["gpu"][0]
    assert os.environ["LD_LIBRARY_PATH"] == construction["ld_library_path"]
    rd = runpy.run_path(str(exact(q["rd1_helpers"])))
    p0c = runpy.run_path(str(exact(q["p0c_helpers"])))
    out = Path(OUTPUT)
    folder = out / lane
    folder.mkdir(mode=0o700)
    p0b = runpy.run_path(str(exact(construction["entry"])))
    construct = p0b["construct"]
    construct.__globals__["OUT"] = folder
    build, modules, cdz = construct(construction, request_sha)
    import numpy as np
    import torch

    contract = p0b["contract"]
    assert Path(contract.__file__).resolve() == exact(construction["contract_entry"])
    assert Path(modules["mst"].__file__).resolve() == exact(construction["modules"]["mst"])
    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    random.seed(construction["seed"])
    np.random.seed(construction["seed"])
    torch.manual_seed(construction["seed"])
    torch.cuda.manual_seed_all(construction["seed"])
    model = build()
    opt = p0c["optimizer"](model, torch)
    assert rd["group_names"](model, opt) == q["parameter_groups"] and all(m.training for m in model.modules())
    checkpoint = torch.load(exact(q["step2"]), map_location="cpu", weights_only=True, mmap=True)
    p0c["restore"](model, opt, checkpoint, q["step2_identity"], torch, np)
    rd["exact_tree"](p0c["snapshot"](model,opt,q["step2_identity"],checkpoint["loss"],torch,np),checkpoint,torch)
    assert len(opt.state) == sum(p.requires_grad for p in model.parameters())
    assert all(float(s["step"]) == 2 for s in opt.state.values())
    del checkpoint

    def summary():
        return dict(parameters=p0c["digest"](model.named_parameters()), buffers=p0c["digest"](model.named_buffers()),
                    grid=p0c["digest"]([("grid",model.upsample_net.folding_seed)]), rng=p0c["rng_digest"](torch,np))

    before = summary()
    write(folder/"before.json", before)
    paired_prestate(before, q["expected_step3_prestate"])
    if lane == "B":
        paired_prestate(before, read(out/"A"/"before.json"))
    pairs = [contract.load_pair(p) for p in q["ordered_inputs"]]
    d,g = [torch.from_numpy(np.stack(branch)).cuda().contiguous() for branch in zip(*pairs, strict=True)]
    def resources():
        free,total = torch.cuda.mem_get_info()
        assert free >= max(2<<30,(total+9)//10)
        return dict(free=free,total=total,reserved=torch.cuda.max_memory_reserved())
    torch.cuda.reset_peak_memory_stats()
    identity = q["step3_identity"]
    p0c["publish_step_attempt"](folder/"attempt.json", identity)
    calls,coords = rd["train_backward"](model,opt,d,g,contract.objective,cdz,modules,torch,folder)
    assert calls == CALLS
    raw = rd["write_gradients"](folder/"raw_gradients.pt",model,coords,torch)
    write(folder/"gradient_guard.json", dict(raw=raw,calls=calls))
    assert not raw["missing"] and not raw["nonfinite"]
    clip = float(torch.nn.utils.clip_grad_norm_(model.parameters(),10.,error_if_nonfinite=True))
    clipped = rd["write_gradients"](folder/"clipped_parameter_gradients.pt",model,{},torch)
    write(folder/"clipped.json", dict(clip_norm=clip,**clipped))
    assert not clipped["missing"] and not clipped["nonfinite"]
    resources()
    p0c["check_step_budget"](folder/"attempt.json",q["step_seconds"])
    write(folder/"submitted.json",dict(identity=identity,updates_submitted=1))
    opt.step()
    torch.cuda.synchronize()
    assert all(float(s["step"]) == 3 and all(bool(torch.isfinite(s[k]).all()) for k in ("exp_avg","exp_avg_sq"))
               for s in opt.state.values())
    assert all(not t.is_floating_point() or bool(torch.isfinite(t).all()) for t in model.state_dict().values())
    resource = resources()
    loss = read(folder/"objective.json")["totals"][0]
    opt.zero_grad(set_to_none=True)
    p0c["clear_transient"](model)
    after = summary()
    assert after["parameters"] != before["parameters"]
    write(folder/"after.json",dict(digests=after,resource=resource))
    p = folder/"step3.pt"
    pin = p0c["write_checkpoint"](p,p0c["snapshot"](model,opt,identity,loss,torch,np),torch)
    assert pin["bytes"] <= 1_260_000_000 and pin["sha256"] == digest(p)
    write(folder/"checkpoint.json",pin)
    p0c["check_step_budget"](folder/"attempt.json",q["step_seconds"])
    write(folder/"done.json",dict(pid=os.getpid(),forward=1,backward=1,updates=1,calls=calls))


def adjudicate(q):
    import torch

    p0c = runpy.run_path(str(exact(q["p0c_helpers"])))
    out = Path(OUTPUT)
    states = []
    for lane in LANES:
        folder = out/lane
        p = folder/"step3.pt"
        pin = read(folder/"checkpoint.json")
        exact(dict(path=str(p),bytes=pin["bytes"],sha256=pin["sha256"]))
        states.append(torch.load(p,map_location="cpu",weights_only=True,mmap=True))
    try:
        comparison = p0c["comparison"](states[1],states[0],torch)
    except ValueError as exc:
        write(out/"original_gate.json",dict(status="FAIL",first_gate_error=str(exc)))
        raise
    write(out/"original_gate.json",dict(status="PASS",comparison=comparison))


def main():
    req, request_sha, *args = sys.argv[1:]
    path = Path(req)
    data = path.read_bytes()
    assert path.resolve(strict=True) == path and hashlib.sha256(data).hexdigest() == request_sha
    q = json.loads(data)
    validate(q)
    assert req == q["remote_request_path"] and sys.flags.isolated and sys.dont_write_bytecode
    assert not sys.flags.optimize and socket.gethostname() == q["host"] and os.getuid() == 1000
    assert Path(sys.executable).resolve() == exact(q["interpreter"]) and Path(__file__).resolve() == exact(q["entry"])
    construction = read(exact(q["p0b_request"]))
    assert construction["host"] == q["host"] and construction["gpu"] == q["gpu"]
    if args:
        mode, = args
        assert os.environ.pop("RD4_STEP_PARENT", None) == str(os.getppid())
        if mode == "compare":
            adjudicate(q)
        else:
            worker(q,request_sha,mode,construction)
        return
    audit = read(exact(q["p0b_audit"]))
    assert audit["status"] == "PASS" and audit["request_sha256"] == q["p0b_request"]["sha256"]
    assert audit["counts"] == dict(forward=6,backward=6,updates=0) and len(audit["verified_manifest"]) == 52
    for pin in (q["step2"],q["p0c_helpers"],q["rd1_helpers"],q["p0b_request"],*q["ordered_inputs"],
                *(construction[k] for k in ("entry","contract_entry","resolver","cdz","abi_completion",
                                           "original_mst","abi_runtime_verifier")),
                *construction["sources"].values(),*construction["modules"].values(),*construction["support"].values(),
                *(p for group in construction["runtime_libraries"].values() for p in group)):
        exact(pin)
    places = ("/home/jovyan","/tmp")
    assert [os.stat(p).st_dev for p in places] == q["devices"]
    assert shutil.disk_usage(places[0]).free >= (8<<30)+(16<<20) and shutil.disk_usage(places[1]).free >= 20<<30
    cg = Path("/sys/fs/cgroup/memory")
    assert int((cg/"memory.limit_in_bytes").read_text())-int((cg/"memory.usage_in_bytes").read_text()) >= 12<<30
    def smi(field):
        return subprocess.check_output(["/usr/bin/nvidia-smi","--query-"+field,"--format=csv,noheader,nounits"],
                                       text=True,timeout=10).strip()
    gpu = smi("gpu=uuid,compute_cap,driver_version,memory.free").split(", ")
    assert gpu[:3] == q["gpu"] and int(gpu[3]) >= 20480 and not smi("compute-apps=pid")
    out = Path(OUTPUT)
    os.umask(0o077)
    out.mkdir(mode=0o700)
    scratch = out/"scratch"
    scratch.mkdir()
    env = dict(PATH="/usr/bin:/bin",LD_LIBRARY_PATH=construction["ld_library_path"],HOME=str(scratch),
               TMPDIR=str(scratch),XDG_CACHE_HOME=str(scratch),CUDA_CACHE_DISABLE="1",MPLBACKEND="Agg",
               CUDA_VISIBLE_DEVICES=q["gpu"][0],RD4_STEP_PARENT=str(os.getpid()))
    began = time.monotonic()
    rows = []
    error = None
    try:
        for mode in (*LANES,"compare"):
            remaining = q["wall_seconds"] - (time.monotonic()-began)
            assert remaining > 0
            with (out/(mode+".log")).open("xb") as log:
                flags = ["-I","-B"] if mode == "compare" else ["-I","-S","-B"]
                with subprocess.Popen([sys.executable,*flags,__file__,req,request_sha,mode],
                                      env=env if mode != "compare" else dict(env,CUDA_VISIBLE_DEVICES=""),
                                      stdout=log,stderr=subprocess.STDOUT,start_new_session=True) as proc:
                    try:
                        marker = out/mode/"attempt.json" if mode in LANES else None
                        code = watch(proc,time.monotonic()+min(q["worker_seconds"],remaining),marker,q["step_seconds"])
                    finally:
                        if proc.poll() is None:
                            try:
                                os.killpg(proc.pid,signal.SIGKILL)
                            except ProcessLookupError:
                                pass
                            proc.wait()
            assert code == 0,(mode,code)
            if mode in LANES:
                row = read(out/mode/"done.json")
                assert all(row[k]==1 for k in ("forward","backward","updates")) and row["calls"] == CALLS
                rows.append(row)
                if mode == "B":
                    assert rows[0]["pid"] != rows[1]["pid"]
                    paired_prestate(read(out/"A"/"before.json"),read(out/"B"/"before.json"))
    except Exception as exc:
        error = repr(exc)
    submitted = {label:sum((out/lane/name).is_file() for lane in LANES) for label,name in
                 (("forward","forward.json"),("backward","backward.json"),("updates","submitted.json"))}
    write(out/"completion.json",dict(status="PASS_PENDING_INDEPENDENT_AUDIT" if error is None else "STOPPED",
          request_sha256=request_sha,error=error,scope=SCOPE,rows=rows,submitted=submitted,gpu=gpu,
          elapsed_s=time.monotonic()-began))
    if error is not None:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
