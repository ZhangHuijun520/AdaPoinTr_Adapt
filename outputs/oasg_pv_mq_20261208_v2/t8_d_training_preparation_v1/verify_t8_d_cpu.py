"""Exercise the full artificial graph with the production T8 paired-state loader."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

import numpy as np
import torch

import pv_mq_t8_d_train as entry

HERE = Path(__file__).resolve().parent
PHASE = HERE.parent
sys.path.insert(0,str(PHASE/"p0_cpu_v1"))
import p0_cpu_contract as cpu


def main():
    entry.need(torch.version.cuda is None,"CPU regression")
    torch.set_num_threads(2)
    pins = json.loads(cpu.J0.read_bytes())
    assets = {k:v for k,v in pins.items() if k.startswith(("D/implementation/","parent_sources/"))
              or k in ("v2_plan","T_adapter","oasg_head_initializer")}
    model,_,attention,_ = cpu.construct(assets,torch,np)
    helper = SimpleNamespace(tensor_sha=lambda t:entry.digest(t.detach().contiguous().numpy().tobytes()))
    def state(model,hash_tensor):
        return {k:dict(shape=list(t.shape),dtype=str(t.dtype),bytes=t.numel()*t.element_size(),sha256=hash_tensor(t))
                for k,t in model.state_dict().items()}
    def state_sha(model):
        return entry.digest(json.dumps(state(model,helper.tensor_sha),sort_keys=True).encode())
    helper.state_sha=state_sha
    p0=SimpleNamespace(PREFIXES=cpu.PREFIXES,state=state,complementary=lambda q:{k:v for k,v in q.items() if not cpu.is_replaced(k)})
    before = state_sha(model)
    common = entry.digest(json.dumps(p0.complementary(state(model,helper.tensor_sha)),sort_keys=True,separators=(",",":")).encode())
    # Establish the expected replacement state using an independently constructed fixture.
    reference,_,_,_ = cpu.construct(assets,torch,np)
    attention.attention_arm(reference)
    expected = dict(common_ledger_sha256=common,expected_per_arm_sha256=dict(T8=state_sha(reference)))
    del reference
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        p=Path(temp)/"shared.pth"
        torch.save(dict(base_model=model.state_dict(),run_identity={**entry.IDENTITY,"variant":"M8"}),p)
        binding=dict(path=str(p),bytes=p.stat().st_size,sha256=entry.file_sha(p),state_keys=len(model.state_dict()),
                     independently_recomputed_state_sha256=before)
        with torch.no_grad():
            next(model.parameters()).add_(1)
        try:
            entry.install_paired_initial(torch,model,{**binding,"sha256":"0"*64},helper,p0,attention,expected)
        except ValueError as error:
            entry.need(str(error).startswith("binding:"),"wrong mutation rejection")
        else:
            raise ValueError("wrong initial hash accepted")
        observed=entry.install_paired_initial(torch,model,binding,helper,p0,attention,expected)
        entry.need(observed==expected["expected_per_arm_sha256"]["T8"],"fixture T8 init")
    with torch.no_grad():
        observed_graph=cpu.check_forward(torch,model,"T8")
    p=PHASE/"m8_d_training_preparation_v1/post_training_freeze_audit_v1/PV_MQ_T8_D_pair_prerequisites_v1.json"
    paired=json.loads(p.read_bytes())
    pair=json.loads((PHASE/"foldd_pair_contract_v1/PV_MQ_FOLDD_pair_contract_v1.json").read_bytes())
    entry.verify_paired_rng(torch,np,pair["rng"]["cpu_reference"],paired["expected_start_rng"],False)
    try:
        entry.verify_paired_rng(torch,np,pair["rng"]["cpu_reference"],
                                {**paired["expected_start_rng"],"python_state_sha256":"0"*64},False)
    except ValueError as error:
        entry.need(str(error)=="M8/T8 starting RNG mismatch","negative RNG")
    else:
        raise ValueError("wrong paired RNG accepted")
    entry.emit(HERE/"PV_MQ_T8_D_CPU_regression_v1.json",
               dict(status="T8_D_PAIR_CPU_CONTRACT_PASS",entry_sha256=entry.file_sha(HERE/"pv_mq_t8_d_train.py"),
                    paired_receipt_sha256=entry.file_sha(p),replacement_count=22,
                    artificial_model_forward_calls=1,train_steps=0,cuda_calls=0,
                    output_shapes=[observed_graph["coarse"],observed_graph["dense"]],
                    strict_round_trip=True,bad_checkpoint_rejected=True,bad_rng_rejected=True,
                    cpu_rng_match=True,cuda_rng_validation="bound for production first step",
                    batch_contract_sha256=paired["order_file_sha256"]))
    print("T8_D_PAIR_CPU_CONTRACT_PASS")


if __name__=="__main__":
    main()
