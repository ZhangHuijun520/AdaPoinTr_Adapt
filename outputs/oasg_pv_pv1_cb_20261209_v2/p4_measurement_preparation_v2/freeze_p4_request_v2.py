"""Bind audited terminal state and test the real startup entry before freezing v2."""

import copy
import hashlib
import json
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

from p4_launch_once import HERE, REQUEST, digest, require, validate_checkpoint_bindings, validate_schedule, write_exclusive

V1 = HERE.parent / "p4_measurement_preparation_v1"
STEM = "PV1_CB_P4_same_gpu_measurement_mrb8dn"


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest(path))


def reviewed(name, sha):
    path = V1 / "transport_mrb8dn_v1" / f"{STEM}_{name}_v1.json"
    require(digest(path) == sha, str(path))
    return path


def build():
    old_path = V1 / "PV1_CB_P4_same_gpu_measurement_request_v1.json"
    old = pin(old_path)
    require(old["sha256"] == "df1788960c0f710950d7751fa682846d96aef8cbb7a108719516afaf31424a2e", "v1 identity")
    q = read(old_path)
    failure = reviewed("formal_failure_freeze_audit","79d676d60f898242acba2db647c5470ce77b6e76a1ef726f263596d0edc6c891")
    metadata = reviewed("failed_checkpoint_metadata_readonly","d0cb442da38d89b831e7e6993bea69ccfdbdee63068383d14b66c119c850b308")
    evidence, states = read(failure),read(metadata)
    require(evidence["request_sha256"] == states["request_sha256"] == old["sha256"]
            and evidence["evidence_sha256"][metadata.name] == digest(metadata), "failure audit linkage")
    m = q["measurement"]
    construction_pin = m["constructor_audit"]
    construction_path = Path(construction_pin["path"])
    require(pin(construction_path) == construction_pin, "construction audit identity")
    construction = read(construction_path)["models"]
    q["checkpoint_bindings"] = {}
    for fold, block in m["folds"].items():
        bindings = q["checkpoint_bindings"][fold] = {}
        for arm, checkpoint in block["checkpoints"].items():
            label = f"{arm}_{fold}"
            record = bindings[arm] = states["folds"][fold]["arms"][arm] | dict(
                fold=fold,arm=arm,checkpoint_sha256=checkpoint["sha256"])
            require(record["state_sha256"] == evidence["checkpoint_contract"][label]["terminal_metadata"]["state_sha256"],
                    label)
            if arm in ("M8","T8"):
                item = construction[label]["record"]
                preload = item["non_mixer_preload_sha256"]
                require(item["checkpoint_sha256"] == checkpoint["sha256"]
                        and preload == evidence["checkpoint_contract"][label]["expected_preload_sha256"],label)
                checkpoint["preload_sha256"] = record["non_mixer_preload_sha256"] = preload
    root = q["install_root"].removesuffix("_v1") + "_v2"
    assets = []
    for file in ("p4_launch_once.py","p4_measure_once.py"):
        record = pin(HERE/file)
        assets.append(record | {"path":f"{root}/{file}"})
    require(assets[1]["sha256"] == q["worker"]["sha256"], "unchanged measurement worker")
    q.update(schema="PV1_CB_P4_SAME_GPU_MEASUREMENT_REQUEST_V2",install_root=root,output=f"{root}/run",
             payload=assets,worker=assets[1],previous_request=old, failure_audit=pin(failure),
             terminal_metadata_audit=pin(metadata),requires_fresh_remote_preflight=True)
    q["measurement"]["proposed_output_root"] = root
    q.pop("cpu_validation")
    q["historical_remote_readiness"] = q.pop("remote_readiness")
    validate_checkpoint_bindings(q)
    validate_schedule(q["measurement"])
    return q


def verify_entry(q):
    with tempfile.TemporaryDirectory() as scratch:
        here = Path(scratch).resolve()
        entry = here / "p4_launch_once.py"
        shutil.copyfile(HERE/entry.name,entry)
        fixture = copy.deepcopy(q)
        fixture["measurement"]["measurement_device"]["host"] = socket.gethostname()
        fixture.update(install_root=str(here),output=str(here/"run"),
                       python=q["python"] | {"path":str(Path(sys.executable).resolve())})
        # First asset intentionally absent. Reaching it proves full request validation ran.
        absent = here/"first_runtime_asset_absent"
        fixture["python"] = fixture["python"] | {"path":str(Path(sys.executable).resolve()),
                                               "bytes":Path(sys.executable).stat().st_size,
                                               "sha256":digest(Path(sys.executable))}
        fixture["payload"] = [dict(path=str(absent),bytes=1,sha256="0"*64)]

        def run_case(data, expected_error, authorized=True):
            raw = json.dumps(data,allow_nan=False).encode()
            (here/REQUEST).write_bytes(raw)
            expected = hashlib.sha256(raw).hexdigest() if authorized else "0"*64
            result = subprocess.run([sys.executable,"-I","-S","-B",str(entry),expected],
                                    capture_output=True,text=True,timeout=30)
            require(result.returncode != 0 and expected_error in result.stderr
                    and not (here/"run").exists(), result.stderr)

        run_case(fixture,absent.name)
        run_case(fixture,"request SHA256",authorized=False)
        for fold in ("D","C"):
            for arm in ("M8","T8"):
                for missing in (True,False):
                    mutated = copy.deepcopy(fixture)
                    ck = mutated["measurement"]["folds"][fold]["checkpoints"][arm]
                    if missing:
                        del ck["preload_sha256"]
                    else:
                        ck["preload_sha256"] = "0"*64
                    run_case(mutated,f"{arm}_{fold} " + ("missing terminal fields" if missing else "preload or Native identity"))
            for arm in ("PCN8","Ada8-DN"):
                mutated = copy.deepcopy(fixture)
                mutated["measurement"]["folds"][fold]["checkpoints"][arm]["training_request_sha256"] = "0"*64
                run_case(mutated,f"{arm}_{fold} baseline identity")
    return 14


def main():
    q = build()
    count = verify_entry(q)
    result = HERE/"PV1_CB_P4_startup_contract_v2.json"
    write_exclusive(result,dict(status="CPU_STARTUP_CONTRACT_PASS",subprocess_cases=count,
        entry=q["payload"][0],worker=q["worker"],cuda_calls=0,measurement_calls=0,
        scope="Real isolated launcher exercised through request parsing and early preflight. CPU-only fixture paths."))
    q["cpu_validation"] = pin(result)
    request = HERE/REQUEST
    write_exclusive(request,q)
    require(read(request)==q,"request readback")
    print(request,digest(request))
    print(result,digest(result))


if __name__ == "__main__":
    main()
