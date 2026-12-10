"""Exercise the PCN8_C v2 exposure binding through main(), without CUDA."""
import copy
import hashlib
import json
import runpy
import sys
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
V1 = HERE.parent / "pcn8_d_training_preparation_v1"
ENTRY = HERE / "train_pcn8_c.py"
REQUEST = "PV1_CB_PCN8_C_mrb8dn_request_v1.json"


def pin(path):
    raw = path.read_bytes()
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def reject(call, message):
    try:
        call()
    except ValueError as error:
        assert str(error) == message, str(error)
    else:
        raise AssertionError(f"invalid input accepted: {message}")


def main():
    original = json.loads((V1 / "PV1_CB_PCN8_D_mrb8dn_request_v1.json").read_bytes())
    j0 = json.loads((HERE.parent/"j0_readonly_freeze_v1/PV1_CB_J0_local_freeze_receipt_v1.json").read_bytes())
    pins = j0["folds"]["C"]["training"]
    assets = {k: pins[source] for k,source in (("order","order"),("roster","training_rows"),("exposure","exposure"))}
    original.update(assets)
    ns = runpy.run_path(str(ENTRY))["main"].__globals__
    exact = ns["exact"]
    bounded = ns["verify_exposure"]
    artifacts = {key: Path(record["path"]) for key,record in assets.items()}
    for key, path in artifacts.items():
        local = pin(path)
        assert (local["bytes"], local["sha256"]) == (original[key]["bytes"], original[key]["sha256"])
    order, rows, ledger = [json.loads(exact(pin(artifacts[key]))) for key in artifacts]
    row_pins = {row["remote_path"]: {key: row[key] for key in ("bytes", "sha256")} for row in rows}
    inspected_rows = []
    closed_loop = []
    sessions = []
    def read(pin_record):
        path = pin_record["path"]
        if path in row_pins:
            assert row_pins[path] == {key: pin_record[key] for key in ("bytes", "sha256")}
            inspected_rows.append(path)
            return b""
        return exact(pin_record)

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        target = root / REQUEST
        fixture = copy.deepcopy(original)
        fixture.update(schema="PV1_CB_PCN8_C_3900_ONCE_V1", fold="C", install_root=str(root),
                       output=str(root / "run"), payload=[pin(path) for path in artifacts.values()],
                       reused_assets=[])
        fixture["limits"]["disk_min_bytes"] = 0
        fixture["gpu_environment"]["python"] = pin(Path(sys.executable).resolve())
        fixture.update({key: pin(path) for key, path in artifacts.items()})
        def write_fixture():
            target.write_text(json.dumps(fixture),encoding="utf-8")
            return pin(target)["sha256"]

        def gpu(args, **kwargs):
            if "--query-gpu=uuid,driver_version" in args:
                frozen = original["gpu_environment"]["gpu"]
                return f"{frozen[0]}, {frozen[2]}"
            assert "--query-compute-apps=pid" in args
            return ""

        def worker(q, actual_order, actual_rows, exposure):
            assert actual_order == order and actual_rows == rows and exposure == ledger["per_arm"]
            sources = {row["case_id"]: row["source_id"] for row in rows}
            seen, grouped, dropped = Counter(), Counter(), Counter()
            for epoch in actual_order["epochs"]:
                for batch in epoch["batches"]:
                    seen.update(batch)
                    grouped.update(sources[c] for c in batch)
                dropped.update(epoch["dropped"])
            bounded(exposure, sources, seen, grouped, dropped, "actual exposure")
            seen[rows[0]["case_id"]] += 1
            reject(lambda: bounded(exposure, sources, seen, grouped, dropped, "actual exposure"),
                   "actual exposure")
            closed_loop.append(q["digest"])

        digest = write_fixture()
        def child(args, **kwargs):
            assert args[-2:] == [digest, "--child"] and kwargs["check"] is True
            sessions.append("child")
            with patch.object(sys, "argv", [str(ENTRY), digest, "--child"]), patch.object(sys, "path", sys.path[:]):
                ns["main"]()

        with patch.dict(ns, HERE=root, exact=read, run=worker), \
                patch.object(ns["socket"], "gethostname", return_value=original["gpu_environment"]["host"]), \
                patch.object(ns["subprocess"], "check_output", side_effect=gpu), \
                patch.object(ns["subprocess"], "run", side_effect=child):
            with patch.object(sys, "argv", [str(ENTRY), digest]):
                ns["main"]()
            assert closed_loop == [digest] and sessions == ["child"]
            assert inspected_rows == list(row_pins)
            wrong = root / "invalid-exposure.json"
            for bad, message in (
                (ledger["per_arm"], "exposure ledger envelope"),
                (ledger | {"per_arm": ledger["per_arm"] | {"exposures": original["expected_exposures"] + 1}},
                 "per-arm exposure totals"),
                (ledger | {"per_arm": ledger["per_arm"] | {"by_case": []}}, "per-arm exposure map: by_case"),
                (ledger | {"per_arm": ledger["per_arm"] | {"by_case": {
                    **ledger["per_arm"]["by_case"], rows[0]["case_id"]: 0}}}, "expected exposure"),
            ):
                wrong.write_text(json.dumps(bad),encoding="utf-8")
                fixture["exposure"] = pin(wrong)
                with patch.object(sys, "argv", [str(ENTRY), write_fixture()]):
                    reject(ns["main"], message)
            assert closed_loop == [digest] and sessions == ["child"] and not (root / "run").exists()

    print(json.dumps(dict(status="PCN8_C_EXPOSURE_CPU_REGRESSION_PASS",
        entry_sha256=pin(ENTRY)["sha256"], verified_real_frozen_assets={k: pin(v) for k,v in artifacts.items()},
        parent_preflight_pass=True, child_preflight_pass=True, terminal_accounting_pass=True,
        rejected_invalid_cases=5, mocked_remote_training_rows=len(inspected_rows), cuda_calls=0, training_steps=0)))


if __name__ == "__main__":
    main()
