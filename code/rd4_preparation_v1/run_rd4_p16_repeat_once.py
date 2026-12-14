"""Run two independent processes on the frozen P16 tensor, two pairs each."""

import hashlib
import importlib.util
import json
import os
import runpy
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path


SCOPE = dict(processes=2, pairs_per_process=2, mst_forward=4, mst_backward=4,
             model_forward=0, parameter_backward=0, updates=0, retry=False)
ROSTER = ("A", "B")


def write(path, obj):
    with path.open("x", encoding="utf-8") as sink:
        json.dump(obj, sink, indent=2, allow_nan=False)
        sink.write("\n")
        sink.flush()
        os.fsync(sink.fileno())


def file_pin(path):
    path = Path(path)
    assert path.resolve(strict=True) == path and path.is_file()
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        a = os.fstat(stream.fileno())
        for block in iter(lambda: stream.read(4 << 20), b""):
            digest.update(block)
        b = os.fstat(stream.fileno())
    assert (a.st_ino,a.st_size,a.st_ctime_ns) == (b.st_ino,b.st_size,b.st_ctime_ns)
    return dict(path=str(path),bytes=a.st_size,sha256=digest.hexdigest())


def bound_request(path, digest):
    assert file_pin(path)["sha256"] == digest
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == digest
    q = json.loads(raw)
    assert q["status"] == "AWAITING_EXPLICIT_EXECUTION_AUTHORIZATION"
    assert q["remote_request_path"] == str(path) and q["scope"] == SCOPE
    assert q["lanes"] == list(ROSTER) and q["per_process_s"] == 120 and q["wall_s"] == 600
    return q


def check_arrays(x, indices, penalty, grad, upstream, group):
    import numpy as np

    assert x.ndim == 3 and x.shape[2] == 3 and x.dtype == np.float32
    assert grad.shape == x.shape and grad.dtype == np.float32 and np.isfinite(grad).all()
    assert indices.shape == penalty.shape == upstream.shape == x.shape[:2]
    assert indices.dtype == np.int32 and np.isfinite(x).all() and np.isfinite(penalty).all()
    assert np.isfinite(upstream).all() and np.all(indices >= -1) and np.all(penalty[indices == -1] == 0)
    b,j = np.nonzero(indices >= 0)
    target = indices[b,j]
    assert np.all(target < x.shape[1]) and np.all(j != target) and np.all(j//group == target//group)
    undirected = set(zip(b,np.minimum(j,target),np.maximum(j,target)))
    assert len(undirected) == len(j)
    delta = x[b,j] - x[b,target]
    assert np.allclose(penalty[b,j],np.linalg.norm(delta.astype(np.float64),axis=1),atol=2e-6,rtol=1e-4)
    expected = np.zeros_like(x)
    expected[b,j] = (2 * upstream[b,j,None]) * delta
    error = float(np.max(np.abs(grad-expected),initial=0))
    assert np.allclose(grad,expected,atol=1e-12,rtol=1e-6),error
    return dict(selected_edges=len(j),gradient_maxabs=error)


def compare(a, b):
    import numpy as np

    def bits(key):
        x,y = a[key],b[key]
        return x.shape==y.shape and x.dtype==y.dtype and x.tobytes()==y.tobytes()

    delta = float(np.max(np.abs(a["accumulator"]-b["accumulator"]),initial=0))
    return dict(indices_bitwise=bits("indices"),gradients_bitwise=bits("gradient"),
                penalties_bitwise=bits("penalty"),accumulator_bitwise=bits("accumulator"),
                accumulator_maxabs=delta)


def worker(q, digest, lane):
    import numpy as np
    import torch

    assert lane in ROSTER and os.environ["CUDA_VISIBLE_DEVICES"] == q["gpu"][0]
    assert os.environ["LD_LIBRARY_PATH"] == q["ld_library_path"]
    assert torch.__version__ == "2.4.1+cu118" and torch.version.cuda == "11.8"
    assert not torch.compiled_with_cxx11_abi()
    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    assert file_pin(q["p16_geometry"]["path"]) == q["p16_geometry"]
    assert file_pin(q["candidate"]["path"]) == q["candidate"]
    spec = importlib.util.spec_from_file_location("expansion_penalty",q["candidate"]["path"])
    native = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    assert str(Path(native.__file__).resolve()) == q["candidate"]["path"]
    evidence = Path(q["output"])/lane
    evidence.mkdir(mode=0o700)
    verify_runtime = runpy.run_path(q["abi_runtime_verifier"]["path"])["verify_runtime_libraries"]
    mapped = verify_runtime(Path("/proc/self/maps").read_text(),q["runtime_libraries"],
                            evidence/"runtime_libraries.json",digest)
    assert q["candidate"]["path"] in mapped and q["original"]["path"] not in mapped
    assert torch.cuda.device_count() == 1 and torch.cuda.get_device_capability() == (8,9)
    assert torch.cuda.current_stream() == torch.cuda.default_stream()
    saved = torch.load(q["p16_geometry"]["path"],map_location="cpu",weights_only=True,mmap=True)
    host = saved["coords"]["@P16"]
    assert tuple(host.shape) == (8,16384,3) and host.dtype == torch.float32
    host = host.contiguous()
    x_cpu = host.numpy()
    assert np.isfinite(x_cpu).all()
    x_sha = hashlib.sha256(x_cpu.tobytes()).hexdigest()
    with (evidence/"p16_coords.npy").open("xb") as f:
        np.save(f,x_cpu,allow_pickle=False)
    outputs = []
    counts = dict(forward=0,backward=0)
    with torch.inference_mode():
        x = host.to("cuda")
        upstream = torch.full(x.shape[:2],0.05/(8*16384),device=x.device,dtype=torch.float32)
        for index in (1,2):
            idx = torch.full(x.shape[:2],-1,device=x.device,dtype=torch.int32)
            penalty = x.new_zeros(x.shape[:2])
            neighbors = torch.zeros((8,16384*512),device=x.device,dtype=torch.int32)
            costs = x.new_zeros((8,16384*512))
            acc = x.new_zeros((8,))
            write(evidence/f"{index}_forward_attempt.json",dict(run=index,lane=lane))
            counts["forward"] += 1
            assert native.forward(x,64,idx,penalty,1.2,neighbors,costs,acc) == 1
            torch.cuda.synchronize()
            del neighbors,costs
            assignment = idx.cpu().numpy()
            valid = assignment >= 0
            j = np.arange(x.shape[1])[None,:]
            assert np.all(assignment >= -1)
            assert np.all(~valid | ((assignment < x.shape[1]) & (assignment != j) & (assignment//64 == j//64)))
            write(evidence/f"{index}_backward_attempt.json",dict(run=index,lane=lane,
                  assignment_sha256=hashlib.sha256(assignment.tobytes()).hexdigest()))
            grad = torch.zeros_like(x)
            counts["backward"] += 1
            assert native.backward(x,grad,upstream,idx) == 1
            torch.cuda.synchronize()
            values = dict(indices=assignment,penalty=penalty.cpu().numpy(),accumulator=acc.cpu().numpy(),
                          gradient=grad.cpu().numpy(),upstream=upstream.cpu().numpy())
            with (evidence/f"pair{index}.npz").open("xb") as f:
                np.savez(f,**values)
            assert np.isfinite(values["accumulator"]).all()
            checks = check_arrays(x_cpu,values["indices"],values["penalty"],values["gradient"],values["upstream"],64)
            outputs.append(dict(run=index,checks=checks))
        assert torch.equal(x.cpu(),host)
    write(evidence/"completion.json",dict(lane=lane,pid=os.getpid(),request_sha256=digest,
          coordinate_sha256=x_sha,counts=counts,runs=outputs))


def main():
    request,digest,*args = sys.argv[1:]
    q = bound_request(Path(request),digest)
    assert sys.flags.isolated and sys.dont_write_bytecode and sys.flags.optimize == 0
    assert socket.gethostname() == q["host"] and os.getuid() == 1000
    assert q["interpreter"]["path"] == str(Path(sys.executable).resolve())
    assert file_pin(Path(__file__)) == q["entry"]
    if args:
        lane, = args
        worker(q,digest,lane)
        return
    for k in ("interpreter","candidate","original","p16_geometry","abi_runtime_verifier","safety_audit"):
        assert file_pin(q[k]["path"]) == q[k],k
    audit = json.loads(Path(q["safety_audit"]["path"]).read_bytes())
    assert audit["status"] == "PASS" and audit["request_sha256"] == q["safety_request_sha256"]
    assert audit["counts"] == dict(memcheck=2,racecheck=2,mst_forward=4,mst_backward=4,model_forward=0,updates=0)
    assert os.stat("/home/jovyan").st_dev == q["project_device"] and os.stat("/tmp").st_dev == q["scratch_device"]
    assert shutil.disk_usage("/home/jovyan").free >= (8 << 30) + (4 << 20)
    assert shutil.disk_usage("/tmp").free >= 20 << 30
    cg = Path("/sys/fs/cgroup/memory")
    assert int((cg/"memory.limit_in_bytes").read_text())-int((cg/"memory.usage_in_bytes").read_text()) >= 12 << 30
    smi = ["/usr/bin/nvidia-smi","--format=csv,noheader,nounits"]
    gpu = subprocess.check_output(smi+["--query-gpu=uuid,compute_cap,driver_version,memory.free"],
                                  text=True,timeout=10).strip().split(", ")
    assert gpu[:3] == q["gpu"] and int(gpu[3]) >= 20480
    assert not subprocess.check_output(smi+["--query-compute-apps=pid"],text=True,timeout=10).strip()
    out = Path(q["output"])
    assert out == Path("/tmp/pv_ssm_a3_rd4_p16_repeat_results_v1") and not os.path.lexists(out)
    os.umask(0o077)
    out.mkdir(mode=0o700)
    (out/"scratch").mkdir()
    env = dict(PATH="/usr/bin:/bin",CUDA_VISIBLE_DEVICES=q["gpu"][0],LD_LIBRARY_PATH=q["ld_library_path"],
               HOME=str(out/"scratch"),TMPDIR=str(out/"scratch"),CUDA_CACHE_DISABLE="1")
    started = time.monotonic()
    attempted = []
    rows = []
    comparisons = []
    error = None
    try:
        import numpy as np

        for lane in ROSTER:
            remaining = q["wall_s"] - (time.monotonic()-started)
            assert remaining > 0
            write(out/f"{lane}_attempt.json",dict(lane=lane,request_sha256=digest))
            attempted.append(lane)
            with (out/f"{lane}.log").open("x",encoding="utf-8") as f:
                result = subprocess.run([sys.executable,"-I","-B",str(Path(__file__)),request,digest,lane],
                                        env=env,stdout=f,stderr=subprocess.STDOUT,
                                        timeout=min(q["per_process_s"],remaining))
            assert result.returncode == 0,(lane,result.returncode)
            row = json.loads((out/lane/"completion.json").read_bytes())
            assert row["lane"] == lane and row["request_sha256"] == digest
            assert row["counts"] == dict(forward=2,backward=2)
            rows.append(row)
            with np.load(out/lane/"pair1.npz",allow_pickle=False) as a,np.load(out/lane/"pair2.npz",allow_pickle=False) as b:
                comparisons.append(dict(pair=lane+"1/"+lane+"2",**compare(a,b)))
            assert comparisons[-1]["indices_bitwise"] and comparisons[-1]["gradients_bitwise"],comparisons[-1]
        assert rows[0]["pid"] != rows[1]["pid"]
        assert rows[0]["coordinate_sha256"] == rows[1]["coordinate_sha256"]
        for i,j in ((1,1),(1,2),(2,1),(2,2)):
            with np.load(out/"A"/f"pair{i}.npz",allow_pickle=False) as a,np.load(out/"B"/f"pair{j}.npz",allow_pickle=False) as b:
                comparisons.append(dict(pair=f"A{i}/B{j}",**compare(a,b)))
        assert len(comparisons) == 6 and all(v["indices_bitwise"] and v["gradients_bitwise"] for v in comparisons)
        assert file_pin(q["p16_geometry"]["path"]) == q["p16_geometry"]
        assert file_pin(q["candidate"]["path"]) == q["candidate"]
    except Exception as exc:
        error = repr(exc)
    manifest = {p.relative_to(out).as_posix():file_pin(p)["sha256"]
                for p in sorted(out.rglob("*")) if p.is_file() and "scratch" not in p.relative_to(out).parts}
    counts = {k:sum(row["counts"][k] for row in rows) for k in ("forward","backward")}
    write(out/"completion.json",dict(status="PASS_PENDING_INDEPENDENT_AUDIT" if error is None else "STOPPED",
          error=error,request_sha256=digest,scope=SCOPE,attempted=attempted,rows=rows,observed_counts=counts,
          unconfirmed_processes=len(attempted)-len(rows),comparisons=comparisons,files=manifest,
          elapsed_s=time.monotonic()-started,gpu=gpu))
    if error is not None:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
