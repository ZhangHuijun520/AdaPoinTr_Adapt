"""A fresh, hash-authorized one-batch attribution on the frozen S0 constructor."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

STAGE = Path("/tmp/pv_scale_s0_grad_attr_v8ot2r_v2")
HOST = "shu-common-25721452-notebook-v8ot2r-0"
GPU = "GPU-34a1b996-2bd7-88e6-9dca-164b718caea6"
OUT = Path("/home/jovyan/pv_scale_s0_8k_mixer_v1")
SCHEDULE = [['MIX', 3, 20, 30], ['NET', 3, 20, 30], ['F_B', 2, 5, 20]]
PREV = Path("/tmp/pv_scale_s0_8k_nv0dr7_v1")
COMPLETION = Path("/home/jovyan/pv_scale_s0_8k_v1/completion.json")
PREV_SHA = "11e2519da1a8ca353b2694b76b18bc47ddc382879ef35dfa209f69284c66c8ce"
COMPLETION_SHA = "e59bc67dc1c7559052db275e264e790381af0e980aba9d0e04e3745db84c73e9"
ENTRY_SHA = "02da9fe38a901b184020bb646dd066c65e7430a7d3374b808cd3b8dce34a6a0c"
COUNTS = {'session_iterations': 700, 'topology_extra_forwards': 2, 'dispatch_extra_forwards': 1, 'optimizer_steps': 0}
LIMITS = {'wall_s': 900, 'start_gpu_free_mib': 20480, 'reserved_mib': 20000, 'min_disk_bytes': 8589934592}


def exact_hash(path, digest):
    h = hashlib.sha256()
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"invalid pinned path: {path}")
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    if h.hexdigest() != digest:
        raise ValueError(f"pinned hash mismatch: {path}")
    return path


def current_gpu_free():
    raw = subprocess.check_output(
        ["/usr/bin/nvidia-smi", "--query-gpu=uuid,driver_version,memory.free", "--format=csv,noheader,nounits"],
        timeout=10, text=True)
    gpu, driver, free = (item.strip() for item in raw.strip().split(","))
    if (gpu, driver) != (GPU, "570.190"):
        raise ValueError("rebound GPU UUID or driver differs")
    return int(free)


def prepare(path, digest):
    import json

    def need(condition):
        if not condition:
            raise ValueError("request scope or readiness differs")
    need(path == STAGE / "s0_mixer_8k_request_v1.json" and len(digest) == 64)
    q = json.loads(exact_hash(path, digest).read_bytes())
    need(q["schema"] == "PV_SCALE_S0_MIXER_8K_ONCE_V1" and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION"
         and q["stage"] == str(STAGE) and q["output"] == str(OUT) and q["counts"] == COUNTS
         and q["limits"] == LIMITS and q["previous_request_sha256"] == PREV_SHA
         and q["previous_completion_sha256"] == COMPLETION_SHA and q["automatic_retry"] is False
         and set(q["payload"]) == {Path(__file__).name, "attention_8k.py", "launch_s0_mixer_8k_v1.sh"})
    for name, sha in q["payload"].items():
        exact_hash(STAGE / name, sha)
    sys.path[:0] = [str(STAGE), str(PREV)]
    entry = exact_hash(PREV / "s0_regression_once_v1.py", ENTRY_SHA)
    from s0_regression_once_v1 import PYTHON, OLD, OLD_SHA, TRAIN, exact, load
    import s0_regression_once_v1 as legacy
    need(Path(legacy.__file__) == entry and q["hostname"] == HOST and q["gpu_uuid"] == GPU)
    need(socket.gethostname() == HOST and os.getuid() == 1000
         and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
         and str(Path(sys.executable).resolve()) == PYTHON and not os.path.lexists(OUT)
         and STAGE.resolve() == STAGE and STAGE.stat().st_dev == PREV.stat().st_dev == 165 and OUT.parent.stat().st_dev == 149
         and current_gpu_free() >= LIMITS["start_gpu_free_mib"] and shutil.disk_usage(OUT.parent).free >= LIMITS["min_disk_bytes"])
    prev = load(exact_hash(PREV / "request.json", PREV_SHA))
    history = load(exact_hash(COMPLETION, COMPLETION_SHA))
    need(history["status"] == "COMPLETE_GATE_NOT_MET" and list(prev["training"]) == TRAIN)
    old = load(exact_hash(OLD, OLD_SHA))
    exact_hash(Path(PYTHON), prev["python_sha256"])
    for name in ("s0_chamfer_v1.py", "s0_native_observer_v1.py"):
        exact_hash(PREV / name, prev["payload"][name])
    for r in prev["training"].values():
        exact(r["path"], r["sha256"])
    for r in [old[k] for k in ("worker", "p2_support", "parent_scope", "static_config", "initialization")]:
        exact(r["path"], r["sha256"])
    for name in ("checkpoints", "training_receipts"):
        r = old[name]["A"]
        exact(r["path"], r["sha256"])
    exact(Path(old["model_root"]) / "extensions/chamfer_dist/__init__.py", prev["original_chamfer_source_sha256"])
    need(q["schedule"] == SCHEDULE and len(replay_rows(q)) == 3)
    for row in replay_rows(q):
        exact(row["path"], row["sha256"])
    legacy.OUT = OUT
    return q, prev, history, old, legacy




def replay_rows(q):
    return q['replay']


"""8K resource measurement body, grafted on the audited S0 constructor."""
def run(q, prev, history, old, legacy, digest):
    from contextlib import ExitStack

    OUT.mkdir(mode=0o700)
    state={"request_sha256":digest,"status":"INCOMPLETE","error":None,"rows":[],"arms":{}}
    try:
        for name in ("cache","tmp","mplconfig","triton","hf"):
            (OUT/name).mkdir()
        os.environ.update(CUDA_VISIBLE_DEVICES=q["gpu_uuid"], CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1", TMPDIR=str(OUT/"tmp"), XDG_CACHE_HOME=str(OUT/"cache"),
                          MPLCONFIGDIR=str(OUT/"mplconfig"), TRITON_CACHE_DIR=str(OUT/"triton"),
                          HF_HOME=str(OUT/"hf"), MPLBACKEND="Agg", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                          OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2")
        allowed={Path(r["path"]) for r in prev["training"].values()} | {Path(old["checkpoints"]["A"]["path"])}
        allowed.update(Path(r["path"]) for r in replay_rows(q))
        legacy.enforce_file_scope(allowed)
        sys.path.insert(0,old["site_packages"])
        support=legacy.load_module("mix_historical_support",old["p2_support"]["path"])
        native=legacy.load_module("mix_historical_native",old["worker"]["path"])
        torch,np,helper,build=native.prepare_models(old,support)
        from attention_8k import attention_arm, common_digest, mixers
        from s0_native_observer_v1 import load_final_state

        def array(row,key,identity):
            with np.load(row["path"],allow_pickle=False) as f:
                v=np.ascontiguousarray(f[key])
            if v.shape!=(8192,3) or v.dtype!=np.float32 or not np.isfinite(v).all() or hashlib.sha256(v.tobytes()).hexdigest()!=row[identity]:
                raise ValueError("fixed batch array identity")
            return v

        def contract(model,arm,x):
            blocks=mixers(model)
            calls=[[] for _ in blocks]
            with ExitStack() as stack,torch.inference_mode():
                for i,m in enumerate(blocks):
                    stack.callback(m.register_forward_pre_hook(lambda m,a,i=i:calls[i].append(a[0].shape[1])).remove)
                coarse,dense=model(x)
            expected=[[256]*(2 if arm=="M" else 1) for _ in range(6)]
            expected.extend(v for _ in range(8) for v in ([[256]*(2 if arm=="M" else 1),[512]]))
            if calls!=expected or coarse.shape!=(1,256,3) or dense.shape!=(1,8192,3) or not torch.isfinite(dense).all():
                raise RuntimeError("real topology or mixer call contract differs")
            return [v for seq in calls for v in seq]

        def measure(fn,warm,count,arm,phase,session):
            for i in range(warm+count):
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
                start=time.perf_counter()
                fn()
                torch.cuda.synchronize()
                ms=(time.perf_counter()-start)*1000
                allocated=torch.cuda.max_memory_allocated()//2**20
                reserved=torch.cuda.max_memory_reserved()//2**20
                if reserved>LIMITS["reserved_mib"]:
                    raise RuntimeError("GPU memory ceiling")
                state["rows"].append(dict(arm=arm,phase=phase,session=session,iter=i,measured=i>=warm,
                                          host_sync_ms=ms,allocated_mib=allocated,reserved_mib=reserved))

        xcases=[torch.from_numpy(array(r,"partial","partial_sha256")).unsqueeze(0) for r in replay_rows(q)]
        bx=torch.from_numpy(np.stack([array(r,"partial","partial_sha256") for r in prev["training"].values()]))
        by=torch.from_numpy(np.stack([array(r,"implant","target_sha256") for r in prev["training"].values()]))
        shared={}
        for phase,ns,warm,count in SCHEDULE:
            for i in range(ns):
                for arm in ("MT" if i%2==0 else "TM"):
                    with helper.rng_preserved(torch,np,cuda=True):
                        model,construction=build("A")
                        legacy.need(construction==history["construction"],"historical constructor identity")
                        helper.validate_model(model)
                        load_final_state(model,old["checkpoints"]["A"]["path"])
                        legacy.need(helper.state_sha(model)==history["state_before"],"historical checkpoint state")
                        shared[arm]=attention_arm(model) if arm=="T" else common_digest(model)
                        if len(shared)==2:
                            legacy.need(shared["M"]==shared["T"],"shared arm identity")
                        model.eval().cuda()
                        x=xcases[i].cuda()
                        before=helper.state_sha(model)
                        if arm not in state["arms"]:
                            schedule=contract(model,arm,x)
                            profile={}
                            if arm=="T":
                                with torch.inference_mode(),torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU]) as prof:
                                    model(x)
                                profile={"aten_ops":sorted(k.key for k in prof.key_averages()
                                                           if "scaled_dot_product" in k.key)}
                            state["arms"][arm]=dict(shared_state=shared[arm],total_parameters=sum(p.numel() for p in model.parameters()),
                                                    mixer_parameters=sum(p.numel() for m in mixers(model) for p in m.parameters()),
                                                    mixer_call_lengths=schedule,dispatch_separate_profile=profile)
                        if phase=="F_B":
                            tx,ty=bx.cuda(),by.cuda()
                            named=tuple(p for p in model.parameters() if p.requires_grad)
                            used=set()
                            evidence={}
                            with helper.no_update(torch,model,evidence):
                                def step():
                                    ret=model(tx,epoch=0)
                                    a,b=model.get_loss(ret,ty,0,partial=tx)
                                    grads=torch.autograd.grad(a+b,named,allow_unused=True)
                                    used.update(i for i,g in enumerate(grads) if g is not None)
                                measure(step,warm,count,arm,phase,i)
                            active=sum(named[i].numel() for i in used)
                            state["arms"][arm].setdefault("active_parameters",active)
                            legacy.need(state["arms"][arm]["active_parameters"]==active,"active parameter count drift")
                            del tx,ty,named
                        else:
                            m=mixers(model)
                            lengths=[256]*6+[v for _ in range(8) for v in (256,512)]
                            gen=torch.Generator().manual_seed(2026120511+i)
                            tokens={k:torch.randn(1,k,384,generator=gen).cuda() for k in (256,512)} if phase=="MIX" else {}
                            def scan():
                                for block,k in zip(m,lengths):
                                    z=tokens[k]
                                    result=block(z)
                                    if arm=="M" and k==256:
                                        result=(result+block(z.flip(1).contiguous()).flip(1))*.5
                            with torch.inference_mode():
                                measure(scan if phase=="MIX" else lambda:model(x),warm,count,arm,phase,i)
                            del m,tokens
                        legacy.need(helper.state_sha(model)==before and all(p.grad is None for p in model.parameters()),"persistent state or gradient changed")
                        del model,x
                        torch.cuda.empty_cache()
        assert len(state["rows"])==2*sum(n*(w+k) for _,n,w,k in SCHEDULE)
        state["optimizer_steps"]=0
        state["status"]="COMPLETE_PENDING_READONLY_AUDIT"
    except BaseException as exc:
        state["error"]=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        legacy.save(OUT/"completion.json",state)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("request", type=Path)
    cli.add_argument("sha256")
    cli.add_argument("--preflight-only", action="store_true")
    args = cli.parse_args()
    prepared = prepare(args.request, args.sha256)
    if args.preflight_only:
        print("S0_MIXER_8K_PREFLIGHT_PASS")
    else:
        run(*prepared, args.sha256)
