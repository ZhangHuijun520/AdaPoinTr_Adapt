"""Local PV-MQ CPU contract. No data-loader, CUDA, or optimizer update."""

import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import sys
from types import FunctionType, SimpleNamespace


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
J0 = HERE.parent / "j0_readonly_v1/PV_MQ_J0_asset_manifest_v1.json"
J0_SHA = "b84600f4c1488b9a67dc60e0f4e9b38e99ab57c35e5f43f47f40f966a8a219b9"
SEED = 2026120801
T_SEED = 2026120502
TOL = 1e-5
PREFIXES = tuple(
    f"base_model.encoder.blocks.blocks.{i}.attn.mixer" for i in range(6)
) + tuple(
    f"base_model.decoder.blocks.{i}.{kind}"
    for i in range(8) for kind in ("self_ssm", "cond_ssm")
)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_bound(record):
    path = Path(record["path"])
    raw = path.read_bytes()
    require(len(raw) == record["bytes"] and sha(raw) == record["sha256"], f"asset drift: {path}")
    return raw


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def extract_function(raw, path, name, namespace, edit=None):
    [node] = [item for item in ast.parse(raw).body if isinstance(item, ast.FunctionDef) and item.name == name]
    if edit:
        edit(node)
    scope = dict(namespace)
    exec(compile(ast.fix_missing_locations(ast.Module([node], [])), str(path), "exec"), scope)
    return scope[name]


def construct(assets, torch, np):
    fixture_path = ROOT / "outputs/scq_prime_entry_20261121_v1/test_scq_prime_entry_cpu_v1.py"
    snap = ROOT / "deliverables/cranial_bcsp_mamba_P1_20261106_v2/payload/parent_source_snapshot"
    bound = dict(assets)
    for relative in ("models/AdaPoinTr.py", "models/Transformer_utils.py",
                     "tools/bcsp_adapter.py", "extensions/chamfer_dist/__init__.py"):
        path = snap / relative
        raw = path.read_bytes()
        record = assets.get(f"parent_sources/{relative}")
        if record is not None:
            require(sha(raw) == record["sha256"], f"fixture parent source differs: {path}")
        bound[str(path)] = dict(path=str(path), bytes=len(raw), sha256=sha(raw))
    for record in bound.values():
        read_bound(record)

    fixture = load_module("pv_mq_old_cpu_fixture", fixture_path)
    for role, module in (
        ("prime_entry", fixture.entry), ("prime_seeded_parent", fixture.parent),
        ("scq_factory", fixture.scq), ("lqi_factory", fixture.scq.parent),
    ):
        require(sha(Path(module.__file__).read_bytes()) == assets[f"D/implementation/{role}"]["sha256"],
                f"loaded {role} differs")
    head = load_module("bcsp_oasg_head_v1", assets["D/implementation/oasg_head"]["path"])
    oasg = load_module("pv_mq_frozen_oasg", assets["D/implementation/oasg_entry"]["path"])
    attention = load_module("pv_mq_frozen_attention", assets["T_adapter"]["path"])
    for role, module_name in (("encoder", "bcsp_mamba_encoder_v1"),
                              ("lqi_decoder", "bcsp_lqi_decoder_v1"),
                              ("factory", "bcsp_p1_model_factory_v1"),
                              ("scq_residual", "bcsp_scq_residual_v1")):
        module_path = Path(sys.modules[module_name].__file__)
        require(sha(module_path.read_bytes()) == assets[f"D/implementation/{role}"]["sha256"],
                f"loaded {role} differs")

    # Extend the historical seed registration in private function namespaces.
    # The original constructors, parameter initialization rules and files stay intact.
    def seed_gate(node):
        gates = [item for item in ast.walk(node.body[0]) if isinstance(item, ast.Tuple)
                 and ast.literal_eval(item) == (2026112101, 2026112102)]
        [gate] = gates
        gate.elts.append(ast.Constant(SEED))

    seeded_record = assets["D/implementation/prime_seeded_parent"]
    seeded = SimpleNamespace(**vars(fixture.parent))
    seeded._build = extract_function(read_bound(seeded_record), seeded_record["path"], "_build",
                                    vars(fixture.parent), seed_gate)
    prime_identity = FunctionType(fixture.entry.identity.__code__,
                                  {**vars(fixture.entry), "SEEDS": (SEED,)})
    prime = SimpleNamespace(identity=prime_identity, construct=FunctionType(
        fixture.entry.construct.__code__, {**vars(fixture.entry), "identity": prime_identity},
        argdefs=fixture.entry.construct.__defaults__))
    prime.construct.__kwdefaults__ = fixture.entry.construct.__kwdefaults__
    oasg_identity = FunctionType(oasg.identity.__code__, {**vars(oasg), "TRAIN_SEED": SEED})
    oasg_construct = FunctionType(oasg.construct.__code__, {**vars(oasg), "identity": oasg_identity})
    oasg_construct.__kwdefaults__ = oasg.construct.__kwdefaults__

    legacy_builder, mixer = fixture.artificial_fixture()
    model, proof = oasg_construct(oasg_identity("A", "D", SEED), legacy_builder,
                                  {**assets["oasg_head_initializer"], "seed": head.HEAD_SEED},
                                  np=np, prime=prime, seeded=seeded, lqi=fixture.scq.parent,
                                  scq=fixture.scq, artificial_mixer=mixer)
    require(proof["run_identity"]["seed"] == SEED, "shared seed did not reach construction")
    return model, proof, attention, bound


def is_replaced(name):
    return any(name.startswith(path + ".") for path in PREFIXES)


def snapshot(model):
    parameters = dict(model.named_parameters(remove_duplicate=False))
    buffers = dict(model.named_buffers(remove_duplicate=False))
    require(not (parameters.keys() & buffers.keys()), "parameter/buffer identity overlap")
    result = {}
    for kind, values in (("parameter", parameters), ("buffer", buffers)):
        for name, value in values.items():
            raw = value.detach().contiguous().numpy().tobytes()
            result[name] = dict(kind=kind, persistent=name in model.state_dict() if kind == "buffer" else True,
                                shape=list(value.shape), dtype=str(value.dtype), bytes=len(raw),
                                sha256=sha(raw), requires_grad=value.requires_grad)
    require(set(model.state_dict()) <= result.keys(), "unexpected state_dict keys")
    return result


def compare_shared(before, after):
    common = {k: v for k, v in before.items() if not is_replaced(k)}
    candidate = {k: v for k, v in after.items() if not is_replaced(k)}
    require(common.keys() == candidate.keys(), f"shared key set drift: {common.keys() ^ candidate.keys()}")
    drift = [name for name in common if common[name] != candidate[name]]
    require(not drift, f"shared state drift: {drift}")
    return common


def optimizer_rows(assets, model):
    record = assets["D/implementation/training_runtime"]
    fn = extract_function(read_bound(record), record["path"], "optimizer_groups", {"require": require})
    groups, rows = fn(model)
    active = {id(p) for p in model.parameters() if p.requires_grad}
    require({id(p) for g in groups for p in g["params"]} == active, "optimizer membership")
    by_name = {r["name"]: r for r in rows}
    require(len(by_name) == len(active), "optimizer duplicate names")
    return by_name


def lifecycle_boundary(assets, model, arm):
    """Run the original lifecycle prologue with the new arm identity and stop at data validation."""
    class OrderBoundaryReached(Exception):
        pass

    def stop_at_order(plan, ids):
        require(plan == {"cpu_sentinel": True} and ids == ["synthetic"], "startup order boundary arguments")
        raise OrderBoundaryReached()

    def guard(variant, fold, seed):
        require(variant in ("M8", "T8") and fold == "D" and seed == SEED, "PV-MQ lifecycle identity")

    def bind(node):
        statement = node.body[1]
        require(isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)
                and statement.value.args[-1].value == "SCQ-PRIME runtime identity", "historical lifecycle guard")
        node.body[1] = ast.copy_location(ast.parse("_pv_mq_identity(**run_identity)").body[0], statement)

    record = assets["D/implementation/training_runtime"]
    run = extract_function(read_bound(record), record["path"], "train_lifecycle",
                           dict(_pv_mq_identity=guard, validate_order=stop_at_order), bind)
    rejected = False
    for seed in (SEED - 1, SEED):
        try:
            run(model, None, [{"case_id": "synthetic"}], {"cpu_sentinel": True}, None,
                device="cpu", numeric_check=None, resources=None, knn_enable=None,
                state_fingerprint=None, run_identity=dict(variant=arm, fold="D", seed=seed))
        except ValueError as error:
            require(seed != SEED and str(error) == "PV-MQ lifecycle identity", "wrong lifecycle rejection")
            rejected = True
        except OrderBoundaryReached:
            require(seed == SEED and rejected, "real lifecycle accepted invalid identity")
            return {"valid_reached_order_guard": True, "invalid_stopped_before_order_guard": True}
    raise RuntimeError("historical lifecycle did not reach the expected boundary")


def check_attention(torch, attention):
    gen = torch.Generator().manual_seed(508)
    x = torch.randn(1, 12, 384, generator=gen) * .25
    records = {}
    for causal in (False, True):
        module = attention.SDPA(causal).eval()
        y = module(x)
        q, k, v = torch.nn.functional.linear(x.double(), module.qkv.weight.double(),
                                               module.qkv.bias.double()).reshape(1, 12, 3, 6, 64).permute(
                                                   2, 0, 3, 1, 4).unbind()
        logits = (q @ k.transpose(-2, -1)) / 8
        if causal:
            logits = logits.masked_fill(torch.ones(12, 12, dtype=torch.bool).triu(1), -torch.inf)
        reference = torch.nn.functional.linear((logits.softmax(-1) @ v).transpose(1, 2).reshape(1, 12, 384),
                                                module.output.weight.double(), module.output.bias.double())
        diff = y.double() - reference
        max_abs = diff.abs().max().item()
        rel_l2 = (diff.norm() / reference.norm()).item()
        require(max_abs <= TOL and rel_l2 <= TOL, "explicit FP64 SDPA reference")
        records[str(causal)] = dict(max_abs=max_abs, rel_l2=rel_l2)
    return records


def check_mask(torch, model):
    gen = torch.Generator().manual_seed(995)
    pairs = torch.randn(1, 256, 2, 384, generator=gen) * .25
    base = pairs.flatten(1, 2)
    pivot = 19
    q_slot = 2 * pivot + 1
    results = []
    for path in (p for p in PREFIXES if p.endswith(".cond_ssm")):
        module = model.get_submodule(path)
        ref = module(base)
        differences = {}
        for label, slot in (("current_L", q_slot - 1), ("current_q", q_slot),
                            ("future_L", q_slot + 1), ("future_q", q_slot + 2)):
            sample = base.clone()
            sample[:, slot, 0] += 8
            if label.startswith("future"):
                sample[:, slot::2, 1] -= 4
            out = module(sample)
            diff = (out - ref).abs()
            differences[label] = (diff[:, :q_slot + 1].max() if label.startswith("future")
                                  else diff[:, q_slot].max()).item()
        require(differences["future_L"] <= TOL and differences["future_q"] <= TOL
                and differences["current_L"] > TOL and differences["current_q"] > TOL, f"causal slots: {path}")
        results.append(dict(path=path, differences=differences))
    return results


def check_forward(torch, model, arm):
    values, calls, handles = {}, [], []
    base = model.base_model

    def tap(name):
        def record(_module, args, output):
            values[name] = (args, output)
        return record

    def decoder_input(_module, args, kwargs):
        values["decoder"] = kwargs

    def count(path):
        def record(_module, args, output):
            calls.append((path, list(args[0].shape), list(output.shape)))
        return record

    def readout(name):
        def record(_module, args):
            values[name] = args[0][..., :384]
        return record

    for path in PREFIXES:
        handles.append(model.get_submodule(path).register_forward_hook(count(path)))
    for i, block in enumerate(base.decoder.blocks):
        handles.extend((
            block.register_forward_hook(tap(f"block{i}")),
            block.norm_q.register_forward_hook(tap(f"nq{i}")),
            block.cond_ssm.register_forward_hook(tap(f"cond{i}")),
            (block.cross_attn_merge_map if i == 0 else block.drop_path4).register_forward_pre_hook(
                readout(f"readout{i}")),
        ))
    for name, module in (("oasg", base.coarse_pred), ("query", base.mlp_query), ("reduce", model.reduce_map)):
        handles.append(module.register_forward_hook(tap(name)))
    handles.append(base.decoder.register_forward_pre_hook(decoder_input, with_kwargs=True))
    model.eval()
    model.full_instrumentation_enabled = True
    try:
        x = torch.randn(1, 8192, 3, generator=torch.Generator().manual_seed(825)) * .31
        q, dense = model(x)
    finally:
        model.full_instrumentation_enabled = False
        for handle in handles:
            handle.remove()
    (_, features, anchors), (coarse, delta) = values["oasg"]
    decoder = values["decoder"]
    require(features is decoder["v"] and anchors is decoder["v_pos"], "S/F consumer order")
    require(torch.equal(q, anchors + delta) and torch.equal(q, coarse)
            and torch.equal(q, decoder["q_pos"]) and torch.equal(q, values["query"][0][0][..., -3:])
            and torch.equal(q, values["reduce"][0][0][..., -3:]), "Q consumer identity")
    require(tuple(q.shape) == (1, 256, 3) and tuple(dense.shape) == (1, 8192, 3)
            and torch.isfinite(dense).all(), "output shape or finiteness")
    relative = model._last_full_instrumentation["relative_xyz"]
    require(torch.equal(dense.view(1, 256, 32, 3), q[:, :, None] + relative), "FC parent-child slots")
    for i, block in enumerate(base.decoder.blocks):
        args, _ = values[f"block{i}"]
        _, memory, _, _, q_pe, m_pe, order, inverse, _, _, cross_idx, *_ = args
        (tokens,), mixed = values[f"cond{i}"]
        normalized = block.norm_v(memory) + m_pe
        local = normalized[torch.arange(memory.shape[0])[:, None, None], cross_idx].mean(dim=2)
        sorted_index = order.unsqueeze(-1).expand_as(local)
        inverse_index = inverse.unsqueeze(-1).expand_as(local)
        query = values[f"nq{i}"][1] + q_pe
        require(torch.equal(tokens[:, 0::2], local.gather(1, sorted_index))
                and torch.equal(tokens[:, 1::2], query.gather(1, sorted_index)), f"condition interleave {i}")
        require(torch.equal(mixed[:, 1::2].gather(1, inverse_index), values[f"readout{i}"]),
                f"conditional odd-slot inverse permutation {i}")
    for path in PREFIXES:
        condition = path.endswith(".cond_ssm")
        shape = [1, 512 if condition else 256, 384]
        count_expected = 1 if condition or arm == "T8" else 2
        require([entry for entry in calls if entry[0] == path] == [(path, shape, shape)] * count_expected,
                f"mixer invocation drift: {arm} {path}")
    model._last_full_instrumentation = None
    return dict(coarse=list(q.shape), dense=list(dense.shape), calls=calls,
                condition_interleave_and_inverse_blocks=8)


def verify(args):
    import numpy as np
    import torch

    torch.set_num_threads(2)
    require(torch.version.cuda is None, "CPU-only torch required")
    raw = J0.read_bytes()
    require(sha(raw) == J0_SHA, "J0 SHA256 mismatch")
    j0 = json.loads(raw)
    roles = ("D/implementation/", "parent_sources/")
    assets = {k: v for k, v in j0.items() if k.startswith(roles)
              or k in ("v2_plan", "T_adapter", "oasg_head_initializer")}

    cpu_rng = torch.get_rng_state().clone()
    py_rng, np_rng = random.getstate(), np.random.get_state()
    try:
        with torch.random.fork_rng(devices=[]), torch.no_grad():
            model, construction, attention, sources = construct(assets, torch, np)
            require(PREFIXES == tuple(dict.fromkeys(PREFIXES)), "duplicate replacement path")
            before = snapshot(model)
            m_modules = dict(model.named_modules())
            m_rows = optimizer_rows(assets, model)
            startup_m = lifecycle_boundary(assets, model, "M8")
            m_graph = check_forward(torch, model, "M8")
            stage_rng = torch.get_rng_state().clone()
            attention.attention_arm(model)
            require(torch.equal(stage_rng, torch.get_rng_state()), "T install changed CPU RNG")
            after = snapshot(model)
            common = compare_shared(before, after)
            t_modules = dict(model.named_modules())
            replaced = [name for name in PREFIXES if m_modules[name] is not t_modules[name]]
            require(tuple(replaced) == PREFIXES, "replacement coverage")
            require({k: v for k, v in m_modules.items() if not (is_replaced(k) or k in PREFIXES)}
                    == {k: v for k, v in t_modules.items() if not (is_replaced(k) or k in PREFIXES)},
                    "module object drift outside mixer locations")
            for path in PREFIXES:
                layer = t_modules[path]
                require(type(layer) is attention.SDPA and layer.causal == path.endswith(".cond_ssm"),
                        f"mixer type or mask: {path}")
                require({k[len(path) + 1:] for k in after if k.startswith(path + ".")}
                        == {"qkv.weight", "qkv.bias", "output.weight", "output.bias"}, "T8 projection keys")
            with torch.random.fork_rng(devices=[]):
                torch.random.default_generator.manual_seed(T_SEED)
                for path in PREFIXES:
                    reference = attention.SDPA(path.endswith(".cond_ssm"))
                    require(all(torch.equal(v, reference.state_dict()[k])
                                for k, v in t_modules[path].state_dict().items()), "T8 seed replay drift")
            t_rows = optimizer_rows(assets, model)
            require({k: v for k, v in m_rows.items() if not is_replaced(k)}
                    == {k: v for k, v in t_rows.items() if not is_replaced(k)}, "common optimizer groups")
            for name, row in t_rows.items():
                if is_replaced(name):
                    require(row["weight_decay"] == (0. if name.endswith(".bias") else .0005), name)
            changed = dict(after)
            key = next(k for k in common if k.endswith("running_mean"))
            changed[key] = {**common[key], "sha256": "0" * 64}
            try:
                compare_shared(before, changed)
            except ValueError as error:
                require(str(error).startswith("shared state drift"), "tamper test rejected for wrong reason")
            else:
                raise ValueError("common state tamper accepted")
            startup_t = lifecycle_boundary(assets, model, "T8")
            t_graph = check_forward(torch, model, "T8")
            numeric, masks = check_attention(torch, attention), check_mask(torch, model)
    finally:
        random.setstate(py_rng)
        np.random.set_state(np_rng)
    require(torch.equal(cpu_rng, torch.get_rng_state()), "outer CPU RNG restoration")
    return dict(status="P0_CPU_FOCUSED_PASS", torch=torch.__version__, numpy=np.__version__,
                construction=construction, audited_assets=sources, t_seed=T_SEED, replacements=replaced,
                shared_state=common, m_mixer_states={k: v for k, v in before.items() if is_replaced(k)},
                t_mixer_states={k: v for k, v in after.items() if is_replaced(k)},
                m_graph=m_graph, t_graph=t_graph, fp64_reference=numeric, condition_masks=masks,
                lifecycle=dict(M8=startup_m, T8=startup_t), optimizer_groups=dict(M8=m_rows, T8=t_rows),
                common_tamper_rejected=True, rng_restored=True,
                calls=dict(optimizer_step=0, backward=0, cuda=0), fixture="historical artificial CPU providers",
                scope_exclusions=["historical scorer replay", "T8-Cap", "CUDA", "production data/startup"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--j0-sha256", required=True)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args()
    target = args.receipt.resolve()
    require(args.j0_sha256 == J0_SHA, "J0 SHA256 authorization mismatch")
    require(target.parent == HERE and not args.receipt.is_symlink(), "receipt must stay in P0 CPU directory")
    require(not target.exists(), "receipt already exists")
    result = verify(args)
    result["entry_sha256"] = sha(Path(__file__).read_bytes())
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(result["status"], sha(target.read_bytes()))


if __name__ == "__main__":
    main()
