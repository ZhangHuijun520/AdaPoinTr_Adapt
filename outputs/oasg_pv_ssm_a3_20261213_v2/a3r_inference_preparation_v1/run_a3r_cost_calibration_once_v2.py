"""Bounded A3-R inference cost calibration, using only the three frozen D8 inputs."""
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time
from unittest.mock import patch


STAGE = Path("/home/jovyan/pv_ssm_a3_r_cost_inputs_v2")
OUT = Path("/home/jovyan/pv_ssm_a3_r_cost_results_v2")
REQUEST = "SSM_A3_R_cost_calibration_1l68oj_request_v2.json"
PHASES = ("NET-HOT", "E2E-WARM")
ARMS = ("M8", "T8", "Ada8-DN", "S8")
JOBS = tuple((phase, fold, arm) for phase in PHASES for fold in ("D", "C") for arm in ARMS)
CASES = ("train__000__bilateral", "train__018__frontoorbital", "train__023__random_1")
COUNTS = dict(forward=144, post_fps=36, backward=0, optimizer_step=0)
LIMITS = dict(unit_seconds=90, wall_seconds=900, disk_bytes=1 << 30, ram_bytes=8 << 30)
CUBLAS_KEY = "CUBLAS_WORKSPACE_CONFIG"
CUBLAS_VALUE = ":4096:8"
ENV_MARK = "A3R_COST_WORKER_ENV="


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_request(path, digest):
    raw = path.read_bytes()
    need(path.resolve() == path and hashlib.sha256(raw).hexdigest() == digest, "request identity")
    q = json.loads(raw)
    need(q["schema"] == "SSM_A3_R_COST_CALIBRATION_V2" and q["stage"] == STAGE.as_posix()
         and q["output"] == OUT.as_posix() and q["counts"] == COUNTS and q["limits"] == LIMITS
         and q["jobs"] == [list(x) for x in JOBS] and q["case_order"] == list(CASES)
         and set(q["inputs"]) == set(CASES) and q["warmup"] == 1 and q["measured"] == 2
         and q["automatic_retry"] is False and q["execution_authorized"] is False, "calibration scope")
    require_cublas(q["child_env"], "request child environment")
    return q


def require_cublas(env, location):
    need(env.get(CUBLAS_KEY) == CUBLAS_VALUE, f"{location}: {CUBLAS_KEY} must be {CUBLAS_VALUE}")


def worker_env(q, scratch):
    env = dict(q["child_env"], A3R_COST_PARENT=str(os.getpid()), HOME=str(scratch), TMPDIR=str(scratch),
               XDG_CACHE_HOME=str(scratch), MPLCONFIGDIR=str(scratch))
    require_cublas(env, "launch child environment")
    return env


def worker_identity(index, env):
    require_cublas(env, "worker environment before model imports")
    return dict(index=index, CUBLAS_WORKSPACE_CONFIG=env[CUBLAS_KEY])


def constructor(q):
    pin = q["construct_entry"]
    p = Path(pin["path"])
    need(p.resolve() == p and p.is_file(), "constructor path")
    raw = p.read_bytes()
    need(len(raw) == pin["bytes"] and hashlib.sha256(raw).hexdigest() == pin["sha256"], "constructor SHA256")
    spec = importlib.util.spec_from_file_location("a3r_frozen_constructor", p)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def assemble(q, helper, fold, arm):
    c = q["construction"]
    if arm in ("M8", "T8"):
        mt = c["mt"]
        legacy = helper.source("a3r_cost_mt", mt["entry"])
        worker = legacy.source("a3r_cost_p0", mt["helpers"]["p0_worker"])
        old = json.loads(helper.exact(mt["helpers"]["historical_request"]).read_bytes())
        old = legacy.rebound(old, mt["attention_pin_change"])
        spec = mt["folds"][fold]
        native = json.loads(helper.exact(spec["native_request"]).read_bytes())
        sys.path[:0] = [spec["provider_root"], native["site_packages"]]
        import torch
        with patch("torch.utils.cpp_extension.load", side_effect=RuntimeError("JIT prohibited")):
            if fold == "D":
                env = worker.prepare_modules(native, legacy.HERE, old)
            else:
                adapter = legacy.source("a3r_cost_mt_c", mt["helpers"]["foldc_adapter"])
                env = adapter.prepare_modules(worker, native, legacy.HERE, old)
        torch, np, old_helper, mods, builder, attention, backend = env
        need(backend["native_paths"] == spec["native_binary_paths"] and not backend["cuda_initialized"], "M/T imports")
        old_helper.configure_numeric(torch)
        model, proof = mods["oasg_entry"].construct(dict(variant="A", fold=fold, seed=c["seed"]),
            builder, native["initialization"], np=np, prime=mods["prime_entry"], seeded=mods["prime_seeded_parent"],
            lqi=mods["lqi_factory"], scq=mods["scq_factory"])
        need(proof == spec["construction"], "M/T construction proof")
        old_helper.validate_model(model)
        sites = legacy.env_mixers(model, attention, spec["mixer_paths"])
        need(all(type(site).__module__.startswith("mamba_ssm.") for site in sites), "Mamba mixer slots")
        shared = attention.common_digest(model)
        need(shared == spec["preload"][arm], "M/T preload digest")
        if arm == "T8":
            need(attention.attention_arm(model) == shared and attention.common_digest(model) == shared,
                 "T8 shared state")
            current = legacy.env_mixers(model, attention, spec["mixer_paths"])
            need(all(type(x) is attention.SDPA and x is not old_site and x.causal == name.endswith(".cond_ssm")
                     for name, old_site, x in zip(spec["mixer_paths"], sites, current, strict=True)), "T8 mapping")
        pin = spec["checkpoints"][arm]
        with helper.exact(pin).open("rb") as f:
            saved = torch.load(f, map_location="cpu", weights_only=True)
        need((saved["epoch"],saved["updates"],saved["stage"],saved["scq_prime_run_identity"]) ==
             (99,3900,"BCSP_INPUT_DENSITY_V1",dict(variant=arm,fold=fold,seed=c["seed"])), "M/T checkpoint identity")
        model.load_state_dict(saved["base_model"],strict=True)
        expected = pin["state_sha256"]
        state = lambda: old_helper.state_sha(model)
        decode = lambda raw: raw
    elif arm == "Ada8-DN":
        ada = c["ada"]
        sys.path[:0] = [ada["model_root"], ada["provider_root"], ada["site_packages"]]
        import numpy as np
        import torch
        torch.manual_seed(c["seed"])
        native = helper.source("a3r_cost_ada_native", ada["native_entry"])
        with patch("torch.utils.cpp_extension.load", side_effect=RuntimeError("JIT prohibited")):
            cb = importlib.import_module("cb_adapter")
            need(importlib.import_module("extensions.chamfer_dist").chamfer is None, "Ada constructor route")
            model = cb.construct(arm)
            for name,pin in ada["imports"].items():
                helper.origin(importlib.import_module(name), pin)
        pin = ada["checkpoints"][fold]
        native.load_weights(torch,model,pin,fold,arm)
        expected = pin["model_state_sha256"]
        state = lambda: native.state_sha(model)
        def decode(raw):
            result = cb.normalize_output(arm, raw, False)
            return result.coarse,result.dense
    else:
        s = c["s8"]
        sys.path.insert(0,str(helper.exact(s["contract"]).parent))
        worker = helper.source("a3r_cost_s8",s["entry"])
        helper.origin(sys.modules["p0b_contract"],s["contract"])
        build,modules,_ = worker.construct(s["native"])
        import numpy as np
        import torch
        from pointnet2_ops.pointnet2_utils import furthest_point_sample
        for name,module in modules.items():
            helper.origin(module,s["native"]["modules"][name])
        seed=c["seed"]
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        model=build()
        expected={k:s["expected"][fold][k] for k in ("parameters","buffers","grid")}
        def state():
            return dict(parameters=helper.tensor_digest(model.named_parameters()),
                        buffers=helper.tensor_digest(model.named_buffers()),
                        grid=helper.tensor_digest([("grid",model.upsample_net.folding_seed)]))
        def decode(raw):
            q512,p16=raw
            need(q512.shape==(1,512,3) and p16.shape==(1,16384,3),"S8 raw output shape")
            indices=furthest_point_sample(p16.contiguous(),8192)
            return q512[:,128:256],p16.gather(1,indices.long().unsqueeze(-1).expand(-1,-1,3))

    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    torch.backends.cudnn.deterministic=True
    need(torch.cuda.device_count()==1 and tuple(torch.cuda.get_device_capability())==(8,9), "CUDA device")
    model=model.eval().cuda()
    need(all(x.dtype==torch.float32 for x in model.parameters()) and state()==expected,"effective FP32 state")
    return torch,np,model,decode,state,expected


def normalize(np, world, center, scale):
    return np.ascontiguousarray(((world-center)/scale).astype(np.float32))


def unit(q, helper, index, path):
    import resource

    phase,fold,arm=JOBS[index]
    start=time.monotonic()
    torch,np,model,decode,state,expected=assemble(q,helper,fold,arm)
    torch.cuda.synchronize()
    built=time.monotonic()-start
    rng_before=(random.getstate(),repr(np.random.get_state()),torch.get_rng_state(),torch.cuda.get_rng_state())
    rows=[]
    coarse=128 if arm=="S8" else 256
    with torch.inference_mode():
        for case in CASES:
            pin=q["inputs"][case]
            x=np.fromfile(helper.exact(pin["remote"]),dtype="<f4").reshape(1,8192,3)
            center=np.asarray(pin["transform"]["center"],dtype=np.float64)
            scale=pin["transform"]["scale"]
            world=x.astype(np.float64)*scale+center
            need(np.array_equal(x,normalize(np,world,center,scale)) and
                 hashlib.sha256(world.astype("<f8").tobytes()).hexdigest()==pin["physical_cpu_sha256"],"D8 transform")
            resident=torch.from_numpy(x).cuda() if phase=="NET-HOT" else None
            for repeat in range(3):
                torch.cuda.synchronize()
                free0,total=torch.cuda.mem_get_info()
                allocated0=torch.cuda.memory_allocated()
                reserved0=torch.cuda.memory_reserved()
                torch.cuda.reset_peak_memory_stats()
                event_mode=phase=="NET-HOT"
                if event_mode:
                    first=torch.cuda.Event(enable_timing=True)
                    last=torch.cuda.Event(enable_timing=True)
                started=time.perf_counter()
                if event_mode:
                    first.record()
                    y=decode(model(resident))
                    last.record()
                else:
                    device_input=torch.from_numpy(normalize(np,world,center,scale)).cuda()
                    y=tuple(v.cpu().numpy().astype(np.float64)*scale+center for v in decode(model(device_input)))
                torch.cuda.synchronize()
                wall=(time.perf_counter()-started)*1000
                event_ms=first.elapsed_time(last) if event_mode else None
                peak_a=torch.cuda.max_memory_allocated()
                peak_r=torch.cuda.max_memory_reserved()
                free1,_=torch.cuda.mem_get_info()
                need(min(free0,free1)>=max(2<<30,(total+9)//10) and peak_r<=total*.9,"GPU headroom")
                need(wall>0 and (event_ms is None or event_ms>0),"positive duration")
                finite=all(bool(torch.isfinite(v).all()) for v in y) if event_mode else all(np.isfinite(v).all() for v in y)
                need(tuple(y[0].shape)==(1,coarse,3) and tuple(y[1].shape)==(1,8192,3) and finite,"output geometry")
                rows.append(dict(case=case,repeat=repeat,warmup=repeat==0,wall_ms=wall,event_ms=event_ms,
                    allocated=allocated0,reserved=reserved0,peak_allocated=peak_a,peak_reserved=peak_r,
                    added_allocated=peak_a-allocated0,added_reserved=peak_r-reserved0,device_free_before=free0,
                    device_free_after=free1,output_shapes=[list(v.shape) for v in y]))
                del y
                if not event_mode:
                    del device_input
    after=state()
    need(after==expected,"inference state preservation")
    need(random.getstate()==rng_before[0] and repr(np.random.get_state())==rng_before[1]
         and torch.equal(torch.get_rng_state(),rng_before[2])
         and torch.equal(torch.cuda.get_rng_state(),rng_before[3]),"RNG preservation")
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    need(rss<=LIMITS["ram_bytes"],"host RSS")
    helper.write(path,dict(phase=phase,fold=fold,arm=arm,rows=rows,host_rss_bytes=rss,
        setup_seconds=built,total_seconds=time.monotonic()-start,state_before=expected,state_after=after,
        rng_preserved=True,forward=len(rows),post_fps=len(rows) if arm=="S8" else 0,
        backward=0,optimizer_step=0))


def run(q, helper, digest):
    need(not os.path.lexists(OUT),"exclusive attempt")
    # Reuse the constructor's device, storage and exact-asset guard with this fresh output path.
    helper.OUT=OUT
    helper.preflight(q)
    os.umask(0o077)
    OUT.mkdir(mode=0o700)
    helper.write(OUT/"attempt.json",dict(request_sha256=digest,automatic_retry=False,
                                        child_cublas_workspace_config=q["child_env"][CUBLAS_KEY]))
    start=time.monotonic()
    completed=[]
    try:
        for index,job in enumerate(JOBS):
            label=f"{index:02d}"
            scratch=OUT/(label+"_scratch"); scratch.mkdir()
            env=worker_env(q,scratch)
            remain=LIMITS["wall_seconds"]-(time.monotonic()-start)
            need(remain>0,"run time bound")
            helper.write(OUT/(label+"_attempt.json"),dict(job=job))
            with (OUT/(label+".stdout")).open("xb") as out,(OUT/(label+".stderr")).open("xb") as err:
                proc=subprocess.run([sys.executable,"-I","-S","-B",__file__,digest,str(index)],env=env,
                                    stdout=out,stderr=err,timeout=min(remain,LIMITS["unit_seconds"]))
            need(proc.returncode==0,f"{job} failed ({proc.returncode})")
            with (OUT/(label+".stdout")).open(encoding="utf-8",errors="replace") as output:
                environment_records=[json.loads(line[len(ENV_MARK):]) for line in output if line.startswith(ENV_MARK)]
            need(environment_records==[worker_identity(index,env)],"worker cuBLAS environment evidence")
            result=json.loads((OUT/(label+"_result.json")).read_bytes())
            need(tuple(result[k] for k in ("phase","fold","arm"))==job and len(result["rows"])==9,"worker record")
            completed.append(result)
        counts={k:sum(row[k] for row in completed) for k in COUNTS}
        need(counts==COUNTS,"aggregate counts")
        helper.write(OUT/"completion.json",dict(status="COMPLETE_PENDING_READONLY_AUDIT",request_sha256=digest,
            counts=counts,elapsed_seconds=time.monotonic()-start,units=completed))
    except Exception as exc:
        helper.write(OUT/"failure.json",dict(request_sha256=digest,completed=len(completed),error=str(exc)))
        raise


def main():
    need(len(sys.argv) in (2,3) and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
         "isolated launch")
    digest=sys.argv[1]
    q=read_request(STAGE/REQUEST,digest)
    index=None
    if len(sys.argv)==3:
        need(os.environ.pop("A3R_COST_PARENT",None)==str(os.getppid()),"worker parent")
        index=int(sys.argv[2])
        need(0<=index<len(JOBS),"job index")
        print(ENV_MARK+json.dumps(worker_identity(index,os.environ)),flush=True)
    h=constructor(q)
    need(h.exact(q["entry"])==Path(__file__) and h.exact(q["python"])==Path(sys.executable).resolve()
         and os.uname().nodename==q["host"] and os.getuid()==1000 and STAGE.stat().st_dev==q["mount_dev"],
         "entry/device identity")
    if index is None:
        run(q,h,digest)
    else:
        unit(q,h,index,OUT/f"{index:02d}_result.json")


if __name__=="__main__":
    main()
