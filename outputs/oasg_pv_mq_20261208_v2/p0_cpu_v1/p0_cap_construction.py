"""Check the preregistered T8-Cap projections on the same artificial CPU graph."""

import ast
import json
from pathlib import Path

from p0_cpu_contract import (
    HERE, J0, J0_SHA, PREFIXES, compare_shared, construct, extract_function,
    read_bound, require, sha, snapshot,
)

CAP_SEED = 2026120804


def main():
    import numpy as np
    import torch
    from torch import nn
    from torch.nn.functional import scaled_dot_product_attention

    target = HERE / "PV_MQ_P0_CPU_cap_construction_v1.json"
    require(not target.exists(), "Cap receipt exists")
    require(torch.version.cuda is None, "CPU-only torch required")
    torch.set_num_threads(2)
    raw = J0.read_bytes()
    require(sha(raw) == J0_SHA, "J0 SHA256 mismatch")
    assets = {k: v for k, v in json.loads(raw).items()
              if k.startswith(("D/implementation/", "parent_sources/"))
              or k in ("v2_plan", "T_adapter", "oasg_head_initializer")}

    class CapSDPA(nn.Module):
        def __init__(self, causal):
            super().__init__()
            self.causal = causal
            self.qkv = nn.Linear(384, 1920, bias=True)
            self.output = nn.Linear(640, 384, bias=True)

        def forward(self, x):
            batch, rows, width = x.shape
            require(width == 384, "Cap input width")
            q, k, v = self.qkv(x).reshape(batch, rows, 3, 10, 64).permute(2, 0, 3, 1, 4).unbind()
            mixed = scaled_dot_product_attention(q, k, v, dropout_p=0., is_causal=self.causal)
            return self.output(mixed.transpose(1, 2).reshape(batch, rows, 640))

    def use_cap_seed(node):
        [literal] = [x for x in ast.walk(node)
                     if isinstance(x, ast.Constant) and x.value == 2026120502]
        literal.value = CAP_SEED

    with torch.no_grad():
        model, constructor, attention, _ = construct(assets, torch, np)
        before = snapshot(model)
        record = assets["T_adapter"]
        install = extract_function(read_bound(record), record["path"], "attention_arm",
                                   {**vars(attention), "SDPA": CapSDPA}, use_cap_seed)
        rng = torch.get_rng_state().clone()
        install(model)
        require(torch.equal(rng, torch.get_rng_state()), "Cap install changed RNG")
        compare_shared(before, snapshot(model))
        counts = {}
        with torch.random.fork_rng(devices=[]):
            torch.random.default_generator.manual_seed(CAP_SEED)
            for path in PREFIXES:
                layer = model.get_submodule(path)
                causal = path.endswith(".cond_ssm")
                require(type(layer) is CapSDPA and layer.causal == causal, path)
                reference = CapSDPA(causal)
                require(all(torch.equal(v, reference.state_dict()[k])
                            for k, v in layer.state_dict().items()), f"Cap seed replay: {path}")
                out = layer(torch.zeros(1, 9, 384))
                require(out.shape == (1, 9, 384) and torch.isfinite(out).all(), f"Cap contract: {path}")
                counts[path] = sum(p.numel() for p in layer.parameters())
    total = sum(counts.values())
    extra = total - len(PREFIXES) * (1152 * (384 + 1) + 384 * (384 + 1))
    require(total == 21677568 and extra == 8667648, "unexpected Cap mixer parameter count")
    result = dict(status="P0_CPU_CAP_CONSTRUCTION_PASS", cap_seed=CAP_SEED, input_width=384,
                  output_width=384, inner_width=640, heads=10, head_width=64, parameters=counts,
                  mixer_total=total, extra_over_T8=extra, construction=constructor,
                  entry_sha256=sha(Path(__file__).read_bytes()),
                  capacity_gate="pending real Mamba/CUDA active-parameter accounting")
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(result["status"], sha(target.read_bytes()))


if __name__ == "__main__":
    main()
