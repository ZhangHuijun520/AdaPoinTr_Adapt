"""Single-use Fold D T8 worker using the frozen historical training lifecycle."""
import argparse
import ast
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

IDENTITY = dict(variant="T8", fold="D", seed=2026120801)
NAMES = {"pair", "order", "rows", "exposure", "role", "readonly", "m8_pair"}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def file_sha(path):
    value = hashlib.sha256()
    with path.open("rb") as f:
        for piece in iter(lambda: f.read(1024*1024), b""):
            value.update(piece)
    return value.hexdigest()


def exact(record):
    path = Path(record["path"])
    need(path.is_absolute() and path.resolve(strict=True) == path and path.is_file()
         and path.stat().st_size == record["bytes"] and file_sha(path) == record["sha256"],
         f"binding: {path}")
    return path


def emit(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def rng(torch, np, cuda):
    py = random.getstate()
    n = np.random.get_state()
    return dict(python_state_sha256=digest(repr(py).encode("ascii")),
                numpy_mt19937_key_sha256=digest(n[1].astype("<u4").tobytes()),
                numpy_state_meta=[n[0], n[2], n[3], n[4]],
                torch_cpu_state_sha256=digest(torch.get_rng_state().numpy().tobytes()),
                torch_cuda_state_sha256=digest(torch.cuda.get_rng_state(0).cpu().numpy().tobytes()) if cuda else None)


def seed_start(torch, np, cpu_reference, cuda):
    seed = IDENTITY["seed"]
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if cuda:
        torch.cuda.manual_seed_all(seed)
    result = rng(torch, np, cuda)
    need(all(result[k] == v for k,v in cpu_reference.items())
         and result["numpy_state_meta"] == ["MT19937", 624, 0, 0.]
         and (not cuda or torch.cuda.initial_seed() == seed), "paired start RNG")
    return result


def publish_checkpoint(torch, temp, final, validate):
    # Validate the exact serialized bytes before publication and forbid replacement.
    sha = file_sha(temp)
    with temp.open("r+b") as stream:
        os.fsync(stream.fileno())
        payload = torch.load(stream, map_location="cpu", weights_only=True)
    validate(payload)
    del payload
    if os.name == "nt":
        os.rename(temp, final)  # Windows rename rejects an existing destination.
    else:
        os.link(temp, final, follow_symlinks=False)
        temp.unlink()
    need(file_sha(final) == sha, "checkpoint post-publication hash")
    return sha


def save_initial(torch, out, model, state_sha, expected):
    temp, final = out / "initial_state.partial", out / "initial_state.pth"
    with temp.open("xb") as stream:
        torch.save({"base_model": model.state_dict(), "run_identity": IDENTITY}, stream)

    def verify(payload):
        need(payload["run_identity"] == IDENTITY, "initial file identity")
        model.load_state_dict(payload["base_model"], strict=True)
        need(state_sha(model) == expected, "initial state round trip")
    return publish_checkpoint(torch, temp, final, verify)


def bind_lifecycle(runtime, publish, final_rng, claim_output):
    original = runtime.train_lifecycle
    source = Path(original.__code__.co_filename)
    [node] = [n for n in ast.parse(source.read_bytes()).body
              if isinstance(n, ast.FunctionDef) and n.name == "train_lifecycle"]
    guard = node.body[1]
    need(isinstance(guard, ast.Expr) and isinstance(guard.value, ast.Call)
         and guard.value.args[-1].value == "SCQ-PRIME runtime identity", "historical identity guard")
    node.body[1] = ast.copy_location(ast.parse("_identity(run_identity)").body[0], guard)
    [block] = [n for n in node.body if isinstance(n, ast.Try)]
    [index] = [i for i,n in enumerate(block.body) if isinstance(n, ast.Assign)
               and ast.dump(n) == ast.dump(ast.parse("final = out / 'ckpt-last.pth'").body[0])]
    checkpoint = block.body[index+1]
    [save] = checkpoint.body
    payload = save.value.args[0]
    need(isinstance(payload, ast.Dict), "historical checkpoint dictionary")
    payload.keys.append(ast.Constant("pv_mq_rng"))
    payload.values.append(ast.parse("_final_rng()", mode="eval").body)
    checkpoint.items[0].context_expr.func.value = ast.Name(id="_temp", ctx=ast.Load())
    block.body.insert(index+1, ast.parse("_temp = out / 'ckpt-last.partial'").body[0])
    block.body.insert(index+3, ast.parse("_publish(_temp, final)").body[0])
    def validate_identity(value):
        need(value == IDENTITY, "PV-MQ training identity")
    scope = dict(vars(runtime), _identity=validate_identity, _publish=publish,
                 _final_rng=final_rng, claim_output=claim_output)
    exec(compile(ast.fix_missing_locations(ast.Module([node], [])), str(source), "exec"), scope)
    return scope[node.name]


def dataset_type(runtime):
    class Dataset(runtime.BCSPDataset):
        def __init__(self, data_root, rows, sources, pins):
            super().__init__(data_root, rows, sources, 8192)
            self.pins = pins

        def __getitem__(self, i):
            x, y, case, source = super().__getitem__(i)
            row = self.pins[case]
            need(source == row["source_id"] and digest(x.numpy().tobytes()) == row["d8_row_bytes_sha256"]
                 and digest(y.numpy().tobytes()) == row["g8_row_bytes_sha256"], f"training row bytes: {case}")
            return x, y, case, source
    return Dataset


def preflight(q):
    w = exact(q["p0_worker"])
    p0 = types.ModuleType("pv_mq_p0_frozen_worker")
    p0.__file__ = str(w)
    exec(compile(w.read_bytes(), str(w), "exec", dont_inherit=True), vars(p0))
    old = json.loads(exact(q["p0_request"]).read_bytes())
    need(all(q[k] == old[k] for k in ("device","hostname","uid","python","parent_devices","batch","historical_train_request")),
         "P0 inheritance")
    stage = Path(q["stage"])
    need(set(q["controls"]) == NAMES and all(Path(v["path"]).parent == stage for v in q["controls"].values()),
         "stage controls")
    controls = {k:json.loads(exact(v).read_bytes()) for k,v in q["controls"].items()}
    for k in ("rows","order","exposure","role"):
        need(controls["pair"]["inputs"][k+"_sha256"] == q["controls"][k]["sha256"], k)
    need(controls["readonly"]["pair_contract_sha256"] == q["controls"]["pair"]["sha256"]
         and controls["role"]["status"] == "ROLE_CONFIRMED", "role and remote evidence")
    paired = controls["m8_pair"]
    need(paired["status"]=="T8_D_PAIR_BINDINGS_READY_EXECUTION_REQUEST_PENDING"
         and paired["load_common_from"]==q["m8_initial"]
         and paired["expected_start_rng"]==q["m8_start_rng"]
         and paired["order_file_sha256"]==q["controls"]["order"]["sha256"]
         and paired["common_ledger_sha256"]==controls["pair"]["initial_state"]["common_ledger_sha256"]
         and paired["steps"]==3900 and paired["exposures"]==31200 and paired["dropped"]==300,
         "M8 paired freeze binding")
    exact(q["m8_initial"])
    native, out, readiness = p0.inspect_request(q, stage)
    p0.exact(old["payload"]["attention_8k.py"])
    manifest = {r["case_id"]:r for line in exact(native["point_manifest"]).read_bytes().splitlines()
                if (r:=json.loads(line))["case_id"] in controls["order"]["case_ids"]}
    pins = {r["case_id"]:r for r in controls["rows"]}
    need(list(pins) == controls["order"]["case_ids"] and set(pins) == set(manifest) and len(pins) == 315,
         "exact training roster")
    for cid,r in pins.items():
        historical = manifest[cid]
        need(r["remote_path"] == str(Path(native["data_root"]) / historical["point_path"])
             and r["sha256"] == historical["sha256"] and r["g8_row_bytes_sha256"] == historical["target_array_sha256"], cid)
        exact(dict(path=r["remote_path"], bytes=r["bytes"], sha256=r["sha256"]))
    return p0, old, native, out, readiness, controls, manifest, pins


def install_paired_initial(torch, model, binding, helper, p0, attention, expected):
    path = exact(binding)
    with path.open("rb") as stream:
        saved = torch.load(stream, map_location="cpu", weights_only=True)
    need(saved["run_identity"] == {**IDENTITY, "variant": "M8"}
         and len(saved["base_model"]) == binding["state_keys"], "M8 initial checkpoint identity")
    model.load_state_dict(saved["base_model"], strict=True)
    need(helper.state_sha(model) == binding["independently_recomputed_state_sha256"], "M8 state readback")
    before = p0.complementary(p0.state(model, helper.tensor_sha))
    need(digest(json.dumps(before,sort_keys=True,separators=(",",":")).encode()) ==
         expected["common_ledger_sha256"], "paired common ledger")
    old = dict(model.named_modules())
    cpu_rng = torch.get_rng_state().clone()
    attention.attention_arm(model)
    after = dict(model.named_modules())
    excluded = lambda name: any(name==prefix or name.startswith(prefix+".") for prefix in p0.PREFIXES)
    need({k:v for k,v in old.items() if not excluded(k)} == {k:v for k,v in after.items() if not excluded(k)}
         and len(p0.PREFIXES)==len(set(p0.PREFIXES))==22
         and all(old[k] is not after[k] and type(after[k]) is attention.SDPA
                 and after[k].causal==k.endswith(".cond_ssm") for k in p0.PREFIXES)
         and before==p0.complementary(p0.state(model,helper.tensor_sha))
         and torch.equal(cpu_rng,torch.get_rng_state()), "22 replacements and shared state/RNG")
    value = helper.state_sha(model)
    need(value == expected["expected_per_arm_sha256"]["T8"], "T8 expected initial state")
    return value


def verify_paired_rng(torch, np, reference, expected, cuda):
    result = seed_start(torch,np,reference,cuda)
    if not cuda:
        expected = {**expected,"torch_cuda_state_sha256":None}
    need(result==expected,"M8/T8 starting RNG mismatch")
    return result


def run(q, bound, request_sha):
    import resource

    p0, old, native, out, readiness, controls, manifest, pins = bound
    out.mkdir(mode=0o700)
    since = time.monotonic()
    def deadline(_signum, _frame):
        raise TimeoutError("training wall limit")
    signal.signal(signal.SIGTERM, deadline)
    try:
        for name in ("tmp","cache","triton","mpl","hf"):
            (out/name).mkdir(mode=0o700)
        os.environ.update(CUDA_VISIBLE_DEVICES=q["device"]["uuid"], CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", MPLBACKEND="Agg",
                          OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", TMPDIR=str(out/"tmp"),
                          XDG_CACHE_HOME=str(out/"cache"), TRITON_CACHE_DIR=str(out/"triton"),
                          MPLCONFIGDIR=str(out/"mpl"), HF_HOME=str(out/"hf"))
        allowed = {Path(r["remote_path"]) for r in pins.values()}
        allowed.add(Path(q["m8_initial"]["path"]))
        owned = {out/name for name in ("initial_state.partial","initial_state.pth","ckpt-last.partial","ckpt-last.pth")}
        def guard(event, args):
            if event == "open" and not isinstance(args[0], int):
                path = Path(os.fsdecode(args[0])).absolute()
                real = path.resolve()
                if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC):
                    need(out in real.parents, f"write outside output: {path}")
                if path.suffix.lower() in {".npz",".npy",".pt",".pth",".ckpt",".nrrd",".nii",".ply",".stl",".safetensors"} or path.name.endswith(".nii.gz"):
                    need(path == real and path in (allowed | owned), f"array outside authorized scope: {path}")
        sys.addaudithook(guard)
        torch, np, helper, mods, builder, attention, backend = p0.prepare_modules(native, Path(q["stage"]), old)
        need(torch.cuda.is_available() and torch.cuda.device_count() == 1, "single GPU")
        torch.cuda.set_device(0)
        helper.configure_numeric(torch)
        model, construction = mods["oasg_entry"].construct(dict(variant="A", fold="D", seed=IDENTITY["seed"]),
            builder, native["initialization"], np=np, prime=mods["prime_entry"], seeded=mods["prime_seeded_parent"],
            lqi=mods["lqi_factory"], scq=mods["scq_factory"])
        helper.validate_model(model)
        pair = controls["pair"]
        need(construction == pair["initial_state"]["construction"], "shared native shell construction")
        expected = install_paired_initial(torch,model,q["m8_initial"],helper,p0,attention,pair["initial_state"])
        initial_sha = save_initial(torch, out, model, helper.state_sha, expected)
        emit(out/"startup.json", dict(request_sha256=request_sha, initial_file_sha256=initial_sha,
                                      construction=construction, readiness=readiness, backend=backend,
                                      m8_initial_sha256=q["m8_initial"]["sha256"],replacement_count=22))
        runtime = mods["training_runtime"]
        order = controls["order"]
        rows = [manifest[cid] for cid in order["case_ids"]]
        dataset = dataset_type(runtime)(native["data_root"], rows, sorted({r["source_id"] for r in rows}), pins)
        reference = pair["rng"]["cpu_reference"]

        class Resources:
            def check(self):
                need(time.monotonic()-since < q["limits"]["wall_s"]
                     and torch.cuda.max_memory_reserved() <= q["limits"]["peak_reserved_bytes"]
                     and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024 <= q["limits"]["max_rss_bytes"],
                     "wall/memory guard")
            def before_step(self, step):
                self.check()
                if step == 0:
                    result = verify_paired_rng(torch,np,reference,q["m8_start_rng"],True)
                    emit(out/"training_start_rng.json", result)
                    need(rng(torch,np,True)==result,"RNG before first forward")
            def after_step(self, step):
                self.check()
            def before_final(self):
                self.check()
                need(shutil.disk_usage(out).free >= 2**30, "final checkpoint space")
                expected_exposure = controls["exposure"]["per_arm"]
                actual = json.loads((out/"exposure.json").read_bytes())
                need(actual["case"] == expected_exposure["by_case"] and actual["source"] == expected_exposure["by_source"]
                     and {k:v for k,v in expected_exposure["dropped_by_case"].items() if v} == actual["dropped_case"],
                     "full exposure contract")
            def after_final(self):
                self.check()

        def publish(temp, final):
            def validate(saved):
                need(saved["scq_prime_run_identity"] == IDENTITY and saved["updates"] == 3900
                     and saved["epoch"] == 99 and "pv_mq_rng" in saved, "final checkpoint schema")
            publish_checkpoint(torch,temp,final,validate)

        def final_rng():
            n = np.random.get_state()
            return dict(python=random.getstate(), numpy=(n[0],n[1].tolist(),n[2],n[3],n[4]),
                        torch_cpu=torch.get_rng_state(), torch_cuda=torch.cuda.get_rng_state(0))

        def claim(path):
            need(Path(path) == out and (out/"startup.json").is_file() and not (out/"metrics.jsonl").exists(),
                 "owned fresh training output")
            return out

        lifecycle = bind_lifecycle(runtime,publish,final_rng,claim)
        lifecycle(model,lambda e:runtime.make_loader(dataset,order,e),rows,order,out,device="cuda:0",
                  numeric_check=helper.assert_numeric,resources=Resources(),knn_enable=lambda:None,
                  state_fingerprint=helper.state_sha,run_identity=IDENTITY)
    except BaseException as error:
        emit(out/"worker_failure.json",dict(request_sha256=request_sha,error=f"{type(error).__name__}: {error}"))
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("request",type=Path)
    parser.add_argument("sha256")
    parser.add_argument("--preflight-only",action="store_true")
    a = parser.parse_args()
    need(re.fullmatch("[0-9a-f]{64}",a.sha256) and a.request.resolve(strict=True)==a.request
         and a.request.stat().st_size <= 128*1024, "request syntax")
    raw = a.request.read_bytes()
    need(digest(raw) == a.sha256, "request SHA256")
    q = json.loads(raw)
    need(q["status"] == "PENDING_EXPLICIT_AUTHORIZATION" and q["run_identity"] == IDENTITY
         and q["steps"] == 3900 and q["automatic_retry"] is False
         and str(a.request.parent) == q["stage"], "request scope")
    bound = preflight(q)
    if a.preflight_only:
        print(json.dumps(bound[4],sort_keys=True))
    else:
        run(q,bound,a.sha256)
