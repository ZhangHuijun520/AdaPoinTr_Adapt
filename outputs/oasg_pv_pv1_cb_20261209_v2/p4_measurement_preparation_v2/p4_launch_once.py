"""Preflight, ordered execution, and durable evidence for the single P4 run."""

from collections import Counter
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
REQUEST = "PV1_CB_P4_same_gpu_measurement_request_v2.json"
PHASES = ("NET-HOT", "E2E-WARM", "COLD", "F+B", "TRAIN-STEP", "ADAMW-FIRST")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def bound_file(pin):
    path = Path(pin["path"])
    require(path.is_absolute() and path.resolve(strict=True) == path and path.is_file()
            and path.stat().st_size == pin["bytes"], f"file identity {path}")
    return path


def exact(pin):
    path = bound_file(pin)
    require(digest(path) == pin["sha256"], f"SHA256 {path}")
    return path


def import_pinned(name, pin):
    source = exact(pin)
    spec = importlib.util.spec_from_file_location(name, source)
    module = importlib.util.module_from_spec(spec)
    require(name not in sys.modules, name)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def validate_checkpoint_bindings(q):
    m = q["measurement"]
    bindings = q["checkpoint_bindings"]
    require(set(bindings) == {"D", "C"} == set(m["folds"]), "terminal fold bindings")
    for fold, block in m["folds"].items():
        pins = block["checkpoints"]
        require(set(pins) == set(bindings[fold]) == {"M8","T8","PCN8","Ada8-DN"},
                f"{fold} terminal arms")
        for arm, pin in pins.items():
            label = f"{arm}_{fold}"
            record = bindings[fold][arm]
            native = arm in ("M8","T8")
            state_key = "state_sha256" if native else "model_state_sha256"
            required = {"path","bytes","sha256","optimizer_slots","terminal_epoch_zero_based",
                        "terminal_updates",state_key,"preload_sha256" if native else "training_request_sha256"}
            missing = sorted(required - pin.keys())
            require(not missing, f"{label} missing terminal fields: {missing}")
            for key in ("sha256", state_key, "preload_sha256" if native else "training_request_sha256"):
                require(isinstance(pin[key],str) and re.fullmatch(r"[0-9a-f]{64}",pin[key]), f"{label} {key}")
            require((record["fold"],record["arm"]) == (fold,arm)
                    and pin["sha256"] == record["checkpoint_sha256"]
                    and (pin["terminal_epoch_zero_based"],pin["terminal_updates"]) == (99,3900)
                    and (pin["terminal_epoch_zero_based"],pin["terminal_updates"],pin["optimizer_slots"],pin[state_key])
                    == (record["epoch"],record["updates"],record["slots"],record["state_sha256"])
                    and record["steps"] == [3900], f"{label} terminal identity")
            if native:
                require(pin["preload_sha256"] == record["non_mixer_preload_sha256"]
                        and record["identity"] == dict(variant=arm,fold=fold,seed=q["seed"]),
                        f"{label} preload or Native identity")
            else:
                require("preload_sha256" not in pin
                        and record["identity"] == [arm,fold,pin["training_request_sha256"]], f"{label} baseline identity")
        require(pins["M8"]["preload_sha256"] == pins["T8"]["preload_sha256"], f"{fold} shared preload")


def request(expected):
    path = HERE / REQUEST
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, "request SHA256")
    q = json.loads(raw)
    require(q["schema"] == "PV1_CB_P4_SAME_GPU_MEASUREMENT_REQUEST_V2"
            and q["status"] == "PENDING_SEPARATE_INSTALL_AND_SINGLE_EXECUTION_AUTHORIZATION"
            and q["automatic_retry"] is False and q["execution_authorized"] is False, "request role")
    require(q["install_root"] == str(HERE) and q["output"] == str(HERE / "run")
            and socket.gethostname() == q["measurement"]["measurement_device"]["host"], "host and root")
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and Path(sys.executable).resolve() == Path(q["python"]["path"]), "interpreter isolation")
    validate_checkpoint_bindings(q)
    return q, path


def smi(*args):
    return subprocess.check_output(["nvidia-smi",*args,"--format=csv,noheader,nounits"],
                                   text=True,timeout=8).strip()


def gpu_snapshot():
    cells = smi("--query-gpu=uuid,driver_version,memory.total,memory.free,memory.used,"
                "utilization.gpu,temperature.gpu,clocks.sm,clocks.mem,pstate").split(", ")
    require(len(cells) == 10, "unique GPU and telemetry")
    keys = ("uuid","driver","total_mib","free_mib","used_mib","gpu_load_pct","temp_c","sm_mhz","mem_mhz","pstate")
    return dict(zip(keys,cells,strict=True))


def host_memory():
    lines = Path("/proc/meminfo").read_text().splitlines()
    available = 1024 * int(next(line for line in lines if line.startswith("MemAvailable:")).split()[1])
    for base, limit, used in (("/sys/fs/cgroup","memory.max","memory.current"),
                              ("/sys/fs/cgroup/memory","memory.limit_in_bytes","memory.usage_in_bytes")):
        cap = Path(base)/limit
        if cap.is_file() and (value := cap.read_text().strip()).isdigit():
            available = min(available, int(value)-int((Path(base)/used).read_text()))
    return available


def planned_jobs(m, fold):
    schedule = m["folds"][fold]["schedule"]
    for row in schedule["cold"]:
        for arm in row["models"]:
            yield fold,arm,("COLD",),row["case"],None
    for row in schedule["net_e2e"]:
        for phase in ("NET-HOT","E2E-WARM"):
            for arm in row["models"]:
                yield fold,arm,(phase,),row["case"],row["session"]
    for phase in ("F+B","TRAIN-STEP","ADAMW-FIRST"):
        for arm in schedule["train"][phase]:
            yield fold,arm,(phase,),None,None


def unit_counts(m, job):
    fold, arm, (phase,), case, session = job
    mode = m["timing_modes"][phase]
    if phase == "COLD":
        return 0,1
    if session is not None:
        mode = mode["per_case_session"]
    return (mode["warm"],mode["timed"])


def validate_schedule(m):
    arms = ["M8","T8","PCN8","Ada8-DN"]
    require(m["fold_order"] == ["D","C"] and m["scope"]["arms"] == arms
            and m["precision"] == {"dtype":"FP32","amp":False,"tf32":False}, "measurement scope")
    seen = Counter()
    for fold in m["fold_order"]:
        record = m["folds"][fold]
        schedule = record["schedule"]
        ids = [x["case_id"] for x in record["inference"]]
        require(len(set(ids)) == 3 and [x["case_id"] for x in record["training_batch"]] == schedule["batch"]
                and len(set(schedule["batch"])) == 8, "frozen cases and batch8")
        require(list(record["checkpoints"]) == arms, "four checkpoints")
        require([(x["case"],x["session"],x["models"]) for x in schedule["net_e2e"]]
                == [(case,s,arms if s == 1 else arms[::-1]) for case in ids for s in (1,2)], "warm schedule")
        require([(x["case"],x["models"]) for x in schedule["cold"]]
                == list(zip(ids,(arms,arms[::-1],arms),strict=True)), "cold schedule")
        require(schedule["train"] == {"F+B":arms,"TRAIN-STEP":arms[::-1],"ADAMW-FIRST":arms}, "training schedule")
        for job in planned_jobs(m,fold):
            phase, = job[2]
            warm,timed = unit_counts(m,job)
            seen[phase,"warm"] += warm
            seen[phase,"timed"] += timed
    counts = {phase:{kind:seen[phase,kind] for kind in ("warm","timed")} for phase in PHASES}
    require(counts == m["call_budget_total"]
            and sum(sum(counts[p].values()) for p in ("TRAIN-STEP","ADAMW-FIRST")) == 208
            and m["isolated_optimizer_updates"] == 208 and m["production_optimizer_updates"] == 0,
            "exact run budget")
    return counts


def input_pins(m):
    for fold in m["folds"].values():
        yield from fold["inference"]
        yield from (x | {"path":x["remote_path"]} for x in fold["training_batch"])
        yield from fold["checkpoints"].values()


def preflight(q):
    m = q["measurement"]
    validate_checkpoint_bindings(q)
    validate_schedule(m)
    for pin in (q["python"],*q["payload"],*q["remote_assets"],*input_pins(m)):
        exact(pin)
    require(not os.path.lexists(q["output"]), "run path already claimed")
    snap = gpu_snapshot()
    device = m["measurement_device"]
    require((snap["uuid"],snap["driver"]) == (device["uuid"],device["driver"])
            and not smi("--query-compute-apps=pid"), "GPU identity and idle")
    guard = q["limits"]
    free = shutil.disk_usage(HERE).free
    avail = host_memory()
    require(free >= guard["disk_min_bytes"] and avail >= guard["host_available_min_bytes"]
            and int(snap["free_mib"]) >= max(guard["min_gpu_free_mib"],
                                              math.ceil(int(snap["total_mib"])*.10)), "resource headroom")
    return dict(gpu=snap,free_bytes=free,host_available_bytes=avail)


def validate_unit(path, m, job, total_mib):
    fold,arm,(phase,),case,session = job
    warm,timed = unit_counts(m,job)
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    kinds = ["telemetry_before"]+["sample"]*(warm+timed)+["telemetry_after","terminal"]
    require([x["kind"] for x in rows] == kinds,"complete unit evidence")
    require(all((x["fold"],x["arm"],x["case_id"],x["session"]) == (fold,arm,case,session) for x in rows),
            "unit case and arm")
    for index,row in enumerate(rows[1:-2],1):
        require(row["phase"] == phase and row["index"] == index and row["warmup"] == (index<=warm)
                and math.isfinite(row["host_ms"]) and row["host_ms"]>0, "timing row")
        require(0 <= row["base_allocated"] <= row["peak_allocated"] <= row["peak_reserved"]
                and row["base_reserved"] <= row["peak_reserved"]
                and row["peak_reserved"] <= int(total_mib * (1<<20) * .9), "allocator resource guard")
        if phase in ("NET-HOT","COLD"):
            require(math.isfinite(row["cuda_ms"]) and row["cuda_ms"]>0,"CUDA event")
        else:
            require(row["cuda_ms"] is None,"wall-only timing")
    terminal = rows[-1]
    updates = warm+timed if phase in ("TRAIN-STEP","ADAMW-FIRST") else 0
    require(terminal["optimizer_updates"] == updates,"unit optimizer updates")
    return dict(phase=phase,warm=warm,timed=timed,updates=updates)


def write_exclusive(path, value):
    with path.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(value,stream,allow_nan=False,indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def execute_unit(q, expected, job, path, log, timeout, grace):
    command = [sys.executable,"-I","-S","-B",q["worker"]["path"],expected,json.dumps(job),str(path)]
    env = os.environ | dict(OMP_NUM_THREADS="2",MKL_NUM_THREADS="2",OPENBLAS_NUM_THREADS="2",
                            CUDA_CACHE_DISABLE="1",HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",MPLBACKEND="Agg")
    env.update(CUDA_VISIBLE_DEVICES=q["measurement"]["measurement_device"]["uuid"],
               CUBLAS_WORKSPACE_CONFIG=":4096:8")
    with log.open("xb") as stream:
        launched = time.perf_counter()
        process = subprocess.Popen(command,stdout=stream,stderr=subprocess.STDOUT,env=env,start_new_session=True)
        try:
            exit_code = process.wait(timeout=timeout)
        except BaseException:
            if process.poll() is None:
                os.killpg(process.pid,signal.SIGTERM)
                try:
                    process.wait(timeout=grace)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid,signal.SIGKILL)
                    process.wait()
            raise
    require(exit_code == 0,f"unit failed: {job}, exit {exit_code}")
    return launched


def run(q, expected):
    before = preflight(q)
    m = q["measurement"]
    out = Path(q["output"])
    out.mkdir(mode=0o700)
    write_exclusive(out/"attempt.json",dict(request_sha256=expected,preflight=before,automatic_retry=False))
    receipt = dict(status="FAILED",request_sha256=expected,units=[],production_optimizer_updates=0)
    counts = Counter()
    try:
        with (out/"units.jsonl").open("x",encoding="utf-8",newline="\n") as journal:
            for fold in m["fold_order"]:
                budget = m["budget"]
                deadline = time.monotonic() + budget["planned_per_fold_hard_timeout_seconds"]
                for job in planned_jobs(m,fold):
                    name = f"unit_{len(receipt['units']):03d}"
                    path,log = out/(name+".jsonl"),out/(name+".log")
                    remaining = deadline-time.monotonic()
                    require(remaining>0 and shutil.disk_usage(out).free>=q["limits"]["disk_min_bytes"]
                            and host_memory()>=q["limits"]["host_available_min_bytes"]
                            and not smi("--query-compute-apps=pid"), "inter-unit resource guard")
                    launched = execute_unit(q,expected,job,path,log,remaining,budget["termination_grace_per_fold_seconds"])
                    row = validate_unit(path,m,job,int(before["gpu"]["total_mib"]))
                    require(log.stat().st_size < q["limits"]["unit_file_max_bytes"]
                            and path.stat().st_size < q["limits"]["unit_file_max_bytes"],"unit evidence size")
                    if row["phase"] == "COLD":
                        sample = json.loads(path.read_bytes().splitlines()[1])
                        row["process_launch_to_first_forward_ms"] = 1000*(sample["first_forward_end_perf"]-launched)
                        require(row["process_launch_to_first_forward_ms"] >= sample["first_forward_elapsed_from_entry_ms"],
                                "cross-process cold clock")
                    row.update(job=job, evidence=path.name, sha256=digest(path), log=log.name, log_sha256=digest(log))
                    receipt["units"].append(row)
                    journal.write(json.dumps(row,allow_nan=False)+"\n")
                    journal.flush()
                    os.fsync(journal.fileno())
                    counts[row["phase"],"warm"] += row["warm"]
                    counts[row["phase"],"timed"] += row["timed"]
        require({p:{k:counts[p,k] for k in ("warm","timed")} for p in PHASES} == m["call_budget_total"]
                and sum(x["updates"] for x in receipt["units"])==208,"full measurement budget")
        for fold in m["folds"].values():
            for pin in fold["checkpoints"].values():
                exact(pin)
        receipt.update(status="COMPLETE_PENDING_READONLY_AUDIT",isolated_optimizer_updates=208,
                       units_sha256=digest(out/"units.jsonl"),terminal_checkpoints_rehashed=8)
    except BaseException as error:
        receipt.update(error_type=type(error).__name__,error=str(error))
        raise
    finally:
        write_exclusive(out/"completion.json",receipt)


if __name__ == "__main__":
    require(len(sys.argv)==2,"supply the separately authorized final request SHA256")
    config,_ = request(sys.argv[1])
    run(config,sys.argv[1])
