"""Exercise the actual request loader, D8 reader, atomic output, and forward guard."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import freeze_native210_request as freeze
import pv_mq_native210_once as worker


def rejects(action, expected):
    try:
        action()
    except ValueError as error:
        worker.need(expected in str(error), str(error))
    else:
        raise AssertionError(f"accepted bad input: {expected}")


def main():
    scope = freeze.scope()
    _, pins = freeze.lineage()
    worker.need(set(pins) == set(worker.ARMS), "two audited checkpoints")
    with TemporaryDirectory(dir=freeze.HERE) as directory:
        root = Path(directory).resolve()
        output = root / "output"
        q = dict(schema="PV_MQ_MT_D_NATIVE210_ONCE_V1", stage=str(root), output=str(output),
                 fold="D", seed=worker.SEED, arms=list(worker.ARMS), counts=worker.COUNTS,
                 precision="FP32", batch_size=1, label_access=False, automatic_retry=False,
                 status="PENDING_EXPLICIT_AUTHORIZATION",
                 payload={name: {} for name in ("pv_mq_native210_once.py", "launch_pv_mq_native210_once.sh", freeze.SCOPE)},
                 limits=dict(wall_s=3300, max_output_bytes=512 * 2**20))
        request = root / worker.REQUEST
        worker.emit(request, q)
        pin = worker.file_hash(request)
        worker.need(worker.read_request(request, pin, root, output) == q, "authorized loader roundtrip")
        rejects(lambda: worker.read_request(request, "0" * 64, root, output), "authorized full SHA256")
        budget = worker.Budget(scope["cases"])
        rejects(lambda: budget.claim("T8", scope["cases"][0]), "forward order/budget")
        for arm in worker.ARMS:
            for case in scope["cases"]:
                budget.claim(arm, case)
        rejects(lambda: budget.claim("T8", scope["cases"][-1]), "forward order/budget")
        bad = deepcopy(scope)
        bad["inputs"][0]["target"] = "forbidden"
        rejects(lambda: worker.read_scope(bad, freeze.INPUT_ROOT), "unexpected input row")
        partial = (np.arange(8192 * 3, dtype=np.float32) / np.float32(8192)).reshape(8192, 3)
        center, scale = np.array([1., 2., 3.]), 121.5
        path = root / "input.npz"
        # Historical on-disk schema contains implant in the same ZIP container.
        # The worker indexes D8 and its transform only.
        member = worker.publish_array(np, path, dict(partial=partial, implant=np.array([np.nan])))
        row = dict(input=freeze.record(path), partial_array_sha256=worker.digest(partial.tobytes()),
                   normalization=dict(center=center.tolist(), scale=scale))
        x, c, s = worker.read_partial(np, row)
        worker.need(np.array_equal(x, partial) and np.array_equal(c, center) and s == scale
                    and member["sha256"] == row["input"]["sha256"], "D8 and exact transform")
        changed = dict(row, normalization=dict(center=center.tolist(), scale=0.))
        rejects(lambda: worker.read_partial(np, changed), "invalid manifest-bound D-only normalization")
        rejects(lambda: worker.read_partial(np, dict(row, partial_array_sha256="0" * 64)), "frozen D8 array identity")

    worker.emit(freeze.HERE / "PV_MQ_MT_D_native210_CPU_contract_v1.json",
                dict(status="PASS", case_scope=105, sources=21, verified_slots=budget.started,
                     rejected=["wrong request hash", "wrong order", "extra forward", "unexpected target",
                               "invalid manifest normalization", "D8 array hash drift"],
                     input_shape=list(x.shape), input_dtype=str(x.dtype), atomic_npz_roundtrip=True,
                     real_forward_calls=0, cuda_calls=0, optimizer_steps=0,
                     prior_real_entry="PV_MQ_P0_INFERENCE_formal_freeze_audit_v1"))
    print("Native210 CPU request/data/budget contract passed")


if __name__ == "__main__":
    main()
