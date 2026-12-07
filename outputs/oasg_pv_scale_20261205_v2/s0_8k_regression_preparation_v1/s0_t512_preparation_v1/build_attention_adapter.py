"""Reuse the audited S0 replacement, accepting the instance-local resized body."""
from pathlib import Path

root = Path(__file__).resolve().parent
original = root.parent / "mixer_comparison_preparation_v1/attention_8k.py"
needle = "    source = textwrap.dedent(inspect.getsource(fn))"
raw = original.read_text(encoding="utf-8")
assert raw.count(needle) == 1
new = raw.replace(needle, '    source = getattr(fn, "_s0_scaled_source", None)\n'
                  '    if source is None:\n'
                  '        source = textwrap.dedent(inspect.getsource(fn))')
with (root / "attention_scaled.py").open("x", encoding="utf-8", newline="\n") as f:
    f.write(new)
