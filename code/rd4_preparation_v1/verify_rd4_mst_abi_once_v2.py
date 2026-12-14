"""Verify the isolated RD-4 extension can load and exports the native MST interface."""

import hashlib
import importlib.util
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import sysconfig
from pathlib import Path


SCOPE = dict(candidate_imports=1, original_imports=0, mst_forward=0, mst_backward=0,
             model_forward=0, parameter_backward=0, updates=0)


def pin(path, mapped_identity=None):
    path = Path(path)
    if path.resolve(strict=True) != path:
        raise ValueError(f"Unexpected alias for {path}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"Expected a regular file at {path}")
        for block in iter(lambda: stream.read(4 << 20), b""):
            digest.update(block)
        after = os.fstat(stream.fileno())
    if mapped_identity is not None and mapped_identity != (
        os.major(before.st_dev), os.minor(before.st_dev), before.st_ino
    ):
        raise ValueError(f"Mapped device or inode differs from the file at {path}")
    if (before.st_ino, before.st_size, before.st_ctime_ns) != (
        after.st_ino, after.st_size, after.st_ctime_ns
    ):
        raise ValueError(f"File changed during read at {path}")
    return dict(path=str(path), bytes=before.st_size, sha256=digest.hexdigest())


def bound_request(path, digest):
    if pin(path)["sha256"] != digest:
        raise ValueError("Request hash mismatch")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Request changed during read")
    q = json.loads(data)
    if q["scope"] != SCOPE or q["remote_request_path"] != str(path):
        raise ValueError("Request scope or path mismatch")
    return q


def save(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def verify_runtime_libraries(maps_text, allowed, evidence_path, request_sha256):
    observed = {name: {} for name in allowed}
    mapped = set()
    for line in maps_text.splitlines():
        cols = line.split(maxsplit=5)
        if len(cols) != 6 or not cols[5].startswith("/"):
            continue
        raw = cols[5]
        deleted_suffix = " (deleted)"
        path = raw[:-len(deleted_suffix)] if raw.endswith(deleted_suffix) else raw
        if path == raw:
            mapped.add(os.path.realpath(path))
        basename = Path(path).name
        for name, rows in observed.items():
            stem = name.split(".so", 1)[0] + ".so"
            if basename == stem or basename.startswith(stem + "."):
                rows[raw, cols[3], cols[4]] = None

    report = {}
    violations = []
    for name, rows in observed.items():
        eligible = {item["path"]: item for item in allowed[name]}
        records = []
        if len(rows) != 1:
            violations.append(f"{name}: expected exactly one mapped file, found {len(rows)}")
        for raw, device, inode in rows:
            item = dict(mapped_path=raw, device=device, inode=int(inode))
            records.append(item)
            if raw.endswith(" (deleted)"):
                violations.append(f"{name}: a deleted file is still mapped")
                continue
            actual = os.path.realpath(raw)
            item["canonical_path"] = actual
            major, minor = (int(value, 16) for value in device.split(":"))
            try:
                pinned = pin(actual, (major, minor, int(inode)))
                item["file"] = pinned
            except (OSError, ValueError) as exc:
                item["read_error"] = str(exc)
                violations.append(f"{name}: could not verify mapped file identity")
                continue
            if pinned != eligible.get(actual):
                violations.append(f"{name}: mapped path, size or SHA256 differs from the allowed pins")
        report[name] = records

    save(evidence_path, dict(request_sha256=request_sha256, libraries=report, violations=violations))
    if violations:
        raise ValueError("; ".join(violations))
    return mapped


def main():
    request, digest = sys.argv[1:]
    q = bound_request(Path(request), digest)
    assert socket.gethostname() == q["host"] and os.getuid() == 1000
    assert sys.flags.isolated and sys.dont_write_bytecode and sys.flags.optimize == 0
    assert os.environ["CUDA_VISIBLE_DEVICES"] == ""
    assert os.environ["LD_LIBRARY_PATH"] == q["ld_library_path"]
    assert not ({"torch", "expansion_penalty"} & sys.modules.keys())
    assert os.stat("/home/jovyan").st_dev == q["project_device"]
    assert os.stat("/tmp").st_dev == q["scratch_device"]
    assert shutil.disk_usage("/home/jovyan").free >= (8 << 30) + (1 << 20)
    assert shutil.disk_usage("/tmp").free >= 20 << 30
    cg = Path("/sys/fs/cgroup/memory")
    mem = int((cg / "memory.limit_in_bytes").read_text()) - int((cg / "memory.usage_in_bytes").read_text())
    assert mem >= 12 << 30
    smi = ["/usr/bin/nvidia-smi", "--format=csv,noheader,nounits"]
    gpu = subprocess.check_output(
        smi + ["--query-gpu=uuid,compute_cap,driver_version,memory.free"], text=True, timeout=10
    ).strip().split(", ")
    assert gpu[:3] == q["gpu"] and int(gpu[3]) >= 20480
    assert not subprocess.check_output(smi + ["--query-compute-apps=pid"], text=True, timeout=10).strip()
    assert pin(Path(__file__)) == q["entry"]
    assert pin(Path(sys.executable).resolve()) == q["interpreter"]
    for key in ("candidate", "original", "build_ninja", "build_log", "build_audit"):
        assert pin(q[key]["path"]) == q[key], key
    audit = json.loads(Path(q["build_audit"]["path"]).read_bytes())
    assert audit["status"] == "PASS" and audit["request_sha256"] == q["build_request_sha256"]
    assert audit["evidence"]["binary"] == q["candidate"]

    result = Path(q["result_dir"])
    assert result == Path("/home/jovyan/pv_ssm_a3_rd4_mst_abi_results_v2")
    assert not os.path.lexists(result)
    os.umask(0o077)
    result.mkdir(mode=0o700)
    attempted = 0
    try:
        import torch

        before = [torch.__version__, torch.version.cuda, torch.compiled_with_cxx11_abi(),
                  sysconfig.get_config_var("SOABI"), torch.cuda.is_initialized()]
        assert before == q["abi"]
        candidate = Path(q["candidate"]["path"])
        save(result / "import_attempt.json", dict(request_sha256=digest, candidate=q["candidate"]))
        attempted = 1
        spec = importlib.util.spec_from_file_location("expansion_penalty", candidate)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        assert Path(module.__file__).resolve() == candidate
        exports = {name: callable(getattr(module, name, None)) for name in ("forward", "backward")}
        assert all(exports.values())
        assert not torch.cuda.is_initialized()
        runtime_evidence = result / "runtime_libraries.json"
        mapped = verify_runtime_libraries(
            Path("/proc/self/maps").read_text(), q["runtime_libraries"], runtime_evidence, digest
        )
        assert str(candidate) in mapped and q["original"]["path"] not in mapped
        assert pin(candidate) == q["candidate"] and pin(q["original"]["path"]) == q["original"]
        save(result / "completion.json", dict(
            status="IMPORTED_PENDING_INDEPENDENT_AUDIT", request_sha256=digest, scope=SCOPE,
            candidate=q["candidate"], original=q["original"], abi=before, exports=exports,
            runtime_libraries=pin(runtime_evidence), gpu=gpu, cuda_initialized=torch.cuda.is_initialized()))
    except Exception as exc:
        save(result / "failure.json", dict(status="STOPPED", request_sha256=digest,
                                          candidate_import_attempted=attempted, error=repr(exc)))
        raise


if __name__ == "__main__":
    main()
