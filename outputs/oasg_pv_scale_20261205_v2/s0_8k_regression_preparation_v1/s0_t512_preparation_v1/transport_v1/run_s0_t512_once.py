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
OUT = Path("/home/jovyan/pv_scale_s0_t512_inference_v1")
SCHEDULE = [['MIX', 0, 256], ['MIX', 0, 512], ['NET', 8192, 256], ['NET', 16384, 256], ['NET', 16384, 512]]
PREV = Path("/tmp/pv_scale_s0_8k_nv0dr7_v1")
COMPLETION = Path("/home/jovyan/pv_scale_s0_8k_v1/completion.json")
PREV_SHA = "11e2519da1a8ca353b2694b76b18bc47ddc382879ef35dfa209f69284c66c8ce"
COMPLETION_SHA = "e59bc67dc1c7559052db275e264e790381af0e980aba9d0e04e3745db84c73e9"
ENTRY_SHA = "02da9fe38a901b184020bb646dd066c65e7430a7d3374b808cd3b8dce34a6a0c"
COUNTS = {'session_iterations': 1500, 'measured_iterations': 900, 'topology_forwards': 18, 'dispatch_probe_forwards': 3, 'loss_calls': 0, 'gradient_calls': 0, 'optimizer_steps': 0}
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
    need(path == STAGE / "s0_t512_request.json" and len(digest) == 64)
    q = json.loads(exact_hash(path, digest).read_bytes())
    need(q["schema"] == "PV_SCALE_S0_T512_INFERENCE_V1" and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION"
         and q["stage"] == str(STAGE) and q["output"] == str(OUT) and q["counts"] == COUNTS
         and q["limits"] == LIMITS and q["previous_request_sha256"] == PREV_SHA
         and q["previous_completion_sha256"] == COMPLETION_SHA and q["automatic_retry"] is False
         and set(q["payload"]) == {Path(__file__).name, "attention_scaled.py", "token_scale.py", "launch_s0_t512_once.sh"})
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
    need(q["schedule"] == SCHEDULE and len(replay_rows(q)) == 6 and q["cases"] == ["train__000__bilateral", "train__001__bilateral", "train__002__bilateral"])
    for row in replay_rows(q):
        exact(row["path"], row["sha256"])
    legacy.OUT = OUT
    return q, prev, history, old, legacy




def replay_rows(q):
    return q['replay']


"""8K resource measurement body, grafted on the audited S0 constructor."""
"""Fixed paired inference measurements for the T=512 preparation."""
def run(q, prev, history, old, legacy, digest):
    from contextlib import ExitStack

    OUT.mkdir(mode=0o700)
    record = {"request_sha256":digest,"status":"INCOMPLETE","rows":[],"topology":[],"error":None}
    try:
        for name in ("cache","tmp","mplconfig","triton","hf"):
            (OUT/name).mkdir()
        os.environ.update(CUDA_VISIBLE_DEVICES=q["gpu_uuid"],CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1",TMPDIR=str(OUT/"tmp"),XDG_CACHE_HOME=str(OUT/"cache"),
                          MPLCONFIGDIR=str(OUT/"mplconfig"),TRITON_CACHE_DIR=str(OUT/"triton"),
                          HF_HOME=str(OUT/"hf"),MPLBACKEND="Agg",HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",
                          OMP_NUM_THREADS="2",MKL_NUM_THREADS="2",OPENBLAS_NUM_THREADS="2")
        allowed={Path(row["path"]) for row in replay_rows(q)}
        allowed.add(Path(old["checkpoints"]["A"]["path"]))
        legacy.enforce_file_scope(allowed)
        sys.path.insert(0,old["site_packages"])
        support=legacy.load_module("scale_historical_support",old["p2_support"]["path"])
        native=legacy.load_module("scale_historical_native",old["worker"]["path"])
        torch,np,helper,build=native.prepare_models(old,support)
        from attention_scaled import attention_arm, common_digest, mixers
        from token_scale import scale_eval_512
        from s0_native_observer_v1 import load_final_state

        inputs={}
        for item in replay_rows(q):
            with np.load(item["path"],allow_pickle=False) as f:
                coordinates=np.ascontiguousarray(f["partial"])
            if (coordinates.shape!=(item["rows"],3) or coordinates.dtype!=np.float32
                    or not np.isfinite(coordinates).all()
                    or hashlib.sha256(coordinates.tobytes()).hexdigest()!=item["partial_sha256"]):
                raise ValueError("frozen input row contract")
            inputs[item["case"],item["rows"]]=torch.from_numpy(coordinates).unsqueeze(0)

        def topology(model,x,t,arm):
            blocks=mixers(model)
            calls=[[] for _ in blocks]
            base=model.base_model
            provider=base.grouper.fps_downsample.__globals__["pointnet2_utils"]
            before_fps=provider.furthest_point_sample
            fps=[]
            observed={}

            def sampled(coords,count,*args,**kwargs):
                inds=before_fps(coords,count,*args,**kwargs)
                fps.append([coords.shape[1],count])
                return inds

            def capture(label):
                def hook(_m,_a,v):
                    if label in observed:
                        raise ValueError("duplicate topology observation")
                    observed[label]=v
                return hook

            with ExitStack() as stack:
                from unittest.mock import patch
                stack.enter_context(patch.object(provider,"furthest_point_sample",sampled))
                stack.callback(base.coarse_pred.register_forward_hook(capture("head")).remove)
                stack.callback(model.decode_head.register_forward_hook(capture("fc")).remove)
                for i,m in enumerate(blocks):
                    stack.callback(m.register_forward_pre_hook(lambda m,a,i=i:calls[i].append(a[0].shape[1])).remove)
                coarse,dense=model(x)
            expected=[[t]*(2 if arm=="M" else 1) for _ in range(6)]
            expected.extend(v for _ in range(8) for v in ([[t]*(2 if arm=="M" else 1),[2*t]]))
            if (fps!=[[x.shape[1],2*t],[2*t,t],[x.shape[1],t//2]] or calls!=expected
                    or coarse.shape!=(1,t,3) or dense.shape!=(1,t*32,3)
                    or not torch.equal(observed["head"][0],coarse)
                    or not torch.equal((observed["fc"]+coarse[:,:,None,:]).reshape(1,t*32,3),dense)
                    or not torch.isfinite(dense).all()):
                raise RuntimeError("real FPS, query, mixer or parent-major FC contract differs")
            return dict(fps=fps,mixer_call_lengths=[v for a in calls for v in a],dense_rows=dense.shape[1])

        def measure(fn,metadata):
            for step in range(50):
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
                start=time.perf_counter()
                fn()
                torch.cuda.synchronize()
                elapsed=(time.perf_counter()-start)*1000
                allocated=int(torch.cuda.max_memory_allocated())
                reserved=int(torch.cuda.max_memory_reserved())
                if reserved>LIMITS["reserved_mib"]*2**20:
                    raise RuntimeError("GPU ceiling crossed")
                record["rows"].append(dict(**metadata,iteration=step,measured=step>=20,host_sync_ms=elapsed,
                                           peak_allocated_bytes=allocated,peak_reserved_bytes=reserved))

        from itertools import product
        for task,(i,cid) in product(SCHEDULE,enumerate(q["cases"])):
            phase,n,t=task
            shared={}
            for arm in ("MT" if i%2==0 else "TM"):
                with helper.rng_preserved(torch,np,cuda=True):
                    model,construction=build("A")
                    legacy.need(construction==history["construction"],"historical constructor identity")
                    helper.validate_model(model)
                    load_final_state(model,old["checkpoints"]["A"]["path"])
                    legacy.need(helper.state_sha(model)==history["state_before"],"historical checkpoint state")
                    model.eval()
                    if t==512:
                        before_resize=helper.state_sha(model)
                        scale_eval_512(model)
                        legacy.need(helper.state_sha(model)==before_resize,"resize altered tensors")
                    shared[arm]=attention_arm(model) if arm=="T" else common_digest(model)
                    if len(shared)==2:
                        legacy.need(shared["M"]==shared["T"],"shared arm tensors differ")
                    model.cuda()
                    initial=helper.state_sha(model)
                    metadata=dict(arm=arm,phase=phase,input_rows=n,tokens=t,session=i,case=cid)
                    with torch.inference_mode():
                        if phase=="NET":
                            x=inputs[cid,n].cuda()
                            probe=topology(model,x,t,arm)
                            if arm=="T" and i==0:
                                with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU]) as prof:
                                    model(x)
                                probe["sdpa_dispatch_ops"]=sorted(k.key for k in prof.key_averages()
                                                                  if "scaled_dot_product" in k.key)
                            record["topology"].append(dict(**metadata,**probe,shared_state=shared[arm]))
                            measure(lambda:model(x),metadata)
                            del x
                        else:
                            ms=mixers(model)
                            lens=[t]*6+[v for _ in range(8) for v in (t,2*t)]
                            gen=torch.Generator().manual_seed(2026120511+i)
                            # Same master positions at both token sizes.
                            tokens=torch.randn(1,1024,384,generator=gen).cuda()

                            def scan():
                                for m,nrows in zip(ms,lens):
                                    z=tokens[:,:nrows]
                                    res=m(z)
                                    if arm=="M" and nrows==t:
                                        res=(res+m(z.flip(1).contiguous()).flip(1))*.5
                            measure(scan,metadata)
                            del ms,tokens
                    legacy.need(helper.state_sha(model)==initial and all(p.grad is None for p in model.parameters()),
                                "inference changed model state")
                    del model
                    torch.cuda.empty_cache()
        legacy.need(len(record["rows"])==COUNTS["session_iterations"] and len(record["topology"])==18,"run counts differ")
        record.update(status="COMPLETE_PENDING_READONLY_AUDIT",optimizer_steps=0)
    except BaseException as exc:
        record["error"]=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        legacy.save(OUT/"completion.json",record)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("request", type=Path)
    cli.add_argument("sha256")
    cli.add_argument("--preflight-only", action="store_true")
    args = cli.parse_args()
    prepared = prepare(args.request, args.sha256)
    if args.preflight_only:
        print("S0_T512_PREFLIGHT_PASS")
    else:
        run(*prepared, args.sha256)
