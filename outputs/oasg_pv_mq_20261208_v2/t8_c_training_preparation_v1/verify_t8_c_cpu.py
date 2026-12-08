"""Exercise Fold C adaptation, T-first serialization, first-step RNG and loader locally."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
import torch

import pv_mq_t8_c_train as entry

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "p0_cpu_v1")]
import p0_cpu_contract as cpu


def check_bad(fn, text):
    try:
        fn()
    except ValueError as err:
        entry.need(text in str(err), str(err))
    else:
        raise RuntimeError(f"negative test accepted: {text}")


def main():
    entry.need(torch.version.cuda is None and torch.__version__ == "2.4.1+cpu", "matching CPU-only test")
    torch.set_num_threads(2)
    assets = json.loads(cpu.J0.read_bytes())
    common = {k: v for k, v in assets.items() if k.startswith(("D/implementation/", "parent_sources/"))
              or k in ("v2_plan", "T_adapter", "oasg_head_initializer")}
    # Exercise the real Fold C OASG entry. The existing synthetic builder supplies
    # a stand-in for CUDA-only Mamba operations; the graph and attention adapter are unchanged.
    _, _, attention, _ = cpu.construct(common, torch, np)
    fixture = sys.modules["pv_mq_old_cpu_fixture"]
    oasg = entry.load_exact(assets["C/implementation/oasg_entry"], "pv_mq_c_cpu_oasg")
    p0src = ROOT / "p0_cuda_preparation_v1/pv_mq_p0_once.py"
    p0 = cpu.load_module("pv_mq_c_cpu_p0", p0src)
    check_bad(lambda: oasg.identity("A", "C", entry.SEED), "Fold C")
    entry.bind_seed(p0, oasg, "oasg_entry")
    prime = entry.load_exact(assets["C/implementation/prime_entry"], "pv_mq_c_cpu_prime")
    seeded = entry.load_exact(assets["C/implementation/prime_seeded_parent"], "pv_mq_c_cpu_seeded")
    entry.bind_seed(p0, prime, "prime_entry")
    entry.bind_seed(p0, seeded, "prime_seeded_parent")

    def construct():
        builder, mixer = fixture.artificial_fixture()
        return oasg.construct(entry.CONSTRUCTION, builder, dict(**assets["oasg_head_initializer"], seed=2026112402),
                              np=np, prime=prime, seeded=seeded, lqi=fixture.scq.parent, scq=fixture.scq,
                              artificial_mixer=mixer)

    d_root = ROOT / "t8_d_training_preparation_v1"
    d_src = d_root / "pv_mq_t8_d_train.py"
    module = entry.configure_lifecycle(entry.load_exact(
        dict(path=str(d_src), bytes=d_src.stat().st_size, sha256=entry.digest(d_src.read_bytes())), "cpu_lifecycle"))
    helper_pin = assets["C/implementation/preflight_helper"]
    helper = entry.load_exact(helper_pin, "pv_mq_c_cpu_helper")
    model, proof = construct()
    entry.need(proof["run_identity"] == entry.CONSTRUCTION and proof["artificial_fixture"], "actual C fixture path")
    m8 = helper.state_sha(model)
    common_state = p0.complementary(p0.state(model, helper.tensor_sha))
    ledger = entry.digest(json.dumps(common_state, sort_keys=True, separators=(",", ":")).encode())
    separate, _ = construct()
    attention.attention_arm(separate)
    t8 = helper.state_sha(separate)
    del separate

    expected = dict(expected_per_arm_sha256=dict(M8=m8, T8=t8), common_ledger_sha256=ledger)
    with TemporaryDirectory(dir=HERE) as temp:
        out = Path(temp).resolve()
        m8_reloader, _ = construct()
        access = entry.file_guard(out, set())
        enabled = True

        def hook(event, args):
            if enabled:
                access(event, args)

        sys.addaudithook(hook)
        try:
            mother, start_t8 = entry.initialize_t8(torch, module, p0, model, helper, attention, out, expected)
            entry.need(mother["state_sha256"] != start_t8["state_sha256"]
                       and module.file_sha(Path(mother["path"])) == mother["sha256"], "separate initialization files")
            with torch.no_grad():
                next(m8_reloader.parameters()).add_(1)
            check_bad(lambda: entry.load_mother(torch, module, m8_reloader, helper, {**mother, "sha256": "0" * 64}, m8),
                      "binding:")
            check_bad(lambda: entry.load_mother(torch, module, m8_reloader, helper, start_t8, m8),
                      "mother-state contract")
            entry.load_mother(torch, module, m8_reloader, helper, mother, m8)
            entry.need(helper.state_sha(m8_reloader) == m8
                       and common_state == p0.complementary(p0.state(model, helper.tensor_sha)), "strict M8 and T8 common state")
            check_bad(lambda: (out / "other.pth").read_bytes(), "array outside C training scope")
            check_bad(lambda: (out.parent / "other.json").open("x"), "write outside owned training output")
        finally:
            enabled = False
    del m8_reloader
    with torch.no_grad():
        graph = cpu.check_forward(torch, model, "T8")
    pair = json.loads((ROOT / "foldc_pair_contract_v1/PV_MQ_FOLDC_pair_contract_v1.json").read_bytes())
    rng = pair["planned_paired_start_rng"]["cpu_reference"]
    expected_rng = json.loads((ROOT / "t8_d_training_preparation_v1/post_training_freeze_audit_v1/training_start_rng.json").read_bytes())
    module.verify_paired_rng(torch, np, rng, expected_rng, False)
    check_bad(lambda: module.verify_paired_rng(torch, np, rng, {**expected_rng, "python_state_sha256": "0"*64}, False),
              "M8/T8 starting RNG mismatch")
    runtime = SimpleNamespace()
    runtime_path = Path(assets["C/implementation/training_runtime"]["path"])
    runtime.train_lifecycle = cpu.extract_function(runtime_path.read_bytes(), runtime_path, "train_lifecycle", {})
    class ReachedOrder(Exception):
        pass
    def validate_order(order, cases):
        entry.need(order == {"cpu_probe": True} and cases == ["fixture"], "lifecycle order hook")
        raise ReachedOrder()
    runtime.validate_order = validate_order
    run = module.bind_lifecycle(runtime, None, None, None)
    def run_to_boundary(identity):
        run(model, None, [{"case_id": "fixture"}], {"cpu_probe": True}, None, device="cpu", numeric_check=None,
            resources=None, knn_enable=None, state_fingerprint=None, run_identity=identity)
    check_bad(lambda: run_to_boundary({**entry.IDENTITY, "fold": "D"}), "PV-MQ training identity")
    try:
        run_to_boundary(entry.IDENTITY)
    except ReachedOrder:
        entered = True
    else:
        raise RuntimeError("actual historical lifecycle did not reach the first order guard")

    module.emit(HERE / "PV_MQ_T8_C_CPU_regression_v1.json", dict(
        status="T8_C_CPU_CONTRACT_PASS", uses_real_Fold_C_OASG_source=True, mixer="artificial CPU fixture",
        entry_sha256=entry.digest((HERE / entry.ENTRY).read_bytes()), lifecycle_sha256=entry.digest(d_src.read_bytes()),
        fold_C_constructor_seed=proof["run_identity"]["seed"], strict_M8_checkpoint_readback=True,
        T8_snapshot_separate=True, unchanged_mother_file=True, actual_file_guard_tested=True, replacement_count=22,
        fixture_state_keys=len(common_state),
        rng_CPU_matches=True, wrong_rng_rejected=True, real_lifecycle_entry_reached_order=entered,
        diagnostics=[graph["coarse"], graph["dense"]], cuda_calls=0, optimizer_steps=0))
    print("T8_C_CPU_CONTRACT_PASS")


if __name__ == "__main__":
    main()
