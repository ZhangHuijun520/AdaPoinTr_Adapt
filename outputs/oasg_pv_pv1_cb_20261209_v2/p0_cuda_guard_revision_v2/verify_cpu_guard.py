"""Validate the revised guard on the actual Ada model with artificial CPU inputs."""
import json
from pathlib import Path
import sys

import torch

from gradient_guard import ADA_UNUSED_ENCODER_NORM, gradient_parameters

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p0_cpu_v1"))
from cpu_contract import bind_test_only_imports
import cb_adapter as cb


def expect_failure(lookup, name, value, model, expected):
    p = lookup[name]
    prior = p.grad
    p.grad = value
    try:
        gradient_parameters("Ada8-DN",model,torch)
    except ValueError as exc:
        assert str(exc)==expected+name, exc
    else:
        raise AssertionError("forbidden gradient passed")
    finally:
        p.grad = prior


def main():
    torch.set_num_threads(2)
    torch.manual_seed(2026120801)
    cd=bind_test_only_imports()
    model=cb.construct("Ada8-DN").train()
    model.loss_func=cd
    # A small artificial residual cloud still exercises both FPS levels and full 8K output.
    d=torch.rand(2,560,3)-.5
    g=torch.rand(2,8192,3)-.45
    result=cb.normalize_output("Ada8-DN",model(d),True)
    total,_=cb.loss("Ada8-DN",model,result,g,0,cd)
    total.backward()
    named=dict(model.named_parameters())
    rank={f"base_model.query_ranking.{n}" for n,_ in model.base_model.query_ranking.named_parameters()}
    missing={n for n,p in named.items() if p.grad is None}
    assert missing==rank|set(ADA_UNUSED_ENCODER_NORM)
    assert len(gradient_parameters("Ada8-DN",model,torch))==len(named)==332
    active=next(n for n,p in named.items() if p.grad is not None)
    expect_failure(named,active,None,model,"unexpected missing gradient: ")
    for name in (active,ADA_UNUSED_ENCODER_NORM[0],sorted(rank)[0]):
        for x in (float("nan"),float("inf")):
            expect_failure(named,name,torch.full_like(named[name],x),model,"nonfinite gradient: ")
    flat=torch.nn.Linear(3,2)
    flat(torch.ones(1,3)).sum().backward()
    gradient_parameters("PCN8",flat,torch)
    flat.weight.grad=None
    try:
        gradient_parameters("PCN8",flat,torch)
    except ValueError as exc:
        assert str(exc)=="unexpected missing gradient: weight"
    else:
        raise AssertionError("PCN accepted a missing gradient")
    print(json.dumps(dict(status="CPU_GUARD_REGRESSION_PASS",actual_ada_construction=True,parameters=len(named),
                          finite_gradients=len(named)-len(missing),allowed_missing=sorted(missing),
                          reject_unexpected_missing=True,reject_nan=True,reject_inf=True,
                          reject_nan_inf_even_for_allowed_names=True,pcn_missing_policy_unchanged=True,
                          real_input_count=0,cuda_calls=0,optimizer_updates=0)))


if __name__=="__main__":
    main()
