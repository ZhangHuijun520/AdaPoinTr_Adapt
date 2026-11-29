"""Single versioned, fail-fast artificial CPU verification; never loads a checkpoint."""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

import torch
from torch import nn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / "manual_cpu_run_v3"
SOURCES = {
    "model": (ROOT / "outputs/bcsp_publish_20261104_v2/models/AdaPoinTr.py",
              "1f3eb07ad0c3e2f78756682dcb273d745939dc7efda5563c6528915d6d89a1d4"),
    "mlp": (ROOT / "outputs/cranial_bcsp_geov1_20261024/implementation_candidate_v4/overlay/models/Transformer_utils.py",
            "cd562e02755ffd46382cc539cdb361225b844b12e89df9d98741d37238a6bf5f"),
    "chamfer": (ROOT / "work/PoinTr_mamba_v12_dev/extensions/chamfer_dist/__init__.py",
                "6456934164750c2d326236effe4827dc37c77a7d6d915d3c28fa65a90a9b1c50"),
    "config": (ROOT / "outputs/cranial_bcsp_geov1_20261024/first_run_freeze_foldC_8192_v1/static_training_config_v1.json",
               "86dbbb7b216a932209abd446bdd28408ad5327433834336f2584b087c1b35647"),
}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


def eq(a, b):
    torch.testing.assert_close(a, b, rtol=0, atol=0, equal_nan=True)


def rejected(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("invalid contract was accepted")


def extract_class(path, name, env):
    nodes = [n for n in ast.parse(path.read_bytes()).body
             if isinstance(n, ast.ClassDef) and n.name == name]
    assert len(nodes) == 1
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), env)
    return env[name]


def original_loss(ch):
    names = ("build_loss_func", "get_fine_loss_components", "get_loss")
    classes = [n for n in ast.parse(SOURCES["model"][0].read_bytes()).body
               if isinstance(n, ast.ClassDef)
               and set(names) <= {x.name for x in n.body if isinstance(x, ast.FunctionDef)}]
    assert len(classes) == 1
    env = vars(ch).copy()
    methods = [n for n in classes[0].body if isinstance(n, ast.FunctionDef) and n.name in names]
    exec(compile(ast.Module(body=methods, type_ignores=[]), str(SOURCES["model"][0]), "exec"), env)
    obj = type("FrozenOriginalLossOnly", (), {n: env[n] for n in names})()
    cfg = json.loads(SOURCES["config"][0].read_bytes())["model"]
    for name in ("denoise_weight", "fine_coverage_weight", "fine_local_weight"):
        setattr(obj, name, cfg[name])
    assert (obj.denoise_weight, obj.fine_coverage_weight, obj.fine_local_weight) == (0, 1, 0)
    for name in ("coarse_geometry_guard", "local_rim_guard", "moment_trust", "dense_contact", "rim_query"):
        setattr(obj, name + "_enabled", False)
    obj.scqr_contract = SimpleNamespace(contact_supervision_enabled=False)
    obj.build_loss_func()
    return obj


def main():
    OUT.mkdir(exist_ok=False)
    start = time.perf_counter()
    checks = []
    receipt = {"status": "RUNNING", "checks": checks, "full_model_constructed": False,
               "real_checkpoint_loaded": False, "real_case_forward_calls": 0,
               "server_operations": 0, "CUDA_operations": 0, "real_training_updates": 0,
               "synthetic_FC_optimizer_steps": 0}

    def save():
        receipt["seconds"] = time.perf_counter() - start
        (OUT / "cpu_contract_receipt_v1.json").write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")

    def check(name, fn):
        try:
            details = fn()
            checks.append({"check": name, "status": "PASS", "details": details})
            print("PASS", name, flush=True)
            save()
        except Exception as exc:
            checks.append({"check": name, "status": "FAIL", "error": repr(exc)})
            receipt["status"] = "CPU_FAILED_STOP_NO_AUTOMATIC_RETRY"
            save()
            raise

    def bindings():
        assert not torch.cuda.is_initialized()
        for path, expected in SOURCES.values():
            assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, str(path)
        receipt["source_bindings"] = {k: {"path": str(p), "sha256": h} for k, (p, h) in SOURCES.items()}
    check("01_frozen_source_hashes_CPU_only", bindings)
    torch.set_num_threads(2)
    torch.manual_seed(2026112807)
    loss = load("sbc_loss", HERE / "bcsp_sbc_loss_v1.py")
    fc = load("sbc_fc", HERE / "bcsp_sbc_fc_v1.py")
    train = load("sbc_train", HERE / "bcsp_sbc_train_adapter_v1.py")
    ch = load("sbc_frozen_chamfer", SOURCES["chamfer"][0])
    assert ch.chamfer is None
    bridge = loss.FrozenChamferBridge(ch)
    origin = original_loss(ch)

    def l0_equivalence():
        for dtype in (torch.float32, torch.float64):
            q = torch.randn(2, 5, 3, dtype=dtype) + 4
            p = torch.randn(2, 11, 3, dtype=dtype, requires_grad=True)
            g = torch.randn(2, 11, 3, dtype=dtype) - 3
            denoise, recon = origin.get_loss((q, q[:, :0], p[:, :0], p), g)
            old = denoise + recon
            new = loss.objective(bridge, q, p, g, "R")
            eq(old, new["L0"])
            eq(new["L0"], origin.loss_func(q, g) + origin.fine_loss_func(p, g))
            ga, = torch.autograd.grad(old, p)
            gb, = torch.autograd.grad(new["loss"], p)
            eq(ga, gb)
            assert float(new["coarse_cd"]) > 0 and not new["coarse_cd"].requires_grad
        return {"L0": "CD_L1(Q,G)+CD_L1(P,G)", "exact_value_and_gradient": True,
                "loss_sparse_is_denoise": True}
    check("02_actual_original_get_loss_FP32_FP64_equivalence", l0_equivalence)

    def direction_reuse():
        p = torch.tensor([[[2., 0, 0], [10., 0, 0]]], requires_grad=True)
        g = torch.tensor([[[0., 0, 0], [3., 0, 0], [4., 0, 0]]])
        counter = []
        old = ch._torch_chamfer_forward
        def counted(a, b):
            counter.append((a.shape[1], b.shape[1]))
            return old(a, b)
        ch._torch_chamfer_forward = counted
        try:
            result = loss.objective(bridge, torch.ones(1, 4, 3), p, g, "B", .1,
                                    scale=torch.ones(1))
        finally:
            ch._torch_chamfer_forward = old
        assert counter == [(4, 3), (2, 3)]
        eq(result["G_to_P"], torch.tensor([[2., 1., 2.]]))
        grad, = torch.autograd.grad(result["G_to_P"].sum(), p)
        eq(grad, torch.tensor([[[-1., 0, 0], [0., 0, 0]]]))
        return {"pairwise_calls": counter, "extra_dense_pairwise_calls": 0}
    check("03_G_to_P_direction_and_single_dense_distance_reuse", direction_reuse)

    def zero_tie():
        p = torch.tensor([[[-1., 0, 0], [1., 0, 0]]], dtype=torch.float64, requires_grad=True)
        g = torch.zeros(1, 2, 3, dtype=torch.float64)
        a, d = bridge.pair(p, g)
        b = origin.fine_loss_func(p, g)
        eq(a, b)
        eq(torch.autograd.grad(a, p, retain_graph=True)[0], torch.autograd.grad(b, p)[0])
        eq(torch.autograd.grad(d.mean(), p)[0], torch.tensor([[[-1.,0,0],[0.,0,0]]], dtype=p.dtype))
        z = torch.zeros(1, 2, 3, requires_grad=True)
        a, _ = bridge.pair(z, torch.zeros_like(z))
        b = origin.fine_loss_func(z, torch.zeros_like(z))
        ga = torch.autograd.grad(a, z)[0]
        gb = torch.autograd.grad(b, z)[0]
        eq(ga, gb)
        return {"duplicate_NN_tie_first_row": True, "zero_distance_original_nonfinite_gradient": bool((~torch.isfinite(ga)).any()),
                "training_policy": "reject nonfinite gradient; no silent sqrt stabilization"}
    check("04_original_ties_duplicates_and_zero_distance_behavior", zero_tie)

    def band_numeric():
        x = torch.tensor([0., 1., 1.5, 2., 2.5, 3., 4.], dtype=torch.float64, requires_grad=True)
        y = loss.band_phi(x)
        eq(y, torch.tensor([0., 0., .15625, .5, .84375, 1., 1.], dtype=x.dtype))
        grad, = torch.autograd.grad(y.sum(), x)
        eq(grad, torch.tensor([0., 0., .5625, .75, .5625, 0., 0.], dtype=x.dtype))
        assert torch.autograd.gradcheck(loss.band_phi, (x.detach()[2:5].requires_grad_(),), eps=1e-6)
        return {"maximum_derivative_per_mm": .75, "outside_band_gradient": 0}
    check("05_fixed_1_3mm_smoothstep_values_endpoints_gradient_finite_difference", band_numeric)

    g = torch.randn(2, 96, 3)
    labels = torch.tensor([[0] * 32 + [1] * 64, [0] * 64 + [1] * 32], dtype=torch.uint8)
    records = [{"case_id": str(i), "target_sha256": loss.tensor_sha(g[i]),
                "labels_sha256": loss.tensor_sha(labels[i])} for i in range(2)]
    regions = loss.bind_regions(g, labels, ["0", "1"], records)

    def identity():
        rejected(lambda: loss.bind_regions(g, labels.bool(), ["0", "1"], records))
        rejected(lambda: loss.bind_regions(g.flip(1), labels, ["0", "1"], records))
        rejected(lambda: loss.bind_regions(g, labels.flip(1), ["0", "1"], records))
        rejected(lambda: loss.bind_regions(g, labels, ["1", "0"], records))
        bad = labels.clone(); bad[0, 0] = 2
        rejected(lambda: loss.bind_regions(g, bad, ["0", "1"], records))
        low = labels.clone(); low[0] = 1
        rec = copy.deepcopy(records); rec[0]["labels_sha256"] = loss.tensor_sha(low[0])
        rejected(lambda: loss.bind_regions(g, low, ["0", "1"], rec))
        altered = copy.deepcopy(regions); altered.labels[0, 0] = 1
        rejected(lambda: altered.validate(g))
    check("06_case_row_label_hash_dtype_region_support_rejections", identity)

    def region_weights():
        d = torch.zeros(2, 96, dtype=torch.float64)
        d[0, :32] = 2.; d[0, 32:] = 1.
        d[1, :64] = 2.; d[1, 64:] = 3.
        d.requires_grad_()
        value = loss.auxiliary(d, g, "S", torch.ones(2), regions)
        eq(value, value.new_tensor(.5))
        grad, = torch.autograd.grad(value, d)
        eq(grad[0, :32].sum(), grad.new_tensor(.1875))
        eq(grad[1, :64].sum(), grad.new_tensor(.1875))
        # Saturated rows remain in the denominator, not an active-only mean.
        dd = torch.full((2,96), 4., dtype=torch.float64)
        dd[:,0] = 2.
        val = loss.auxiliary(dd, g, "B", torch.ones(2))
        eq(val, val.new_tensor((95 + .5) / 96))
    check("07_equal_region_case_weights_and_all_row_denominators", region_weights)

    def scale_chain():
        d = torch.full((2,96), .02, dtype=torch.float64, requires_grad=True)
        s = torch.full((2,), 100., dtype=torch.float64)
        value = loss.auxiliary(d, g, "B", s)
        eq(value, value.new_tensor(.5))
        grad, = torch.autograd.grad(value, d)
        torch.testing.assert_close(grad, torch.full_like(d, 75. / 192), rtol=1e-15, atol=1e-15)
        rejected(lambda: loss.auxiliary(d, g, "B", s.clone().requires_grad_()))
        rejected(lambda: loss.auxiliary(d, g, "B", torch.zeros(2)))
        rejected(lambda: loss.auxiliary(d, g, "B", torch.full((2,), float("nan"))))
    check("08_physical_scale_chain_rule_no_detach_and_invalid_scale", scale_chain)

    def stable_tail():
        for n, expected in ((10, 9.), (11, 9.5), (31, 28.5)):
            eq(loss.tail_mean(torch.arange(n, dtype=torch.float64)), torch.tensor(expected, dtype=torch.float64))
        d = torch.ones(32, dtype=torch.float64, requires_grad=True)
        grad, = torch.autograd.grad(loss.tail_mean(d), d)
        eq(grad, torch.tensor([.25]*4 + [0.]*28, dtype=torch.float64))
        tail = loss.auxiliary(torch.ones(2,96, requires_grad=True), g, "H", regions=regions)
        eq(tail, torch.tensor(1.))
        assert tail.requires_grad
    check("09_regional_tail_ceiling_stable_original_rows_and_live_values", stable_tail)

    def zero_lambda_arm_isolation():
        q = torch.randn(2, 8, 3) + 5
        p = torch.randn(2, 12, 3, requires_grad=True)
        plain = loss.objective(bridge, q, p, g, "R", scale=object(), regions=object())
        assert plain["auxiliary"] is None
        expected, = torch.autograd.grad(plain["loss"], p)
        for a in ("H", "B", "S"):
            result = loss.objective(bridge, q, p, g, a, 0., torch.ones(2), regions)
            eq(result["loss"], plain["loss"])
            eq(torch.autograd.grad(result["loss"], p)[0], expected)
        loss.objective(bridge, q, p, g, "B", .1, torch.ones(2), object())
        rejected(lambda: loss.objective(bridge, q.requires_grad_(), p, g, "R"))
    check("10_lambda_zero_equivalence_R_B_do_not_read_regions", zero_lambda_arm_isolation)

    def calibration():
        rows = [{"L0": 2., "grad_L0_FC": 1., "grad_L0_P": 1.,
                 **{a: {"value": 1., "grad_FC": 1., "grad_P": 2.} for a in ("H","B","S")}}
                for _ in range(5)]
        result = loss.freeze_lambdas(rows)
        assert result["lambda_H"] == result["lambda_band"] == .1
        rows[0]["B"]["grad_FC"] = 5.
        result = loss.freeze_lambdas(rows)
        assert result["lambda_band"] == .05 and result["lambda_H"] == .1
        bad = copy.deepcopy(rows); bad[0]["grad_L0_FC"] = 1e-13
        rejected(lambda: loss.freeze_lambdas(bad))
        bad = copy.deepcopy(rows)
        for row in bad: row["S"]["grad_FC"] = 0.
        rejected(lambda: loss.freeze_lambdas(bad))
        bad = copy.deepcopy(rows); bad[0]["S"]["grad_P"] = 100.
        rejected(lambda: loss.freeze_lambdas(bad))
        rejected(lambda: loss.freeze_lambdas(rows[:4]))
        return {"synthetic_rules_only": True, "real_lambda_H": None, "real_lambda_band": None}
    check("11_five_batch_shared_band_lambda_bounds_and_effectiveness_rejects", calibration)

    env = {"nn": nn, "torch": torch}
    extract_class(SOURCES["mlp"][0], "Mlp", env)
    NativeFC = extract_class(SOURCES["model"][0], "SimpleRebuildFCLayer", env)

    class FakePrefix(nn.Module):
        def __init__(self):
            super().__init__()
            self.weight = nn.Parameter(torch.ones(1))
        def forward(self, x):
            return x[:, :256, :1].expand(-1,-1,384) * self.weight, x[:, :256], 0, None

    class ArtificialNative(nn.Module):
        def __init__(self):
            super().__init__()
            self.decoder_type, self.num_query, self.factor = "fc", 256, 32
            self.base_model = FakePrefix()
            self.reduce_map = nn.Linear(384,384)
            self.register_buffer("frozen_buffer", torch.ones(2))
            self.decode_head = NativeFC(768,32)
        def forward(self, x):
            h, q, _, _ = self.base_model(x)
            h = self.reduce_map(h)
            return q, (self.decode_head(h) + q.unsqueeze(-2)).reshape(x.shape[0],8192,3)

    model = ArtificialNative().eval()
    for p in model.parameters(): p.requires_grad_(False)
    partial = torch.randn(1,8192,3)
    provenance = {"case_id": "ARTIFICIAL_0", "source_id": "ARTIFICIAL",
                  "partial_sha256": fc.digest(partial[0]), "donor_sha256": "0"*64,
                  "source_sha256": SOURCES["model"][1], "center": [0.,0.,0.], "scale": 100.}
    cache = {}

    def native_capture():
        nonlocal cache
        before = fc.fingerprint(model)
        cache = fc.capture_native(model, partial, provenance)
        assert fc.fingerprint(model) == before
        assert cache["H"].shape == (1,256,384) and cache["P0"].shape == (1,8192,3)
        assert not torch.is_inference(cache["H"])
        eq(fc.replay_fc(model, cache["H"], cache["Q"]), cache["P0"])
        assert cache["parent_id"].tolist() == [i for i in range(256) for _ in range(32)]
        return {"actual_FC_class": "SimpleRebuildFCLayer", "artificial_prefix": True,
                "parameters": 442976, "H": [1,256,384], "Q": [1,256,3],
                "relative": [1,256,32,3], "P": [1,8192,3], "native_replay_exact": True}
    check("12_frozen_actual_FC_class_native_hook_consumer_and_parent_slots", native_capture)

    def invalid_cache():
        model.train()
        rejected(lambda: fc.replay_fc(model, cache["H"], cache["Q"]))
        model.eval()
        rejected(lambda: fc.replay_fc(model, cache["H"].double(), cache["Q"]))
        rejected(lambda: fc.replay_fc(model, cache["H"].clone().requires_grad_(), cache["Q"]))
        with torch.inference_mode(): h = cache["H"].clone()
        rejected(lambda: fc.replay_fc(model, h, cache["Q"]))
        with torch.autocast(device_type="cpu", dtype=torch.bfloat16):
            rejected(lambda: fc.replay_fc(model, cache["H"], cache["Q"]))
        rejected(lambda: fc.capture_native(model, partial, {**provenance, "partial_sha256": "1"*64}))
        model.decode_head.layer.drop.p = .2
        rejected(lambda: fc.check_fc(model))
        model.decode_head.layer.drop.p = 0.
        bad = copy.deepcopy(model); bad.decode_head.register_buffer("new_buffer",torch.ones(1))
        rejected(lambda: fc.check_fc(bad))
    check("13_eval_dtype_detach_inference_tensor_provenance_and_buffer_guards", invalid_cache)

    donor = copy.deepcopy(model.state_dict())
    def synthetic_step():
        adapter = train.FCOnlyAdapter(model, fc)
        assert not adapter.optimizer.state
        # Bounded artificial MSE is a step-boundary test, NOT SBC/GT training.
        report = adapter.step(cache["H"], cache["Q"], lambda p: {"loss": p.square().mean()})
        receipt["synthetic_FC_optimizer_steps"] += 1
        assert report["step"] == 1
        now = model.state_dict()
        assert any(fc.digest(now[n]) != fc.digest(donor[n]) for n in fc.FC_SHAPES)
        assert all(fc.digest(now[n]) == fc.digest(donor[n]) for n in donor if n not in fc.FC_SHAPES)
        assert all(p.grad is None for n,p in model.named_parameters() if n not in fc.FC_SHAPES)
        merged = fc.merge_fc_state(donor, now)
        restored = ArtificialNative().eval()
        restored.load_state_dict(merged, strict=True)
        for p in restored.parameters(): p.requires_grad_(False)
        eq(fc.replay_fc(restored,cache["H"],cache["Q"]),fc.replay_fc(model,cache["H"],cache["Q"]))
        # Creating the artificial restore fixture consumed RNG; next assertions use a fresh boundary.
        fresh = train.FCOnlyAdapter(model,fc)
        assert not fresh.optimizer.state
        fresh.optimizer.param_groups[0]["params"].pop()
        rejected(fresh.validate)
        bad = copy.deepcopy(merged); bad["frozen_buffer"][0] += 1
        rejected(lambda: fc.merge_fc_state(donor,bad))
        return report
    check("14_artificial_FC_step_only_fresh_optimizer_and_complete_state_reload", synthetic_step)

    def fail_stop():
        fresh = train.FCOnlyAdapter(model,fc)
        state = {n:fc.digest(p) for n,p in model.state_dict().items()}
        rejected(lambda: fresh.step(cache["H"],cache["Q"],lambda p:{"loss":p.sum()*float("nan")}))
        assert fresh.steps == 0 and state == {n:fc.digest(p) for n,p in model.state_dict().items()}
        rejected(lambda: fresh.step(cache["H"],cache["Q"],lambda p:{"loss":p.sum()*0.}))
        assert fresh.steps == 0
        fresh.steps=780
        rejected(lambda: fresh.step(cache["H"],cache["Q"],lambda p:{"loss":p.square().mean()}))
        fresh.steps=0
        model.frozen_buffer.add_(1)
        rejected(fresh.validate)
        model.frozen_buffer.sub_(1)
        model.base_model.weight.requires_grad_(True)
        rejected(fresh.validate)
        model.base_model.weight.requires_grad_(False)
        model.train()
        rejected(fresh.validate)
        model.eval()
        assert not torch.cuda.is_initialized()
    check("15_nonfinite_zero_gradient_budget_prefix_buffer_mode_fail_stop", fail_stop)

    receipt["status"] = "ISOLATED_MANUAL_CPU_PASS_NOT_CUDA_OR_SCIENTIFIC_ADMISSION"
    receipt["passed"] = len(checks)
    receipt["limitations"] = ["Actual FC source class and original loss methods only; artificial prefix/tensors.",
        "No actual checkpoint, full model, Mamba, real geometry pilot, CUDA, or training run.",
        "Zero-distance behavior matches the frozen CPU original; other backends remain unverified and finite-gradient guards are required.",
        "Band support, TV, real lambda calibration, GPU compatibility and resources remain unmeasured."]
    receipt["implementation_bindings"] = {
        p.name: {"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
        for p in HERE.glob("*.py")}
    receipt["environment"] = {"python":sys.version,"torch":torch.__version__,"threads":torch.get_num_threads()}
    save()
    print(receipt["status"], len(checks), flush=True)


if __name__ == "__main__":
    main()
