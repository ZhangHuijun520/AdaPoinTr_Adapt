"""Exercise the production worker using frozen file bytes and a CPU-only model fixture."""
import json
from pathlib import Path
import tempfile
import types
import sys

import numpy as np
import torch

import pv_mq_m8_d_train as worker

HERE = Path(__file__).resolve().parent
PHASE = HERE.parent
PAIR = PHASE/"foldd_pair_contract_v1"


def load(path):
    return json.loads(path.read_bytes())


def source(name, path, sha=None):
    path = Path(path)
    raw = path.read_bytes()
    worker.need(sha is None or worker.digest(raw)==sha, name)
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    sys.modules[name] = mod
    exec(compile(raw,str(path),"exec",dont_inherit=True),vars(mod))
    return mod


def state_sha(model, parameters_only=False):
    tensors = model.parameters() if parameters_only else model.state_dict().values()
    return worker.digest(b"".join(t.detach().contiguous().numpy().tobytes() for t in tensors))


def main():
    torch.set_num_threads(2)
    worker.need(torch.version.cuda is None, "CPU fixture")
    pair = load(PAIR/"PV_MQ_FOLDD_pair_contract_v1.json")
    pins = load(PHASE/"j0_readonly_v1/PV_MQ_J0_asset_manifest_v1.json")
    root = PHASE.parents[1]
    adapter = root/"deliverables/cranial_bcsp_mamba_P1_20261106_v2/payload/parent_source_snapshot/tools/bcsp_adapter.py"
    package = types.ModuleType("tools")
    package.__path__ = [str(adapter.parent)]
    sys.modules["tools"] = package
    source("tools.bcsp_adapter",adapter)
    for name,key in (("bcsp_training_contract_v1","contract"),("bcsp_training_runtime_v1","training_runtime")):
        pin = pins[f"D/implementation/{key}"]
        source(name,pin["path"],pin["sha256"])
    runtime = sys.modules["bcsp_training_runtime_v1"]
    contract = sys.modules["bcsp_training_contract_v1"]
    order = load(PAIR/"PV_MQ_FOLDD_order_v1.json")
    fields = load(PAIR/"PV_MQ_FOLDD_training_rows_v1.json")
    by_id = {r["case_id"]:r for r in fields}
    wanted = set(by_id)
    rows = {r["case_id"]:r for line in Path(pins["D/point_manifest"]["path"]).read_bytes().splitlines()
            if (r:=json.loads(line))["case_id"] in wanted}
    ordered = [rows[c] for c in order["case_ids"]]
    contract.validate_order(order,order["case_ids"])
    data_root = Path(pins[f"D8_G8/{order['case_ids'][0]}"]["path"]).parent.parent
    dataset = worker.dataset_type(runtime)(data_root,ordered,sorted({r["source_id"] for r in ordered}),by_id)
    result = {}
    for epoch in (0,99):
        x,y,ids,_ = next(iter(runtime.make_loader(dataset,order,epoch)))
        worker.need(list(ids)==order["epochs"][epoch]["batches"][0] and x.shape==y.shape==(8,8192,3),
                    "first batch replay")
        result[str(epoch)] = list(ids)
    case = order["case_ids"][0]
    tampered = {**by_id,case:{**by_id[case],"d8_row_bytes_sha256":"0"*64}}
    bad = worker.dataset_type(runtime)(data_root, ordered, sorted({r["source_id"] for r in ordered}),tampered)
    try:
        bad[0]
    except ValueError as exc:
        worker.need(str(exc)==f"training row bytes: {case}", "wrong fail reason")
    else:
        raise ValueError("changed point rows accepted")

    class StartVerified(Exception):
        pass

    class Resources:
        def before_step(self, step):
            worker.need(step==0, "before first update")
            observed = worker.seed_start(torch,np,pair["rng"]["cpu_reference"],False)
            worker.need(observed==worker.rng(torch,np,False), "first forward RNG")
            raise StartVerified

    class Model(torch.nn.Linear):
        def forward(self, _x):
            raise AssertionError("CPU contract stops before model forward")

    model = Model(3,3)
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        out = Path(td).resolve()
        initial = state_sha(model)
        sha = worker.save_initial(torch,out,model,state_sha,initial)
        worker.need(sha==worker.file_sha(out/"initial_state.pth"), "initial readback")
        try:
            worker.save_initial(torch,out,model,state_sha,initial)
        except FileExistsError:
            worker.need(worker.file_sha(out/"initial_state.pth")==sha,"existing bytes")
        else:
            raise ValueError("overwrite accepted")
        temp,final = out/"test.partial",out/"ckpt-last.pth"
        torch.save({"base_model":model.state_dict(),"updates":3900},temp)
        final_sha = worker.publish_checkpoint(torch,temp,final,lambda x:worker.need(x["updates"]==3900,"final schema"))
        worker.need(not temp.exists() and worker.file_sha(final)==final_sha, "final readback")
        lifecycle = worker.bind_lifecycle(runtime,lambda *_:None,lambda:None,lambda p:p)
        try:
            lifecycle(model,lambda epoch:runtime.make_loader(dataset,order,epoch),ordered,order,out,
                      device="cpu",numeric_check=lambda _:None,resources=Resources(),knn_enable=lambda:None,
                      state_fingerprint=state_sha,run_identity=worker.IDENTITY)
        except StartVerified:
            pass
        else:
            raise ValueError("lifecycle first-step boundary missed")
    worker.emit(HERE/"PV_MQ_M8_D_CPU_regression_v1.json",
                dict(status="PRODUCTION_CPU_CONTRACT_PASS", entry_sha256=worker.file_sha(HERE/"pv_mq_m8_d_train.py"),
                     pair_contract_sha256=worker.file_sha(PAIR/"PV_MQ_FOLDD_pair_contract_v1.json"),
                     first_batches=result, rejected_changed_rows=True, initial_write_readback=True,
                     initial_overwrite_rejected=True, final_publication_readback=True,
                     production_lifecycle_first_step_rng_pass=True, optimizer_updates=0, model_forwards=0))
    print("PRODUCTION_CPU_CONTRACT_PASS")


if __name__ == "__main__":
    main()
