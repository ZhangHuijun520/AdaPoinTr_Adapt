"""Test the production M8 initialization path with a guarded CPU checkpoint."""

import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
import torch

import pv_mq_m8_c_train as m

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
T = ROOT / "t8_c_training_preparation_v1"
sys.path.insert(0, str(T))
import pv_mq_t8_c_train as c

D = ROOT / "t8_d_training_preparation_v1/pv_mq_t8_d_train.py"


def pin(path):
    raw = path.read_bytes()
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def main():
    m.need(torch.__version__ == "2.4.1+cpu" and torch.version.cuda is None, "CPU-only fixture")
    life = c.configure_lifecycle(c.load_exact(pin(D), "fixture_lifecycle"))
    life.IDENTITY = m.IDENTITY.copy()
    torch.manual_seed(4105)
    original = torch.nn.Linear(4, 5)
    reloaded = torch.nn.Linear(4, 5)
    model = SimpleNamespace()
    model.tensor_sha = lambda a: m.digest(a.detach().contiguous().numpy().tobytes())
    model.state_sha = lambda mod: m.digest(b"".join(model.tensor_sha(a).encode() for a in mod.state_dict().values()))
    p0 = SimpleNamespace(state=lambda mod, tensor_sha: {k:tensor_sha(v) for k,v in mod.state_dict().items()},
                         complementary=lambda ledger: ledger)
    state = model.state_sha(original)
    common = m.digest(json.dumps(p0.state(original,model.tensor_sha),sort_keys=True,separators=(",",":")).encode())
    want = dict(expected_per_arm_sha256=dict(M8=state), common_ledger_sha256=common)
    with TemporaryDirectory(dir=HERE) as folder:
        root = Path(folder).resolve()
        tdir = root / "T"
        mdir = root / "M"
        tdir.mkdir()
        mdir.mkdir()
        mother = c.save_state(torch,life,tdir,original,model,m.IDENTITY,state,"shared_m8_initial")
        permitted = c.file_guard(mdir,{Path(mother["path"])})
        active = True
        def hook(event,args):
            if active:
                permitted(event,args)
        sys.addaudithook(hook)
        try:
            for bad, reason in (({**mother,"sha256":"0"*64},"binding:"),
                                ({**mother,"state_sha256":"0"*64},"mother-state contract")):
                try:
                    m.initialize_m8(torch,c,life,p0,reloaded,model,mdir,dict(initial_state=want,m8_initial=bad))
                except ValueError as error:
                    m.need(reason in str(error), "intended rejection")
                else:
                    raise ValueError("bad mother accepted")
            observed = m.initialize_m8(torch,c,life,p0,reloaded,model,mdir,dict(initial_state=want,m8_initial=mother))
            m.need(observed["state_sha256"] == state and life.file_sha(Path(mother["path"])) == mother["sha256"],
                   "M8 snapshot and immutable mother")
            for path, mode in ((tdir/"shared_m8_initial.pth","r+b"), (mdir/"unbound.pth","rb")):
                try:
                    path.open(mode)
                except ValueError:
                    pass
                else:
                    raise ValueError("file guard accepted unauthorized access")
        finally:
            active = False

    t = json.loads((T / "PV_MQ_T8_C_request_v1.json").read_bytes())
    result = life.verify_paired_rng(torch,np,t["cpu_rng_reference"],t["expected_start_rng"],False)
    m.need(result["torch_cpu_state_sha256"] == t["expected_start_rng"]["torch_cpu_state_sha256"], "first-step RNG")
    # Exercise the exact stage-aware mapping with harmless preflight callbacks.
    bound = []
    stage = m.STAGE
    q = dict(stage=stage, controls=t["controls"],
             payload={name: {"path": str(PurePosixPath(stage)/name)} for name in (m.ENTRY,m.LAUNCH)})
    m.validate_bindings(q, lambda r: bound.append(r["path"]))
    m.need(len(bound) == 8, "two local and six reused frozen bindings")
    output = dict(status="M8_C_PAIR_CPU_CONTRACT_PASS", source_sha256=pin(HERE/m.ENTRY)["sha256"],
                  t8_entry_sha256=pin(T/c.ENTRY)["sha256"], lifecycle_sha256=pin(D)["sha256"],
                  strict_guarded_mother_replay=True, source_mother_unchanged=True, wrong_pin_rejected=True,
                  opposite_stage_write_rejected=True, unbound_array_read_rejected=True,
                  starting_CPU_rng_matched=True, binding_rows=len(bound), artificial_model=True,
                  cuda_calls=0, optimizer_steps=0)
    with (HERE/"PV_MQ_M8_C_CPU_regression_v1.json").open("x",encoding="utf8",newline="\n") as f:
        json.dump(output,f,sort_keys=True);f.write("\n")
    print(output["status"])


if __name__=="__main__":
    main()
