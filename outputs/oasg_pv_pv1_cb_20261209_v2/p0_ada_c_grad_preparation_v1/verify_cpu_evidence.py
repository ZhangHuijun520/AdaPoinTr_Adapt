"""Artificial test of the observation and derived-worker boundary."""

from pathlib import Path
import ast
import hashlib
import json
import sys

import torch

from gradient_evidence import chamfer_rows, guard_decision, observe_chamfer, parameter_rows, summary

HERE=Path(__file__).resolve().parent
CPU=HERE.parent/"p0_cpu_v1"
sys.path.insert(0,str(CPU))
from cpu_contract import bind_test_only_imports


def main():
    cd=bind_test_only_imports()
    from extensions import chamfer_dist
    torch.manual_seed(2026120801)
    a=[(torch.rand(2,k,3)+.07).requires_grad_() for k in (5,4,7)]
    b=[torch.rand(2,k,3) for k in (5,7,7)]
    vals=[cd(x,y) for x,y in zip(a,b)]
    target=torch.autograd.grad(.5*vals[0]+vals[1]+vals[2],a)
    captures=[]
    original=chamfer_dist._torch_chamfer_forward
    with observe_chamfer(chamfer_dist,cd,captures):
        values=[cd(x,y) for x,y in zip(a,b)]
    actual=torch.autograd.grad(.5*values[0]+values[1]+values[2],a)
    assert all(torch.equal(x,y) for x,y in zip(actual,target))
    assert all(torch.equal(x,y) for x,y in zip(vals,values)) and chamfer_dist._torch_chamfer_forward is original
    terms=chamfer_rows(captures)
    assert [r["term"] for r in terms]==["auxiliary_unweighted","coarse","dense"]
    assert all(len(r["per_example"])==2 and all(len(pair)==2 for pair in r["per_example"]) for r in terms)
    assert [r["scalar"]["value"] for r in terms]==[v.item() for v in vals]
    synthetic=torch.nn.ParameterDict({n:torch.nn.Parameter(torch.ones(2)) for n in
                                      ("rank","extra","nonfinite","zero","finite")})
    synthetic["nonfinite"].grad=torch.tensor([float("nan"),float("inf")])
    synthetic["zero"].grad=torch.zeros(2)
    synthetic["finite"].grad=torch.ones(2)
    rows=parameter_rows(synthetic,{id(synthetic["rank"])})
    names=guard_decision(rows)["failing_names"]
    assert set(names)=={"extra","nonfinite"}
    assert summary(torch.tensor(float("nan")))["value"] is None
    assert {r["name"]:r["state"] for r in rows}==dict(extra="missing",finite="finite",
                                                    nonfinite="nonfinite",rank="missing",zero="zero")
    trace=HERE/"run_ada_c_grad_once.py"
    syntax=ast.parse(trace.read_bytes())
    calls=[x.func for x in ast.walk(syntax) if isinstance(x,ast.Call)]
    assert sum(isinstance(x,ast.Attribute) and x.attr=="backward" for x in calls)==1
    assert not any(isinstance(x,ast.Attribute) and x.attr in ("step","AdamW") for x in calls)
    identities={f:hashlib.sha256((HERE/f).read_bytes()).hexdigest() for f in
                ("run_ada_c_grad_once.py","gradient_evidence.py","derive_diagnostic.py","verify_cpu_evidence.py")}
    print(json.dumps(dict(status="ARTIFICIAL_CPU_EVIDENCE_PASS",three_original_cd_calls=len(captures),
                          identical_loss_and_coordinate_gradients=True,fixture_gate_failures=names,
                          captured_states=rows,bindings=identities,real_cases=0,cuda_calls=0,optimizer_steps=0)))


if __name__=="__main__":
    main()
