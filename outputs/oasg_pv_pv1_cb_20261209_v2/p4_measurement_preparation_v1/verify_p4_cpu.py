"""Targeted CPU regression for P4 measurement and dispatch contracts."""

from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

import numpy as np
import torch

import p4_launch_once as launch
import p4_measure_once as worker
from prepare_p4_request import CPU, config


def rejected(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("invalid contract accepted")


def array_id(array):
    return hashlib.sha256(array.tobytes()).hexdigest()


def test_batch(folder):
    x = np.arange(3*8192,dtype=np.float32).reshape(8192,3)/8192
    batch = []
    for i in range(8):
        d,g = x+i,x-i
        path = folder/f"case{i}.npz"
        np.savez(path,partial=d,implant=g)
        batch.append(dict(case_id=f"case{i}",remote_path=str(path),bytes=path.stat().st_size,sha256=launch.digest(path),
                          d8_row_bytes_sha256=array_id(d),g8_row_bytes_sha256=array_id(g)))
    d,g = np.stack([x+i for i in range(8)]),np.stack([x-i for i in range(8)])
    fold=dict(training_batch=batch,batch_stack=dict(d8_stack_sha256=array_id(d),g8_stack_sha256=array_id(g)))
    actual = worker.batch_arrays(np,fold)
    assert np.array_equal(actual[0],d) and np.array_equal(actual[1],g)
    center=np.array([102.2,98.4,55.2],dtype=np.float64)
    scale=121.89520088994482
    assert np.array_equal(worker.normalize(np,x.astype(np.float64)*scale+center,center,scale),x)
    rejected(lambda: worker.batch_arrays(np,fold | {"training_batch":batch[::-1]}))


def test_optimizer():
    def make(model):
        return torch.optim.AdamW([{"params":[model.bias],"weight_decay":0.},
                                  {"params":[model.weight],"weight_decay":.0005}],lr=.0001)
    terminal=torch.nn.Linear(3,3)
    opt=make(terminal)
    terminal(torch.ones(1,3)).sum().backward()
    opt.step()
    for state in opt.state.values():
        state["step"].fill_(3900)
    for group in opt.param_groups:
        group["lr"]=.00002
    saved=opt.state_dict()
    worker.check_saved_optimizer(saved,2)
    restored_model=copy.deepcopy(terminal)
    fresh_model=copy.deepcopy(terminal)
    restored=worker.configure_optimizer(make,restored_model,copy.deepcopy(saved),True)
    fresh=worker.configure_optimizer(make,fresh_model,copy.deepcopy(saved),False)
    assert len(restored.state)==2 and not fresh.state
    for model,optimizer,step in ((restored_model,restored,3901),(fresh_model,fresh,1)):
        optimizer.zero_grad(set_to_none=True)
        model(torch.ones(1,3)).sum().backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),10,error_if_nonfinite=True)
        optimizer.step()
        assert len(optimizer.state)==2 and all(int(s["step"])==step for s in optimizer.state.values())
        assert all(g["lr"]==.00002 for g in optimizer.param_groups)
    assert all(int(s["step"])==3900 for s in saved["state"].values())
    rejected(lambda:worker.check_saved_optimizer({"state":{}},2))


def test_timing():
    calls=[]
    class Event:
        def record(self):
            calls.append("event")
        def elapsed_time(self,_):
            return 1.0
    class Cuda:
        def synchronize(self): calls.append("sync")
        def reset_peak_memory_stats(self): calls.append("reset")
        def memory_allocated(self): return 1
        def memory_reserved(self): return 2
        def max_memory_allocated(self): return 3
        def max_memory_reserved(self): return 4
        def Event(self,enable_timing):
            assert enable_timing
            return Event()
    class Runtime:
        cuda=Cuda()
    def op():
        calls.append("op")
        return 3
    value, row = worker.timing(Runtime,op,True)
    assert value==3 and row["cuda_ms"]==1 and row["added_allocated"]==2
    assert calls==["sync","reset","event","op","event","sync"]
    calls.clear()
    assert worker.timing(Runtime,op,False)[1]["cuda_ms"] is None
    assert calls==["sync","reset","op","sync"]


def test_launch(q, folder):
    m=q["measurement"]
    jobs=[job for fold in m["fold_order"] for job in launch.planned_jobs(m,fold)]
    assert len(jobs)==144 and Counter(job[0] for job in jobs)=={"C":72,"D":72}
    mutated=copy.deepcopy(m)
    mutated["folds"]["D"]["schedule"]["net_e2e"][0]["models"].reverse()
    rejected(lambda:launch.validate_schedule(mutated))
    path=folder/"cold.jsonl"
    job=jobs[0]
    fold,arm,(phase,),case,session=job
    base=dict(fold=fold,arm=arm,case_id=case,session=session,phase=phase)
    rows=[base | dict(kind="telemetry_before"),
          base | dict(kind="sample",index=1,warmup=False,host_ms=.5,cuda_ms=.3,
                      base_allocated=2,base_reserved=3,peak_allocated=4,peak_reserved=5),
          base | dict(kind="telemetry_after"),base | dict(kind="terminal",optimizer_updates=0)]
    path.write_text("\n".join(map(json.dumps,rows)),encoding="utf-8")
    assert launch.validate_unit(path,m,job,24564)["timed"]==1
    path.write_text("\n".join(map(json.dumps,rows[:-1])),encoding="utf-8")
    rejected(lambda:launch.validate_unit(path,m,job,24564))
    out=folder/"run"
    attempts=[]
    def fail(*args):
        attempts.append(args[2])
        raise ValueError("synthetic loss of worker")
    with patch.object(launch,"preflight",return_value={"gpu":{"total_mib":"24564"}}), \
         patch.object(launch,"host_memory",return_value=1<<40), \
         patch.object(launch,"smi",return_value=""), \
         patch.object(launch,"execute_unit",side_effect=fail):
        rejected(lambda:launch.run(q | {"output":str(out),"limits":{"disk_min_bytes":0,
                                                                    "host_available_min_bytes":0}},"fixture"))
    assert attempts==[job]
    assert json.loads((out/"attempt.json").read_bytes())["automatic_retry"] is False
    assert json.loads((out/"completion.json").read_bytes())["status"]=="FAILED"


def main():
    torch.set_num_threads(2)
    q=config()
    with tempfile.TemporaryDirectory() as directory:
        folder=Path(directory).resolve()
        test_batch(folder)
        test_optimizer()
        test_timing()
        test_launch(q,folder)
    launch.write_exclusive(CPU,dict(status="CPU_CONTRACT_PASS",entry_files=q["payload"],torch=str(torch.__version__),
        tested=["D8/G8 row and batch hashes, order rejection","D8 normalization replay",
                "true CPU AdamW terminal restore and first allocation at terminal LR","synchronization and event boundaries",
                "full schedule, tamper rejection, missing sample rejection and exclusive failure evidence"],
        real_model_forwards=0,cuda_calls=0))
    print(CPU)


if __name__=="__main__":
    main()
