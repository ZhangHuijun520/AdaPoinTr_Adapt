"""Derive the isolated Fold C worker from the audited Fold D Native entry."""

import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "native_mt210_preparation_v1/pv_mq_native210_once.py"
ENTRY = "pv_mq_foldc_native210_once.py"
LAUNCH = "launch_pv_mq_foldc_native210_once.sh"
STAGE = "/tmp/pv_mq_native210_c_way2lg_v1"
OUTPUT = "/home/jovyan/pv_mq_native210_c_way2lg_v1"
SCOPE = "PV_MQ_MT_C_native210_scope_v1.json"
REQUEST = "PV_MQ_MT_C_native210_request_v1.json"
ORIGINAL_SHA = "9c46493227f398e61272e276f674f4850ad0ae9842ff2caae12983c5b474f263"


def main():
    raw = BASE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ORIGINAL_SHA:
        raise ValueError("Fold D source drift")
    text = raw.decode("utf8")
    edits = (
        ("Fold D Native", "Fold C Native"),
        ("/tmp/pv_mq_native210_way2lg_v1", STAGE),
        ("/home/jovyan/pv_mq_native210_way2lg_v1", OUTPUT),
        ("PV_MQ_MT_D_native210_request_v1.json", REQUEST),
        ("PV_MQ_MT_D_NATIVE210_ONCE_V1", "PV_MQ_MT_C_NATIVE210_ONCE_V1"),
        ('q["fold"] == "D"', 'q["fold"] == "C"'),
        ('"train__037__random_1", "train__062__random_1"', '"train__001__bilateral", "train__003__bilateral"'),
        ('"pv_mq_native210_once.py", "launch_pv_mq_native210_once.sh"', f'"{ENTRY}", "{LAUNCH}"'),
        ('"PV_MQ_MT_D_native210_scope_v1.json"', f'"{SCOPE}"'),
        ('"fold": "D", "seed": SEED', '"fold": "C", "seed": SEED'),
        ('fold="D", seed=SEED', 'fold="C", seed=SEED'),
        ("native, assets = p0.collect_native_assets(old)", """native, assets = p0.collect_native_assets(q)
    need(native["run"]["fold"] == "C" and native["implementation"]["oasg_entry"] == q["foldc_constructor"],
         "Fold C historical constructor binding")
    adapter = source("pv_mq_native210_foldc_adapter", q["foldc_adapter"])
    need(adapter.CONSTRUCTION == q["construction"]["run_identity"], "Fold C seed binding")"""),
        ("return p0, old, native, rows, dict(", "return p0, old, native, rows, adapter, dict("),
        ("def run(q, sha, p0, old, native, rows, readiness):", "def run(q, sha, p0, old, native, rows, adapter, readiness):"),
        ("p0.prepare_modules(native, STAGE, old)", "adapter.prepare_modules(p0, native, STAGE, old)"),
    )
    for old, new in edits:
        if text.count(old) != (2 if old == '"PV_MQ_MT_D_native210_scope_v1.json"' else 1):
            raise ValueError(f"unexpected edit count: {old}")
        text = text.replace(old, new)
    compile(text, ENTRY, "exec")
    with (HERE / ENTRY).open("x", encoding="utf8", newline="\n") as f:
        f.write(text)
    sh = f"""#!/bin/bash
set -euo pipefail
umask 077
[[ $# == 1 && "$1" =~ ^[0-9a-f]{{64}}$ ]]
s={STAGE}
unset PYTHONHOME PYTHONPATH LD_PRELOAD DISPLAY WAYLAND_DISPLAY
exec /usr/bin/timeout --signal=TERM --kill-after=20s 3300s \\
  /opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -u \\
  "$s/{ENTRY}" "$s/{REQUEST}" "$1"
"""
    with (HERE / LAUNCH).open("x", encoding="ascii", newline="\n") as f:
        f.write(sh)
    print(ENTRY)


if __name__ == "__main__":
    main()
