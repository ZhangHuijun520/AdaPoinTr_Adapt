"""Artificial only. Exercise frozen NRRD geometry and the real FC replay adapter."""

import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cpr_p1_a2_pilot_v1 as a2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]


def record(path):
    return dict(path=str(path), bytes=path.stat().st_size, sha256=a2.sha(path.read_bytes()))


def reference_fixture(out):
    header = ("NRRD0005\ntype: uint8\ndimension: 3\nsizes: 4 4 4\nencoding: gzip\n"
              "space directions: (2,0,0) (0,3,0) (0,0,4)\nspace origin: (5,6,7)\n\n").encode()
    masks = np.zeros((2, 4, 4, 4), np.uint8)
    masks[0, 1, 2, 2] = masks[1, 2, 2, 2] = 1
    volumes = []
    for i in range(2):
        path = out / (str(i) + ".nrrd")
        path.write_bytes(header + gzip.compress(masks[i].tobytes(order="F")))
        volumes.append(record(path))
    entry = Path(a2.__file__).resolve()
    request = dict(schema="bcsp-cpr-p1-a2-execution-v1", phase="reference", single_attempt=True,
                   status="AWAITING_EXPLICIT_AUTHORIZATION", entry=record(entry), output=str(out/"once"),
                   limits=dict(seconds=60, rss_bytes=8*2**30, output_bytes=2**20),
                   reader=record(ROOT/"outputs/cranial_geometry_diagnostic_20261023/analyze_raw_pairs_v1.py"),
                   metrics=record(ROOT/"outputs/cranial_bcsp_geov1_20261024/development_eval_v1/bcsp_eval_metrics_v1.py"),
                   rows=[dict(case_id=cid, source_id="train:052", defective=volumes[0], implant=volumes[1],
                              reference_expectation=dict(E_area_mm2=40.,J_area_mm2=12.)) for cid in a2.CASES])
    rp, ap = out/"request.json", out/"auth.json"
    body = a2.json_bytes(request)
    auth = a2.json_bytes(dict(request_sha256=a2.sha(body), explicit_user_authorization=True))
    rp.write_bytes(body)
    ap.write_bytes(auth)
    command = [sys.executable, "-I", "-B", str(entry), "--request", str(rp), "--request-sha256", a2.sha(body),
               "--authorization", str(ap), "--authorization-sha256", a2.sha(auth)]
    trial = subprocess.run(command, capture_output=True, text=True, timeout=90)
    assert trial.returncode == 0, trial.stderr
    completion=json.loads((out/"once/completion.json").read_bytes())
    assert completion["counts"] == dict(cases=5,S_native=0,S_cached_FC=0,reference_pairs=5,loss=0,backward=0,optimizer_steps=0)
    for row in completion["reports"]:
        assert (row["A1_rows"],row["A2_rows"]) == (6,24)
        atom=row["artifact"]
        data=(out/"once"/atom["name"]).read_bytes()
        assert len(data)==atom["bytes"] and a2.sha(data)==atom["sha256"]
    trial=subprocess.run(command,capture_output=True,text=True,timeout=30)
    assert trial.returncode and "fresh pilot output" in trial.stderr


def fc_fixture():
    import torch
    from torch import nn

    fc=a2.load_source(record(ROOT/"outputs/bcsp_sbc_20261128_v2/p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py"),
                      "frozen_fc")

    class Head(nn.Module):
        def __init__(self):
            super().__init__()
            self.layer=nn.Module()
            self.layer.fc1=nn.Linear(768,512)
            self.layer.fc2=nn.Linear(512,96)

        def forward(self,x):
            return self.layer.fc2(self.layer.fc1(torch.cat((x,x),dim=-1))).reshape(-1,256,32,3)

    model=nn.Module()
    model.decode_head=Head()
    model.decoder_type,model.num_query,model.factor="fc",256,32
    model.eval().requires_grad_(False)
    h,q=torch.zeros(1,256,384),torch.ones(1,256,3)
    before=fc.fingerprint(model)
    with torch.no_grad():
        p=fc.replay_fc(model,h,q)[0].numpy()
        expected=(model.decode_head(h)+q.unsqueeze(-2)).reshape(8192,3).numpy()
    cached=dict(H=h[0].numpy(),Q=q[0].numpy(),parent_id=a2.PARENT)
    native=dict(cached,P0=expected)
    assert all(z["equal_bytes"] for z in a2.replay_identity(native,cached,p).values())
    mis=p.copy()
    mis[0,0]+=0.25
    bad=a2.replay_identity(native,cached,mis)
    assert not bad["S"]["equal_bytes"] and abs(bad["S"]["max_abs_normalized"]-.25)<1e-6
    assert fc.fingerprint(model)==before


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="fc":
        fc_fixture()
        print("PASS artificial CPU frozen FC replay and discrepancy evidence")
    else:
        with tempfile.TemporaryDirectory() as directory:
            reference_fixture(Path(directory).resolve())
        print("PASS artificial five-reference launcher and repeat refusal")
