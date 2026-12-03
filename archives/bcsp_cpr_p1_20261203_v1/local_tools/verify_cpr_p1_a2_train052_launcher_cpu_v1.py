"""Artificial fixtures for the production a2 launcher and its shared limits."""

import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

import cpr_p1_a2_train052_launcher_v1 as launcher
import verify_cpr_p1_a2_pilot_cpu_v1 as core_fixture


def rejects(callback, expected):
    try:
        callback()
    except (ValueError, RuntimeError) as err:
        assert expected in str(err), str(err)
    else:
        raise AssertionError(expected)


def write_json(path, obj):
    path.write_text(json.dumps(obj), encoding="utf-8")
    return launcher.digest(path)


def test(tmp):
    root = core_fixture.ROOT
    core = root / "local_tools/cpr_p1_a2_pilot_v1.py"
    entry = Path(launcher.__file__).resolve()
    fields = dict(wall_seconds=1200, rss_bytes=8*launcher.GIB, output_bytes=8*launcher.GIB,
                  phase_output_bytes=4*launcher.GIB-2**20, start_disk_bytes=16*launcher.GIB,
                  gpu_allocated_bytes=12*launcher.GIB)
    fixture = tmp / "masks"
    fixture.mkdir()
    header = ("NRRD0005\ntype: uint8\ndimension: 3\nsizes: 4 4 4\nencoding: gzip\n"
              "space directions: (2,0,0) (0,3,0) (0,0,4)\nspace origin: (5,6,7)\n\n").encode()
    masks = []
    for axis in (1, 2):
        data = np.zeros((4, 4, 4), np.uint8)
        data[axis, 2, 2] = 1
        path = fixture / f"{axis}.nrrd"
        path.write_bytes(header + gzip.compress(data.tobytes(order="F")))
        masks.append(core_fixture.record(path))
    ref = dict(output=str(tmp / "references"), entry=core_fixture.record(core),
               reader=core_fixture.record(root/"outputs/cranial_geometry_diagnostic_20261023/analyze_raw_pairs_v1.py"),
               metrics=core_fixture.record(root/"outputs/cranial_bcsp_geov1_20261024/development_eval_v1/bcsp_eval_metrics_v1.py"),
               protected_data_roots=[str(fixture)],
               rows=[dict(case_id=cid, source_id="train:052", defective=masks[0], implant=masks[1],
                          reference_expectation=dict(E_area_mm2=40., J_area_mm2=12.))
                     for cid in core_fixture.a2.CASES])
    q = dict(schema="bcsp-cpr-p1-a2-final-v1", status="AWAITING_EXPLICIT_AUTHORIZATION",
             execution_authorized=False, single_attempt=True, controller=core_fixture.record(entry),
             local_python=sys.executable, attempt_root=str(tmp/"attempt"), budget=fields,
             reference=ref, hpc_command=["fake-hpc"],
             visible=dict(gpu_uuid="GPU-fixture", python="/fixture/python",
                          controller="/fixture/launcher", path="/fixture/request", sha256="2"*64))
    rp, ap = tmp/"request.json", tmp/"authorization.json"
    args = SimpleNamespace(request=str(rp), request_sha=write_json(rp, q), authorization=str(ap))
    args.authorization_sha = write_json(ap, dict(request_sha256=args.request_sha,
                                                 explicit_user_authorization=False))
    rejects(lambda: launcher.execute(args), "separate final authorization")
    assert not (tmp/"attempt").exists()
    args.authorization_sha = write_json(ap, dict(request_sha256=args.request_sha,
                                                 explicit_user_authorization=True))
    calls = []

    def run(command, seconds, rss, env, stdin_text=None):
        calls.append(seconds)
        if command[0] == "fake-hpc":
            assert "timeout -k 1" in command[-1] and args.request_sha in command[-1]
            return "CPR_A2_RESULT " + json.dumps(dict(phase="visible", counts=launcher.COUNTS["visible"], bytes=1))
        time.sleep(1.1)
        return original(command, seconds, rss, env, stdin_text)

    original = launcher.supervise
    with patch.object(launcher, "supervise", run):
        launcher.execute(args)
        rejects(lambda: launcher.execute(args), "fresh output")
    assert len(calls) == 2 and calls[1] < calls[0] <= 1200
    assert (tmp/"attempt/completion.json").is_file()
    too_big = dict(phase="visible", counts=launcher.COUNTS["visible"], bytes=fields["phase_output_bytes"]+1)
    rejects(lambda: launcher.result("CPR_A2_RESULT " + json.dumps(too_big), "visible", fields["phase_output_bytes"]),
            "budget/count")
    rejects(lambda: launcher.remaining(2, now=lambda: 2.5), "wall clock exhausted")
    rejects(lambda: original([sys.executable,"-c","import time;time.sleep(2)"], .1, 8*launcher.GIB, {}),
            "subprocess wall limit")
    rejects(lambda: original([sys.executable,"-c","import time;time.sleep(2)"], 2, 1, {}),
            "subprocess CPU RSS limit")
    bad = subprocess.run([sys.executable, "-I", "-B", "-c",
        "import runpy,sys; q=runpy.run_path(sys.argv[1]); q['add_data_boundary']("
        "{'phase':'reference','rows':[],'protected_data_roots':[],'output':sys.argv[2]}); open(sys.argv[3],'rb')",
        str(entry), str(tmp/"unused"), masks[0]["path"]], capture_output=True, timeout=20)
    assert bad.returncode and b"blocked out-of-phase data access" in bad.stderr


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        test(Path(directory).resolve())

    print("PASS real artificial reference subprocess, mocked remote handoff, authorization/repeat refusal, "
          "shared wall and output gates, watchdog, data denial")


