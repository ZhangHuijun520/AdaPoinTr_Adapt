"""CPU checks for Fold C roster, prediction budget, input and terminal loader."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
import torch

import freeze_foldc_native210_request as freeze
import pv_mq_foldc_native210_once as worker


def reject(call, text):
    try:
        call()
    except ValueError as e:
        worker.need(text in str(e), str(e))
    else:
        raise ValueError(f"expected rejection: {text}")


def main():
    q, scope = freeze.build()
    source = scope["cases"]
    budget = worker.Budget(source)
    reject(lambda: budget.claim("T8", source[0]), "forward order/budget")
    for arm in worker.ARMS:
        for cid in source:
            budget.claim(arm,cid)
    reject(lambda: budget.claim("T8", source[-1]), "forward order/budget")

    with TemporaryDirectory(dir=freeze.HERE) as temporary:
        folder = Path(temporary).resolve()
        path = folder / "test.npz"
        x = np.linspace(-1,1,8192*3,dtype=np.float32).reshape(8192,3)
        np.savez(path,partial=x,implant=np.array([np.nan]))
        norm = scope["inputs"][0]["normalization"]
        row = dict(input=freeze.record(path),partial_array_sha256=worker.digest(x.tobytes()),normalization=norm)
        actual, center, scale = worker.read_partial(np,row)
        worker.need(np.array_equal(actual,x) and np.array_equal(center,norm["center"]) and scale==norm["scale"],
                    "C frozen transform and partial-only input")
        reject(lambda: worker.read_partial(np,{**row,"partial_array_sha256":"0"*64}),"frozen D8 array identity")
        model = torch.nn.Linear(2,3)
        orig = {k:t.clone() for k,t in model.state_dict().items()}
        sha = lambda m: worker.digest(b"".join(v.detach().numpy().tobytes() for v in m.state_dict().values()))
        want = sha(model)
        helper = SimpleNamespace(state_sha=sha)
        state = folder/"terminal.pth"
        for arm in worker.ARMS:
            for fold in ("D","C"):
                torch.save(dict(base_model=orig, scq_prime_run_identity=dict(variant=arm,fold=fold,seed=worker.SEED),
                                updates=3900,epoch=99,stage="BCSP_INPUT_DENSITY_V1"),state)
                binding = dict(**freeze.record(state),state_sha256=want)
                if fold=="D":
                    reject(lambda: worker.load_final(torch,model,helper,binding,arm),"terminal checkpoint identity")
                else:
                    worker.load_final(torch,model,helper,binding,arm)
        scoped = dict(q,stage=str(folder),output=str(folder/"out"))
        scoped["payload"] = {**q["payload"],freeze.SCOPE:{}}
        request = folder/freeze.REQUEST
        worker.emit(request,scoped)
        result = worker.read_request(request,worker.file_hash(request),folder,folder/"out")
        worker.need(result==scoped,"C request loader")
        reject(lambda:worker.read_request(request,"0"*64,folder,folder/"out"),"authorized full SHA256")
    worker.emit(freeze.HERE/freeze.CPU,dict(status="FOLDC_NATIVE210_CPU_CONTRACT_PASS",
                entry_sha256=worker.file_hash(freeze.HERE/freeze.ENTRY),checkpoint_loader_test="CPU fixture",
                real_C_constructor_source="Previously audited T8_C constructor adapter reused",
                mixed_fold_checkpoint_rejected=True,exact_state_reload=True,model_calls=0,optimizer_steps=0,
                checked_slots=budget.started,diagnostics=scope["diagnostics"],labels_read=0))
    print("FOLDC_NATIVE210_CPU_CONTRACT_PASS")


if __name__=="__main__":
    main()
