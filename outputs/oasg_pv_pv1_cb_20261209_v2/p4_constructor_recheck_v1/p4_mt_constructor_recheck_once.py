"""PV1-CB P4 CPU constructor and terminal-state recheck, with no model forward."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
REQUEST = "PV1_CB_P4_MT_constructor_recheck_request_v1.json"
ARMS = ("M8", "T8")
FOLDS = ("D", "C")
EXPECTED = dict(construct=4, checkpoint_load=4, forward=0, backward=0, optimizer_step=0, cuda_contexts=0)
MARK = "PV1_CB_P4_CONSTRUCTOR="


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact(record):
    p = Path(record["path"])
    require(p.resolve(strict=True) == p and p.is_file() and p.stat().st_size == record["bytes"], str(p))
    h = sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    require(h.hexdigest() == record["sha256"], f"SHA256: {p}")
    return p


def source(name, record):
    p = exact(record)
    require(name not in sys.modules, f"namespace occupied: {name}")
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


def rebound(old, change):
    require(change["json_path"] == ["payload", "attention_8k.py"], "single authorized JSON path")
    original, replacement = change["original"], change["replacement"]
    require(old["payload"]["attention_8k.py"] == original, "historical Attention pin")
    require(set(original) == set(replacement) == {"path", "bytes", "sha256"}
            and all(original[k] == replacement[k] for k in ("bytes", "sha256"))
            and original["path"] != replacement["path"], "path-only rebind")
    return old | {"payload": old["payload"] | {"attention_8k.py": replacement}}


def construct_arm(fold, arm, q, spec, env, native):
    torch, np, helper, mods, builder, attention, _ = env
    helper.configure_numeric(torch)
    identity = dict(variant="A", fold=fold, seed=q["seed"])
    model, proof = mods["oasg_entry"].construct(identity, builder, native["initialization"], np=np,
        prime=mods["prime_entry"], seeded=mods["prime_seeded_parent"],
        lqi=mods["lqi_factory"], scq=mods["scq_factory"])
    require(proof == spec["construction"], "historical OASG construction identity")
    helper.validate_model(model)
    sites = env_mixers(model, attention, spec["mixer_paths"])
    mamba_types = [type(m).__module__ + "." + type(m).__name__ for m in sites]
    require(all(x.startswith("mamba_ssm.") for x in mamba_types), "original Mamba mixer type")
    unchanged = attention.common_digest(model)
    if arm == "T8":
        require(attention.attention_arm(model) == unchanged and attention.common_digest(model) == unchanged,
                "T8 common state")
        selected = env_mixers(model, attention, spec["mixer_paths"])
        for name, before, after in zip(spec["mixer_paths"], sites, selected, strict=True):
            require(type(after) is attention.SDPA and after is not before
                    and after.causal == name.endswith(".cond_ssm"), "T8 mixer or mask identity")
        del selected
    del sites
    rec = spec["checkpoints"][arm]
    path = exact(rec)
    with path.open("rb") as f:
        weights = torch.load(f, map_location="cpu", weights_only=True)
    require((weights["epoch"], weights["updates"]) == (99, 3900)
            and weights["scq_prime_run_identity"] == dict(variant=arm, fold=fold, seed=q["seed"])
            and weights["stage"] == "BCSP_INPUT_DENSITY_V1", "terminal checkpoint metadata")
    model.load_state_dict(weights["base_model"], strict=True)
    require(helper.state_sha(model) == rec["state_sha256"], "terminal effective state")
    states = weights["optimizer"]["state"]
    require(len(states) == rec["optimizer_slots"]
            and all(int(s["step"]) == 3900 and s["exp_avg"].device.type == "cpu"
                    and s["exp_avg_sq"].device.type == "cpu" for s in states.values()), "terminal AdamW metadata")
    require(all(x.device.type == "cpu" for x in tuple(model.parameters()) + tuple(model.buffers()))
            and not torch.cuda.is_initialized(), "CPU-only construction")
    return dict(fold=fold, arm=arm, checkpoint_sha256=rec["sha256"], state_sha256=rec["state_sha256"],
                optimizer_slots=len(states), optimizer_step=3900, construction=proof, mixer_sites=len(mamba_types),
                attention_replacements=22 if arm == "T8" else 0, causal_sites=8 if arm == "T8" else 0,
                non_mixer_preload_sha256=unchanged, strict_load=True,
                counts=dict(construct=1, checkpoint_load=1, forward=0, backward=0, optimizer_step=0, cuda_contexts=0))


def env_mixers(model, attention, paths):
    result = tuple(model.get_submodule(p) for p in paths)
    require(len(result) == len({id(m) for m in result}) == 22 and result == attention.mixers(model),
            "exact mixer slots")
    return result


def child(fold, q):
    spec = q["folds"][fold]
    p0 = source("p4_historical_p0", q["helpers"]["p0_worker"])
    old = json.loads(exact(q["helpers"]["historical_request"]).read_bytes())
    amended = rebound(old, q["attention_pin_change"])
    exact(q["attention_pin_change"]["replacement"])
    native = json.loads(exact(spec["native_request"]).read_bytes())
    sys.path[:0] = [spec["provider_root"], native["site_packages"]]
    import torch
    torch.set_num_threads(2)
    with patch("torch.utils.cpp_extension.load", side_effect=RuntimeError("JIT prohibited")):
        if fold == "D":
            env = p0.prepare_modules(native, HERE, amended)
        else:
            f = source("p4_historical_c_adapter", q["helpers"]["foldc_adapter"])
            env = f.prepare_modules(p0, native, HERE, amended)
    _, _, _, _, _, _, backend = env
    require(backend["native_paths"] == spec["native_binary_paths"] and not backend["cuda_initialized"]
            and torch.nn.functional.scaled_dot_product_attention is not None
            and torch.cdist is not None, "operator and SDPA/cdist identity")
    rows = [construct_arm(fold, arm, q, spec, env, native) for arm in ARMS]
    require(rows[0]["non_mixer_preload_sha256"] == rows[1]["non_mixer_preload_sha256"], "paired construction")
    print(MARK + json.dumps(dict(fold=fold, rows=rows, backend=backend), allow_nan=False), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sha256")
    parser.add_argument("--child", choices=FOLDS)
    args = parser.parse_args()
    raw = (HERE/REQUEST).read_bytes()
    require(sha256(raw).hexdigest() == args.sha256, "request SHA256")
    q = json.loads(raw)
    require((q["schema"],q["host"],q["root"]) == ("PV1_CB_P4_MT_CONSTRUCTOR_RECHECK_V1",socket.gethostname(),str(HERE)),
            "request and host identity")
    require(q["counts"] == EXPECTED and q["automatic_retry"] is False and sys.flags.isolated
            and sys.flags.no_site and sys.dont_write_bytecode, "scope and isolated interpreter")
    require(set(q["folds"]) == set(FOLDS) and all(set(x["checkpoints"]) == set(ARMS) for x in q["folds"].values()),
            "four terminal runs")
    require(Path(sys.executable).resolve() == exact(q["python"]) and exact(q["entry"]) == Path(__file__),
            "interpreter and entry")
    gpu = subprocess.check_output(["nvidia-smi","--query-gpu=uuid,driver_version","--format=csv,noheader,nounits"],
                                  text=True, timeout=7).strip().split(", ")
    require(gpu == q["gpu"], "same device identity")
    for x in (*q["helpers"].values(),q["attention_pin_change"]["replacement"],*q["reused_assets"]):
        exact(x)
    if args.child:
        child(args.child, q)
        return
    for f in FOLDS:
        for a in ARMS:
            exact(q["folds"][f]["checkpoints"][a])
    child_env = os.environ | {k:"2" for k in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS")}
    child_env.update(MPLBACKEND="Agg",HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",CUDA_CACHE_DISABLE="1")
    seen = []
    for fold in FOLDS:
        r = subprocess.run([sys.executable,"-I","-S","-B",str(Path(__file__)),args.sha256,"--child",fold],
                           timeout=q["per_fold_timeout_s"], env=child_env, capture_output=True, text=True)
        if r.returncode:
            sys.stderr.write(r.stderr[-8000:])
            raise RuntimeError(f"Fold {fold} constructor process failed with exit code {r.returncode}")
        rows = [json.loads(x[len(MARK):]) for x in r.stdout.splitlines() if x.startswith(MARK)]
        require(len(rows) == 1 and rows[0]["fold"] == fold, "fold evidence")
        seen.append(rows[0])
    counts = Counter()
    for f in seen:
        for a in f["rows"]:
            counts.update(a["counts"])
    require(dict(counts) == EXPECTED, "actual count")
    print(MARK + json.dumps(dict(status="COMPLETE_PENDING_READONLY_AUDIT",request_sha256=args.sha256,
                                  results=seen,counts=dict(counts)), allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
