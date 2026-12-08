"""Fold C M8 pair arm with strict readback of the audited T8-first mother."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import signal
import sys
import time
import types

STAGE = "/tmp/pv_mq_m8_c_way2lg_v1"
OUTPUT = "/home/jovyan/pv_mq_m8_c_way2lg_v1"
T_STAGE = "/tmp/pv_mq_t8_c_way2lg_v1"
T_OUTPUT = "/home/jovyan/pv_mq_t8_c_way2lg_v1"
ENTRY = "pv_mq_m8_c_train.py"
LAUNCH = "launch_pv_mq_m8_c_once.sh"
REQUEST = "PV_MQ_M8_C_request_v1.json"
IDENTITY = dict(variant="M8", fold="C", seed=2026120801)
NAMES = {"pair", "order", "rows", "exposure", "role", "readonly"}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_c(pin):
    path = Path(pin["path"])
    data = path.read_bytes()
    need(path.resolve(strict=True) == path and len(data) == pin["bytes"] and digest(data) == pin["sha256"],
         "T8_C shared entry identity")
    module = types.ModuleType("pv_mq_t_c_shared")
    module.__file__ = str(path)
    exec(compile(data, str(path), "exec"), vars(module))
    return module


def read_request(path, value, stage=STAGE, output=OUTPUT):
    need(path == Path(stage) / REQUEST and path.resolve(strict=True) == path and path.stat().st_size < 128*1024
         and re.fullmatch("[0-9a-f]{64}", value), "request syntax")
    data = path.read_bytes()
    need(digest(data) == value, "request SHA256")
    q = json.loads(data)
    need(q["schema"] == "PV_MQ_M8_C_NATIVE_3900_ONCE_V1" and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION"
         and q["stage"] == stage and q["output"] == output and q["run_identity"] == IDENTITY
         and q["ordered_arms"] == ["T8_C","M8_C"] and q["steps"] == 3900 and q["epochs"] == 100
         and q["batch_size"] == 8 and q["training_exposures"] == 31200 and q["dropped_positions"] == 300
         and q["automatic_retry"] is False and set(q["controls"]) == NAMES and set(q["payload"]) == {ENTRY,LAUNCH}
         and q["limits"]["wall_s"] == 7200, "frozen M8_C scope")
    return q


def validate_bindings(q, exact):
    for name, pin in q["payload"].items():
        need(Path(pin["path"]) == Path(q["stage"]) / name, "M8 payload path")
        exact(pin)
    for pin in q["controls"].values():
        need(Path(pin["path"]).parent == Path(T_STAGE), "reuse only installed C controls")
        exact(pin)


def preflight(q):
    c = load_c(q["t8_c_entry"])
    # Isolate the two stage directories while preserving the approved C data,
    # dependency, disk, device and resource checks in the reused entry.
    check = types.FunctionType(c.preflight.__code__, {**vars(c), "payload": validate_bindings})
    p0, old, life, native, out, controls, pins, manifest, readiness = check(q)
    life.IDENTITY = IDENTITY.copy()
    pair = json.loads(p0.exact(q["t8_pair_receipt"]).read_bytes())
    need(Path(q["t8_pair_receipt"]["path"]).parent == Path(q["stage"])
         and pair["status"] == "T8_C_FORMAL_READONLY_FREEZE_AUDIT_PASS"
         and pair["shared_m8_initial"] == q["m8_initial"] and pair["rng_start"] == q["expected_start_rng"]
         and pair["order_file_sha256"] == q["controls"]["order"]["sha256"]
         and pair["pair_contract_sha256"] == q["controls"]["pair"]["sha256"]
         and pair["common_ledger_sha256"] == q["initial_state"]["common_ledger_sha256"]
         and pair["full_batches_matched"] == 3900 and pair["exposures"] == 31200 and pair["dropped"] == 300,
         "frozen T8_C pairing evidence")
    need(q["m8_initial"]["path"] == T_OUTPUT + "/shared_m8_initial.pth", "exact T8_C mother path")
    p0.exact(q["m8_initial"])
    return c, p0, old, life, native, out, controls, pins, manifest, readiness


def initialize_m8(torch, c, life, p0, model, helper, out, q):
    exp = q["initial_state"]
    state = exp["expected_per_arm_sha256"]["M8"]
    binding = q["m8_initial"]
    c.load_mother(torch, life, model, helper, binding, state)
    common = p0.complementary(p0.state(model, helper.tensor_sha))
    need(digest(json.dumps(common,sort_keys=True,separators=(",",":")).encode()) == exp["common_ledger_sha256"],
         "reloaded common tensor ledger")
    snap = c.save_state(torch, life, out, model, helper, IDENTITY, state, "initial_state")
    need(life.file_sha(Path(binding["path"])) == binding["sha256"], "source mother immutable")
    return snap


def run(q, bound, request_sha):
    import resource

    c, p0, old, life, native, out, controls, pins, manifest, readiness = bound
    out.mkdir(mode=0o700)
    since = time.monotonic()

    def deadline(_sig, _frame):
        raise TimeoutError("Fold C M8 training wall limit")

    signal.signal(signal.SIGTERM, deadline)
    try:
        for name in ("tmp","cache","triton","mpl","hf"):
            (out/name).mkdir(mode=0o700)
        os.environ.update(CUDA_VISIBLE_DEVICES=q["device"]["uuid"], CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", MPLBACKEND="Agg",
                          OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", TMPDIR=str(out/"tmp"),
                          XDG_CACHE_HOME=str(out/"cache"), TRITON_CACHE_DIR=str(out/"triton"),
                          MPLCONFIGDIR=str(out/"mpl"), HF_HOME=str(out/"hf"))
        paths = {Path(r["remote_path"]) for r in pins.values()} | {Path(q["m8_initial"]["path"])}
        sys.addaudithook(c.file_guard(out, paths))
        torch, np, helper, mods, builder, _, backend = c.prepare_modules(p0,native,Path(q["stage"]),old)
        need(torch.cuda.is_available() and torch.cuda.device_count() == 1, "one GPU")
        torch.cuda.set_device(0)
        helper.configure_numeric(torch)
        model, proof = mods["oasg_entry"].construct(c.CONSTRUCTION, builder, native["initialization"], np=np,
            prime=mods["prime_entry"], seeded=mods["prime_seeded_parent"], lqi=mods["lqi_factory"], scq=mods["scq_factory"])
        helper.validate_model(model)
        need(proof == q["initial_state"]["construction"], "C seeded shell")
        snapshot = initialize_m8(torch,c,life,p0,model,helper,out,q)
        life.emit(out/"startup.json", dict(request_sha256=request_sha, construction=proof,
                  initial_file_sha256=snapshot["sha256"], training_initial=snapshot, reused_m8_initial=q["m8_initial"],
                  readiness=readiness, backend=backend, replacement_count=0))
        runtime = mods["training_runtime"]
        order = controls["order"]
        rows = [manifest[cid] for cid in order["case_ids"]]
        dataset = life.dataset_type(runtime)(native["data_root"],rows,sorted({r["source_id"] for r in rows}),pins)

        class Resources:
            def check(self):
                need(time.monotonic()-since < q["limits"]["wall_s"]
                     and torch.cuda.max_memory_reserved() <= q["limits"]["peak_reserved_bytes"]
                     and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024 <= q["limits"]["max_rss_bytes"],
                     "training resource bound")

            def before_step(self, step):
                self.check()
                if step == 0:
                    actual = life.verify_paired_rng(torch,np,q["cpu_rng_reference"],q["expected_start_rng"],True)
                    life.emit(out/"training_start_rng.json", actual)
                    need(life.rng(torch,np,True) == actual, "pre-forward RNG")

            def after_step(self, _step):
                self.check()

            def before_final(self):
                self.check()
                need(shutil.disk_usage(out).free >= 2**30
                     and life.file_sha(Path(q["m8_initial"]["path"])) == q["m8_initial"]["sha256"],
                     "final disk and immutable source mother")
                exp = controls["exposure"]["per_arm"]
                actual = json.loads((out/"exposure.json").read_bytes())
                need(actual["case"] == exp["by_case"] and actual["source"] == exp["by_source"]
                     and actual["dropped_case"] == {k:v for k,v in exp["dropped_by_case"].items() if v}, "C exposure")

            def after_final(self):
                self.check()

        def publish(temp, final):
            def validate(saved):
                need(saved["scq_prime_run_identity"] == IDENTITY and saved["updates"] == 3900
                     and saved["epoch"] == 99 and "pv_mq_rng" in saved, "terminal checkpoint")
            life.publish_checkpoint(torch,temp,final,validate)

        def final_rng():
            n = np.random.get_state()
            return dict(python=random.getstate(), numpy=(n[0],n[1].tolist(),n[2],n[3],n[4]),
                        torch_cpu=torch.get_rng_state(), torch_cuda=torch.cuda.get_rng_state(0))

        def claim(path):
            need(Path(path)==out and (out/"startup.json").is_file() and not (out/"metrics.jsonl").exists(), "fresh output")
            return out

        lifecycle = life.bind_lifecycle(runtime,publish,final_rng,claim)
        lifecycle(model,lambda e:runtime.make_loader(dataset,order,e),rows,order,out,device="cuda:0",
                  numeric_check=helper.assert_numeric,resources=Resources(),knn_enable=lambda:None,
                  state_fingerprint=helper.state_sha,run_identity=IDENTITY)
    except BaseException as err:
        life.emit(out/"worker_failure.json",dict(request_sha256=request_sha,error=f"{type(err).__name__}: {err}"))
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("request", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    q = read_request(args.request,args.sha256)
    bound = preflight(q)
    if args.preflight_only:
        print(json.dumps(bound[-1],sort_keys=True))
    else:
        run(q,bound,args.sha256)


if __name__ == "__main__":
    main()
