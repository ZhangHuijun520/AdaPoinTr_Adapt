"""Replay the frozen MST subset in isolated workers using the RD-4 extension."""

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path


SCOPE = dict(fixtures=60, mst_forward=54, mst_backward=54, layout_rejects=6,
             chamfer_calls=0, model_forward=0, parameter_backward=0, updates=0,
             sanitizer_runs=0, retry=False)


def verify(obj, retain=False):
    path = Path(obj["path"])
    assert path.resolve(strict=True) == path and path.is_file()
    with path.open("rb") as f:
        before = os.fstat(f.fileno())
        digest = hashlib.sha256()
        data = bytearray()
        for chunk in iter(lambda: f.read(4 << 20), b""):
            digest.update(chunk)
            if retain:
                data.extend(chunk)
        after = os.fstat(f.fileno())
    assert (before.st_ino, before.st_size, before.st_ctime_ns) == (
        after.st_ino, after.st_size, after.st_ctime_ns
    ), path
    assert before.st_size == obj["bytes"] and digest.hexdigest() == obj["sha256"], path
    return bytes(data)


def roster(q, fixtures):
    assert q["scope"] == SCOPE and q["wall_s"] == 900 and q["per_worker_timeout_s"] == 120
    assert len(fixtures) == len({f["id"] for f in fixtures}) == 78
    mst = [(i,f) for i,f in enumerate(fixtures) if f["kind"] == "mst"]
    assert len(mst) == 60 and sum(f["kind"] == "cd" for f in fixtures) == 18
    reject = [f for _,f in mst if f["case"] == "noncontiguous"]
    accepted = [f for _,f in mst if f["case"] != "noncontiguous"]
    assert len(reject) == 6 and Counter(f["group"] for f in accepted) == {2:12,16:21,64:21}
    assert set(q["expected_assignment_sha256"]) == {f["id"] for f in accepted}
    assert all(f["id"].replace("_","").isalnum() for _,f in mst)
    return mst


def row_contract(row, fixture):
    assert (row["id"],row["kind"],row["case"],row["updates"]) == (
        fixture["id"],"mst",fixture["case"],0
    )
    reject = fixture["case"] == "noncontiguous"
    count = int(not reject)
    assert row["status"] == ("EXPECTED_REJECT" if reject else "PASS")
    assert row["counts"] == dict(forward=count,backward=count)


def write_json(path, data):
    with path.open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def main():
    req,digest = sys.argv[1:]
    path = Path(req)
    q = json.loads(verify(dict(path=req,bytes=path.stat().st_size,sha256=digest),retain=True))
    assert req == q["remote_request_path"] and q["status"] == "AWAITING_EXPLICIT_EXECUTION_AUTHORIZATION"
    assert sys.flags.isolated and sys.dont_write_bytecode and sys.flags.optimize == 0
    assert socket.gethostname() == q["host"] and os.getuid() == 1000
    assert Path(sys.executable).resolve() == Path(q["interpreter"]["path"])
    assert Path(__file__).resolve() == Path(q["launcher"]["path"])
    assert Path(q["modules"]["mst"]["path"]).parent == Path(q["build_library"])
    out = Path(q["output"])
    assert out == Path("/tmp/pv_ssm_a3_rd4_mst_numeric_results_v1") and not os.path.lexists(out)
    assert os.stat("/home/jovyan").st_dev == q["device"] and os.stat("/tmp").st_dev == q["scratch_device"]
    assert shutil.disk_usage("/home/jovyan").free >= (8 << 30) + (4 << 20)
    assert shutil.disk_usage("/tmp").free >= 20 << 30
    cg = Path("/sys/fs/cgroup/memory")
    assert int((cg/"memory.limit_in_bytes").read_text()) - int((cg/"memory.usage_in_bytes").read_text()) >= 12 << 30
    smi = ["/usr/bin/nvidia-smi","--format=csv,noheader,nounits"]
    gpu = subprocess.check_output(
        smi+["--query-gpu=uuid,compute_cap,driver_version,memory.free"],text=True,timeout=10
    ).strip().split(", ")
    assert gpu[:3] == q["gpu"] and int(gpu[3]) >= 20480
    assert not subprocess.check_output(smi+["--query-compute-apps=pid"],text=True,timeout=10).strip()
    selected = roster(q,json.loads(verify(q["fixtures"],retain=True)))
    abi = json.loads(verify(q["readiness_receipt"],retain=True))
    assert abi["status"] == "PASS" and abi["scope"]["candidate_imports"] == 1
    assert abi["verified_mapped_libraries_and_extensions"]["candidate"]["sha256"] == q["modules"]["mst"]["sha256"]
    for pin in (q["interpreter"],q["launcher"],q["worker"],q["reference"],q["modules"]["mst"],
                q["wrappers"]["mst"],q["original"],*q["runtime_pins"]):
        verify(pin)

    import numpy as np

    os.umask(0o077)
    out.mkdir(mode=0o700)
    (out/"scratch").mkdir()
    env=dict(PATH="/usr/bin:/bin",LD_LIBRARY_PATH=q["ld_library_path"],
             CUDA_VISIBLE_DEVICES=q["gpu"][0],CUDA_CACHE_DISABLE="1",
             HOME=str(out/"scratch"),TMPDIR=str(out/"scratch"))
    rows = []
    repeat_hash = {}
    attempted = []
    error = None
    start = time.monotonic()
    try:
        for i,f in selected:
            remaining = q["wall_s"] - (time.monotonic()-start)
            assert remaining > 0, "total budget exhausted"
            name = f["id"]
            with (out/"attempts.jsonl").open("a",encoding="utf-8") as log:
                log.write(json.dumps(dict(index=i,id=name))+"\n")
                log.flush()
                os.fsync(log.fileno())
            attempted.append(name)
            case = out/name
            with (out/(name+".log")).open("x",encoding="utf-8") as log:
                worker = subprocess.run(
                    [sys.executable,"-I","-B",q["worker"]["path"],req,digest,str(i),str(case)],
                    env=env,stdout=log,stderr=subprocess.STDOUT,
                    timeout=min(q["per_worker_timeout_s"],remaining))
            row = json.loads((case/"result.json").read_bytes())
            rows.append(row)
            assert worker.returncode == 0, (name,worker.returncode)
            row_contract(row,f)
            with np.load(case/"arrays.npz",allow_pickle=False) as arrays:
                assert np.array_equal(arrays["counts"],[row["counts"]["forward"],row["counts"]["backward"]])
                if row["status"] == "EXPECTED_REJECT":
                    assert set(arrays.files) == {"x","counts"}
                else:
                    key = name.rsplit("_",1)[0]
                    observed = hashlib.sha256(arrays["assignment"].astype("<i4",copy=False).tobytes()).hexdigest()
                    row["assignment_sha256"] = observed
                    assert observed == q["expected_assignment_sha256"][name], ("directed CPU reference",name)
                    assert repeat_hash.setdefault(key,observed) == observed, ("repeat direction",name)
    except Exception as exc:
        error = repr(exc)
    totals = {key:sum(row["counts"][key] for row in rows) for key in ("forward","backward")}
    rejects = sum(row["status"] == "EXPECTED_REJECT" for row in rows)
    if error is None and (len(rows),totals,rejects) != (60,dict(forward=54,backward=54),6):
        error = "terminal count mismatch"
    files = {p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(out.rglob("*")) if p.is_file() and "scratch" not in p.relative_to(out).parts}
    write_json(out/"completion.json",dict(
        status="PASS_PENDING_INDEPENDENT_AUDIT" if error is None else "STOPPED",
        request_sha256=digest,scope=SCOPE,error=error,observed_counts=totals,
        layout_rejects=rejects,attempted=attempted,unconfirmed_attempts=len(attempted)-len(rows),
        rows=rows,files=files,gpu=gpu,elapsed_s=time.monotonic()-start))
    if error is not None:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
