"""Fold C T8-first training with a frozen pre-replacement M8 mother."""

import argparse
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

STAGE = "/tmp/pv_mq_t8_c_way2lg_v1"
OUTPUT = "/home/jovyan/pv_mq_t8_c_way2lg_v1"
REQUEST = "PV_MQ_T8_C_request_v1.json"
ENTRY = "pv_mq_t8_c_train.py"
LAUNCH = "launch_pv_mq_t8_c_once.sh"
SEED = 2026120801
IDENTITY = dict(variant="T8", fold="C", seed=SEED)
MOTHER = dict(variant="M8", fold="C", seed=SEED)
CONSTRUCTION = dict(variant="A", fold="C", seed=SEED)
C_LEGACY_B = "5b1ed06363b06747b464810b52e316468d0b3eaffbe7f2eeab92c42557f72b7b"
NEW_B = "48d7bf2f71ec7f2b163216183e58d300cc9aebc85a54228a8a2fd1919f4fd03b"
NAMES = {"pair", "order", "rows", "exposure", "role", "readonly"}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    import hashlib
    return hashlib.sha256(raw).hexdigest()


def load_exact(pin, name):
    path = Path(pin["path"])
    need(path.resolve(strict=True) == path and path.is_file() and path.stat().st_size == pin["bytes"], str(path))
    raw = path.read_bytes()
    need(digest(raw) == pin["sha256"], f"source SHA256: {path}")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), vars(module))
    return module


def bind_seed(p0, module, role):
    # PRIME's seed adapters are unchanged. The Fold C wrapper historically
    # asserted the old seed-1 parent digest. Keep the digest gate with the new pin.
    if role != "oasg_entry":
        return p0.bind_seed(module, role)
    need(module.TRAIN_SEED == 2026112101 and module.HISTORICAL_B_STATE == C_LEGACY_B, "Fold C historical seed")
    module.TRAIN_SEED = SEED
    module.HISTORICAL_B_STATE = NEW_B
    need(module.identity("A", "C", SEED) == CONSTRUCTION, "Fold C seed registration")
    return module


def prepare_modules(p0, native, stage, old):
    original = p0.bind_seed
    original_namespace = types.SimpleNamespace(bind_seed=original)
    p0.bind_seed = lambda module, role: bind_seed(original_namespace, module, role)
    try:
        return p0.prepare_modules(native, stage, old)
    finally:
        p0.bind_seed = original


def configure_lifecycle(module):
    need(module.IDENTITY == dict(variant="T8", fold="D", seed=SEED), "audited lifecycle source identity")
    module.IDENTITY = IDENTITY.copy()
    return module


def read_request(path, hashed, stage=STAGE, output=OUTPUT):
    need(path == Path(stage) / REQUEST and path.resolve(strict=True) == path
         and path.stat().st_size < 128 * 1024 and re.fullmatch("[0-9a-f]{64}", hashed), "request path/hash")
    content = path.read_bytes()
    need(digest(content) == hashed, "request SHA256")
    q = json.loads(content)
    need(q["schema"] == "PV_MQ_T8_C_FC_NATIVE_3900_ONCE_V1" and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION"
         and q["stage"] == stage and q["output"] == output and q["run_identity"] == IDENTITY
         and q["ordered_arms"] == ["T8_C", "M8_C"] and q["steps"] == 3900
         and q["epochs"] == 100 and q["batch_size"] == 8 and q["training_exposures"] == 31200
         and q["dropped_positions"] == 300 and q["automatic_retry"] is False
         and q["limits"]["wall_s"] == 7200 and set(q["controls"]) == NAMES
         and set(q["payload"]) == {ENTRY, LAUNCH}, "Fold C frozen training scope")
    return q


def payload(q, exact):
    for row in (*q["controls"].values(), *q["payload"].values()):
        need(Path(row["path"]).parent == Path(q["stage"]), "control path")
        exact(row)
    need(set(q["payload"]) == {ENTRY, LAUNCH} and all(q["payload"][n]["path"] == q["stage"] + "/" + n
                                                      for n in q["payload"]), "executable mapping")


def preflight(q):
    p0 = load_exact(q["p0_worker"], "pv_mq_p0_c_instances")
    old = json.loads(p0.exact(q["p0_request"]).read_bytes())
    lifecycle = configure_lifecycle(load_exact(q["lifecycle_source"], "pv_mq_c_runtime_adapter"))
    need(all(q[k] == old[k] for k in ("device", "hostname", "uid", "python", "parent_devices"))
         and old["payload"]["pv_mq_p0_once.py"] == q["p0_worker"], "shared audited runtime")
    payload(q, p0.exact)
    need(p0.exact(q["python"]) == Path(sys.executable).resolve() and sys.flags.isolated and sys.flags.no_site
         and sys.dont_write_bytecode, "isolated Python")
    controls = {k: json.loads(Path(v["path"]).read_bytes()) for k, v in q["controls"].items()}
    pair = controls["pair"]
    for name in ("role", "rows", "order", "exposure"):
        need(pair["rows"][name]["sha256"] == q["controls"][name]["sha256"], f"{name} lineage")
    need(controls["readonly"]["pair_contract_sha256"] == q["controls"]["pair"]["sha256"]
         and controls["readonly"]["training_rows_verified"] == 315
         and controls["readonly"]["development_rows_verified"] == 105
         and controls["role"]["same_D8_G8_bytes_as_D_role_receipt"] is True
         and pair["arms_in_execution_order"] == q["ordered_arms"], "readiness and Fold C data roles")
    native, assets = p0.collect_native_assets(q)
    need(native["run"]["fold"] == "C" and native["data_root"] == pair["C_data_root"]
         and native["implementation"]["oasg_entry"] == pair["C_entry"], "Fold C constructor and inputs")
    for row in [*assets, old["payload"]["attention_8k.py"], native["point_manifest"]]:
        p0.exact(row)
    ids = controls["order"]["case_ids"]
    pins = {r["case_id"]: r for r in controls["rows"]}
    manifest = {r["case_id"]: r for line in p0.exact(native["point_manifest"]).read_bytes().splitlines()
                if (r := json.loads(line))["case_id"] in pins}
    need(list(pins) == ids and set(manifest) == set(ids) and len(ids) == 315, "315 frozen rows")
    for cid, r in pins.items():
        h = manifest[cid]
        need(str(Path(native["data_root"]) / h["point_path"]) == r["remote_path"]
             and h["sha256"] == r["sha256"] and h["target_array_sha256"] == r["g8_row_bytes_sha256"], cid)
        p0.exact(dict(path=r["remote_path"], bytes=r["bytes"], sha256=r["sha256"]))
    out = Path(q["output"])
    parents = (Path(q["stage"]).parent, out.parent)
    need(not os.path.lexists(out) and Path(q["stage"]).resolve(strict=True) == Path(q["stage"])
         and all(p.resolve(strict=True) == p and shutil.disk_usage(p).free >= q["limits"]["min_disk_bytes"] for p in parents)
         and {str(p): p.stat().st_dev for p in parents} == q["parent_devices"], "new target and mounts")
    c = Path("/sys/fs/cgroup/memory")
    memory = int((c / "memory.limit_in_bytes").read_text()) - int((c / "memory.usage_in_bytes").read_text())
    gpu = p0.device(q)
    need(memory >= q["limits"]["min_host_available_bytes"], "host memory")
    return p0, old, lifecycle, native, out, controls, pins, manifest, dict(
        gpu=gpu, host_available_bytes=memory, training_input_count=len(pins), dependency_rows=len(assets))


def state_row(model, saved, helper, identity, state):
    need(saved["run_identity"] == identity and set(saved) == {"base_model", "run_identity"}, "initial checkpoint identity")
    model.load_state_dict(saved["base_model"], strict=True)
    need(helper.state_sha(model) == state, "strict initial state digest")


def save_state(torch, module, out, model, helper, identity, state, basename):
    temp, final = out / (basename + ".partial"), out / (basename + ".pth")
    need(helper.state_sha(model) == state, "pre-write initial state")
    with temp.open("xb") as stream:
        torch.save({"base_model": model.state_dict(), "run_identity": identity}, stream)
    value = module.publish_checkpoint(torch, temp, final,
        lambda saved: state_row(model, saved, helper, identity, state))
    return dict(path=str(final), bytes=final.stat().st_size, sha256=value, state_sha256=state, state_keys=len(model.state_dict()))


def load_mother(torch, module, model, helper, binding, expected):
    need(binding["state_sha256"] == expected, "mother-state contract")
    with module.exact(binding).open("rb") as stream:
        saved = torch.load(stream, map_location="cpu", weights_only=True)
    state_row(model, saved, helper, MOTHER, expected)
    need(len(model.state_dict()) == binding["state_keys"], "mother-state key count")


def initialize_t8(torch, module, p0, model, helper, attention, out, expected):
    mother = save_state(torch, module, out, model, helper, MOTHER,
                        expected["expected_per_arm_sha256"]["M8"], "shared_m8_initial")
    load_mother(torch, module, model, helper, mother, expected["expected_per_arm_sha256"]["M8"])
    # Reuse the proven strictly scoped module replacement, with Fold C identity.
    t8_sha = module.install_paired_initial(torch, model,
        {**mother, "independently_recomputed_state_sha256": mother["state_sha256"]},
        helper, p0, attention, expected)
    t8 = save_state(torch, module, out, model, helper, IDENTITY, t8_sha, "initial_state")
    need(module.file_sha(Path(mother["path"])) == mother["sha256"], "mother survived T8 replacement")
    return mother, t8


def file_guard(out, points):
    owned = {out / (base + suffix) for base in ("shared_m8_initial", "initial_state", "ckpt-last")
             for suffix in (".partial", ".pth")}
    arrays = {".npz", ".npy", ".pt", ".pth", ".ckpt", ".safetensors", ".nrrd", ".nii", ".ply", ".stl"}

    def guard(event, args):
        if event == "open" and not isinstance(args[0], int):
            path = Path(os.fsdecode(args[0])).absolute()
            resolved = path.resolve()
            flags = args[2]
            if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC):
                need(out in resolved.parents, "write outside owned training output")
            if path.suffix.lower() in arrays or path.name.endswith(".nii.gz"):
                need(path == resolved and (path in points or path in owned), f"array outside C training scope: {path}")

    return guard


def run(q, bound, request_sha):
    import resource

    p0, old, module, native, out, controls, pins, manifest, readiness = bound
    out.mkdir(mode=0o700)
    since = time.monotonic()

    def deadline(_sig, _frame):
        raise TimeoutError("Fold C training wall limit")

    signal.signal(signal.SIGTERM, deadline)
    try:
        for name in ("tmp", "cache", "triton", "mpl", "hf"):
            (out / name).mkdir(mode=0o700)
        os.environ.update(CUDA_VISIBLE_DEVICES=q["device"]["uuid"], CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", MPLBACKEND="Agg",
                          OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", TMPDIR=str(out / "tmp"),
                          XDG_CACHE_HOME=str(out / "cache"), TRITON_CACHE_DIR=str(out / "triton"),
                          MPLCONFIGDIR=str(out / "mpl"), HF_HOME=str(out / "hf"))
        sys.addaudithook(file_guard(out, {Path(r["remote_path"]) for r in pins.values()}))
        torch, np, helper, mods, builder, attention, backend = prepare_modules(p0, native, Path(q["stage"]), old)
        need(torch.cuda.is_available() and torch.cuda.device_count() == 1, "one GPU")
        torch.cuda.set_device(0)
        helper.configure_numeric(torch)
        model, proof = mods["oasg_entry"].construct(CONSTRUCTION, builder, native["initialization"], np=np,
            prime=mods["prime_entry"], seeded=mods["prime_seeded_parent"], lqi=mods["lqi_factory"], scq=mods["scq_factory"])
        helper.validate_model(model)
        init = q["initial_state"]
        need(proof == init["construction"], "C seeded shell construction")
        mother, t8 = initialize_t8(torch, module, p0, model, helper, attention, out, init)
        module.emit(out / "startup.json", dict(request_sha256=request_sha, construction=proof, initial_file_sha256=t8["sha256"],
                    shared_m8_initial=mother, training_initial=t8, replacement_count=22, readiness=readiness, backend=backend))
        runtime = mods["training_runtime"]
        order = controls["order"]
        rows = [manifest[cid] for cid in order["case_ids"]]
        dataset = module.dataset_type(runtime)(native["data_root"], rows, sorted({r["source_id"] for r in rows}), pins)

        class Resources:
            def check(self):
                need(time.monotonic() - since < q["limits"]["wall_s"]
                     and torch.cuda.max_memory_reserved() <= q["limits"]["peak_reserved_bytes"]
                     and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 <= q["limits"]["max_rss_bytes"],
                     "training resource bound")

            def before_step(self, step):
                self.check()
                if step == 0:
                    actual = module.verify_paired_rng(torch, np, q["cpu_rng_reference"], q["expected_start_rng"], True)
                    module.emit(out / "training_start_rng.json", actual)
                    need(module.rng(torch, np, True) == actual, "pre-forward RNG")

            def after_step(self, _step):
                self.check()

            def before_final(self):
                self.check()
                need(shutil.disk_usage(out).free >= 2**30 and module.file_sha(Path(mother["path"])) == mother["sha256"],
                     "final disk and immutable mother")
                e = controls["exposure"]["per_arm"]
                actual = json.loads((out / "exposure.json").read_bytes())
                need(actual["case"] == e["by_case"] and actual["source"] == e["by_source"]
                     and actual["dropped_case"] == {k: v for k, v in e["dropped_by_case"].items() if v}, "C exposure")

            def after_final(self):
                self.check()

        def publish(temp, final):
            def validate(saved):
                need(saved["scq_prime_run_identity"] == IDENTITY and saved["updates"] == 3900
                     and saved["epoch"] == 99 and "pv_mq_rng" in saved, "terminal checkpoint")
            module.publish_checkpoint(torch, temp, final, validate)

        def final_rng():
            n = np.random.get_state()
            return dict(python=random.getstate(), numpy=(n[0], n[1].tolist(), n[2], n[3], n[4]),
                        torch_cpu=torch.get_rng_state(), torch_cuda=torch.cuda.get_rng_state(0))

        def claim(path):
            need(Path(path) == out and (out / "startup.json").is_file() and not (out / "metrics.jsonl").exists(),
                 "fresh owned output")
            return out

        lifecycle = module.bind_lifecycle(runtime, publish, final_rng, claim)
        lifecycle(model, lambda e: runtime.make_loader(dataset, order, e), rows, order, out, device="cuda:0",
                  numeric_check=helper.assert_numeric, resources=Resources(), knn_enable=lambda: None,
                  state_fingerprint=helper.state_sha, run_identity=IDENTITY)
    except BaseException as err:
        module.emit(out / "worker_failure.json", dict(request_sha256=request_sha, error=f"{type(err).__name__}: {err}"))
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("request", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    q = read_request(args.request, args.sha256)
    bound = preflight(q)
    if args.preflight_only:
        print(json.dumps(bound[-1], sort_keys=True))
    else:
        run(q, bound, args.sha256)


if __name__ == "__main__":
    main()
