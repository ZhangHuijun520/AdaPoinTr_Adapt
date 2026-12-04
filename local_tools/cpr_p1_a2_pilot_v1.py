"""Isolated CPR-P1 a2 workers. The final launcher supplies checked records."""

import ast
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import shutil
from time import perf_counter
from types import SimpleNamespace

import numpy as np


CASES = tuple("train__052__" + defect for defect in
              ("bilateral", "frontoorbital", "parietotemporal", "random_1", "random_2"))
PARENT = np.repeat(np.arange(256, dtype=np.int64), 32)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verified_path(record):
    path = Path(record["path"])
    require(path.is_absolute() and path.resolve(strict=True) == path and path.is_file(), "exact regular path")
    require(path.stat().st_size == record["bytes"], "asset size " + path.name)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    require(digest.hexdigest() == record["sha256"], "asset hash " + path.name)
    return path


def raw_reader(record):
    path = verified_path(record)
    tree = ast.parse(path.read_text(encoding="utf-8"))
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name in ("header", "read_mask")]
    require({node.name for node in functions} == {"header", "read_mask"}, "frozen NRRD reader")
    namespace = dict(np=np, re=re, gzip=gzip)
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(path), "exec"), namespace)
    return namespace["read_mask"]


def load_source(record, name):
    path = verified_path(record)
    module = SimpleNamespace(__name__=name, __file__=str(path))
    exec(compile(path.read_bytes(), str(path), "exec"), vars(module))
    return module


def geometry(row, read_mask, metric):
    """Supervision domain. Read only the frozen raw D/G pair."""
    times = {}
    start = perf_counter()
    d, affine, origin = read_mask(verified_path(row["defective"]))
    g, ga, go = read_mask(verified_path(row["implant"]))
    require(d.shape == g.shape and np.array_equal(affine, ga) and np.array_equal(origin, go),
            "D/G volume or frame mismatch")
    times["raw_hash_and_decode_s"] = perf_counter() - start
    start = perf_counter()
    ref = metric.surface_references(g, d, affine, origin)
    times["A1_reference_s"] = perf_counter() - start
    start = perf_counter()
    a2, weights, tags = metric.a2_reference(ref)
    a1, area, is_j = ref["a_centers"], ref["a_weights"], ref["a_is_j"]
    require(is_j.any() and (~is_j).any() and len(a2) == 4 * len(a1), "nonempty A1 partitions and A2 count")
    require(np.array_equal(tags, np.repeat(is_j, 4)) and np.array_equal(weights, np.repeat(area / 4, 4)),
            "A2 parent face lineage")
    expected = row["reference_expectation"]
    # Independent full-volume face counts by signed axis, including exterior faces.
    total_faces = int(np.count_nonzero(g)) * 6
    shared_faces = 0
    for axis in range(3):
        left, right = [slice(None)] * 3, [slice(None)] * 3
        left[axis], right[axis] = slice(None, -1), slice(1, None)
        left, right = tuple(left), tuple(right)
        total_faces -= 2 * int(np.count_nonzero(g[left] & g[right]))
        shared_faces += int(np.count_nonzero(g[left] & d[right]))
        shared_faces += int(np.count_nonzero(g[right] & d[left]))
    face_counts = {"J": shared_faces, "E": total_faces-shared_faces}
    for mask, label in ((is_j, "J"), (~is_j, "E")):
        require(np.isclose(area[mask].sum(), expected[label + "_area_mm2"], rtol=1e-12, atol=0),
                "frozen area " + label)
        require(np.count_nonzero(mask) == face_counts[label], "independent face count " + label)
    # Independent deterministic stencil check for one face on each observed axis.
    for axis in np.unique(ref["a_axes"]):
        idx = np.flatnonzero(ref["a_axes"] == axis)[0]
        expected_offsets = [
            x * affine[(axis + 1) % 3] + y * affine[(axis + 2) % 3]
            for x in (-.25, .25) for y in (-.25, .25)
        ]
        require(np.array_equal(a2[4*idx:4*idx+4], a1[idx] + expected_offsets), "A2 quarter stencil")
    times["A2_reference_and_contract_s"] = perf_counter() - start
    return dict(A1=a1, A1_area=area, A1_is_J=is_j, A1_axes=ref["a_axes"], A2=a2,
                affine=affine, origin=origin), times


def cached_inputs(row):
    """Visible domain. Open the partial member and the four allowlisted cache members."""
    with np.load(verified_path(row["point"]), allow_pickle=False) as z:
        d = z["partial"]
    require(d.shape == (8192, 3) and d.dtype == np.float32 and np.isfinite(d).all()
            and sha(d.tobytes()) == row["partial_sha256"], "D input identity")
    with np.load(verified_path(row["cache"]), allow_pickle=False) as z:
        cache = {key: z[key] for key in ("H", "Q", "P0", "parent_id")}
    for key, shape in (("H", (256, 384)), ("Q", (256, 3)), ("P0", (8192, 3))):
        a = cache[key]
        require(a.dtype == np.float32 and a.shape == shape and np.isfinite(a).all(), "cache tensor " + key)
    require(np.array_equal(cache["parent_id"], PARENT) and cache["parent_id"].dtype == np.int64,
            "frozen parent-major order")
    require({k:sha(v.tobytes()) for k,v in cache.items()} == row["array_hashes"], "cache member hashes")
    return d, cache


def replay_identity(native, cached, result):
    """Strict Native equivalence. Numeric differences are saved even when it fails."""
    values = {"H": (native["H"], cached["H"]), "Q": (native["Q"], cached["Q"]),
              "S": (native["P0"], result)}
    errors = {}
    for key, (a, b) in values.items():
        require(a.shape == b.shape and a.dtype == b.dtype == np.float32, "replay shape " + key)
        require(np.isfinite(a).all() and np.isfinite(b).all(), "nonfinite replay " + key)
        errors[key] = dict(equal_bytes=a.tobytes() == b.tobytes(),
                           max_abs_normalized=float(np.max(np.abs(a.astype(np.float64)-b))),
                           native_sha256=sha(a.tobytes()), replay_sha256=sha(b.tobytes()))
    require(np.array_equal(native["parent_id"], cached["parent_id"]), "Native parent IDs")
    return errors


def visible_case(row, model, torch, fc, device):
    """One S Native forward and one S FC-only cache replay, both zero update."""
    start = perf_counter()
    d, cache = cached_inputs(row)
    times = {"load_frozen_visible_s": perf_counter()-start}
    require(not any(p.requires_grad for p in model.parameters()) and not any(m.training for m in model.modules()),
            "frozen S eval state")
    before = fc.fingerprint(model)

    def tensor(a):
        return torch.from_numpy(a.copy())[None].to(device)

    def sync():
        if str(device).startswith("cuda"):
            torch.cuda.synchronize(device)

    x, h, q = (tensor(a) for a in (d, cache["H"], cache["Q"]))
    sync()
    start = perf_counter()
    native = fc.capture_native(model, x, dict(row["provenance"], donor_sha256=row["S_sha256"]),
                               verify_replay=False)
    sync()
    times["S_native_synchronized_s"] = perf_counter()-start
    start = perf_counter()
    with torch.no_grad():
        replay = fc.replay_fc(model, h, q)
    sync()
    times["S_cached_fc_synchronized_s"] = perf_counter()-start
    require(fc.fingerprint(model) == before, "S parameters, buffers, modes, or RNG changed")
    native = {key: val.detach().cpu().contiguous().numpy().reshape(cache[key].shape)
              for key,val in native.items() if key in cache}
    result = replay[0].detach().cpu().contiguous().numpy()
    errors = replay_identity(native, cache, result)
    return dict(N=cache["P0"], S=result, Q=cache["Q"], H=cache["H"], parent_id=cache["parent_id"]), errors, times


def atomic_write(output, name, payload):
    final = output / name
    temporary = output / (name + ".tmp")
    require(not final.exists(), "existing pilot output")
    with temporary.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    require(temporary.read_bytes() == payload, "pilot write/readback mismatch")
    os.rename(temporary, final)
    return dict(name=name, bytes=len(payload), sha256=sha(payload))


def npz_bytes(**arrays):
    stream = io.BytesIO()
    np.savez_compressed(stream, **arrays)
    return stream.getvalue()


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)+"\n").encode()


def run(q, request_sha, phase, device_worker=None):
    import psutil
    started = perf_counter()
    limits = q["limits"]
    output = Path(q["output"])
    require(output.is_absolute() and output.resolve() == output and not output.exists(), "fresh pilot output")
    rows = q["rows"]
    require(tuple(row["case_id"] for row in rows) == CASES
            and all(row["source_id"] == "train:052" for row in rows), "fixed five cases")
    require(shutil.disk_usage(output.parent).free >= 16 * 2**30, "pilot disk reserve")
    process = psutil.Process()
    peak = 0
    used = 0
    reports = []
    seen = []

    def check():
        nonlocal peak
        peak = max(peak, process.memory_info().rss)
        require(peak <= limits["rss_bytes"] and perf_counter()-started < limits["seconds"],
                "pilot time or CPU RSS limit")
        require(shutil.disk_usage(output.parent).free >= 8 * 2**30, "runtime disk reserve")

    def emit(name, raw):
        nonlocal used
        check()
        require(used + len(raw) <= limits["output_bytes"], "pilot output byte limit")
        result = atomic_write(output, name, raw)
        used += len(raw)
        return result

    output.mkdir()
    try:
        check()
        setup_s = 0.0
        if phase == "reference":
            read_mask = raw_reader(q["reader"])
            metric = load_source(q["metrics"], "cpr_a2_geometry")
        else:
            start = perf_counter()
            model, torch, fc, device = device_worker(q)
            setup_s = perf_counter() - start
        for row in rows:
            check()
            cid = row["case_id"]
            seen.append(cid)
            if phase == "reference":
                arrays, times = geometry(row, read_mask, metric)
                measured = dict(A1_rows=len(arrays["A1"]), A2_rows=len(arrays["A2"]))
            else:
                arrays, errors, times = visible_case(row, model, torch, fc, device)
                gpu_peak = torch.cuda.max_memory_allocated(device)
                require(gpu_peak <= limits["gpu_allocated_bytes"], "S pilot CUDA peak")
                measured = dict(replay_comparison=errors, cuda_peak_allocated_bytes=gpu_peak)
                if not all(entry["equal_bytes"] for entry in errors.values()):
                    emit(cid + "_mismatch.json", json_bytes(dict(case_id=cid, phases_s=times, **measured)))
                    raise ValueError("S cache/native byte mismatch " + cid)
            start = perf_counter()
            atom = emit(cid + ".npz", npz_bytes(**arrays))
            times["pack_write_readback_s"] = perf_counter()-start
            reports.append(dict(case_id=cid, artifact=atom, phases_s=times, **measured))
        emit("completion.json", json_bytes(dict(status="COMPLETE_AWAITING_FREEZE", phase=phase,
             request_sha256=request_sha, reports=reports, elapsed_s=perf_counter()-started, setup_s=setup_s,
             sampled_cpu_rss_peak_bytes=peak, counts=dict(cases=5,
                 S_native=5 if phase=="visible" else 0, S_cached_FC=5 if phase=="visible" else 0,
                 reference_pairs=5 if phase=="reference" else 0, loss=0, backward=0, optimizer_steps=0))))
    except Exception as error:
        atomic_write(output, "failure.json", json_bytes(dict(status="FAILED_STOP_NO_RETRY",
            request_sha256=request_sha, phase=phase, error=str(error), started_cases=seen, reports=reports,
            sampled_cpu_rss_peak_bytes=peak, elapsed_s=perf_counter()-started)))
        raise


def model_worker(q):
    import socket
    b = q["bindings"]
    parent, scope = q["parent"], q["native_scope"]
    device = q["device"]
    require(socket.gethostname() == device["hostname"] and os.environ.get("CUDA_VISIBLE_DEVICES") == device["gpu_uuid"]
            and str(Path(sys.executable).resolve()) == device["python"], "bound GPU identity")
    sys.path.insert(0, parent["site_packages"])
    entry = load_source(b["entry"], "cpr_native_contract")
    for record in q["runtime_assets"]:
        verified_path(record)
    support = entry.load("cpr_p1_support", verified_path(parent["p2_support"]))
    native = entry.load("cpr_p1_native", verified_path(b["native"]))
    constructor = entry.load("cpr_p1_constructor", verified_path(b["constructor"]))
    fc = entry.load("cpr_p1_fc", verified_path(b["capture"]))
    torch, _, helper, _ = native.prepare_models(parent, support)
    helper._MONITOR = None
    require(torch.cuda.device_count() == 1, "one bound CUDA device")
    cuda = "cuda:0"
    free, _ = torch.cuda.mem_get_info(cuda)
    require(q["limits"]["gpu_allocated_bytes"] <= min(12 * 2**30, int(.8 * free)),
            "start allocated GPU cap")
    helper.assert_numeric(torch)
    model = entry.construct_load(torch, helper, constructor, support, parent, scope, "S", fc).to(cuda)
    return model, torch, fc, cuda


def main():
    parser = argparse.ArgumentParser()
    for key in ("request", "request-sha256", "authorization", "authorization-sha256"):
        parser.add_argument("--"+key, required=True)
    a = parser.parse_args()
    raw = Path(a.request).read_bytes()
    require(sha(raw) == a.request_sha256, "request hash")
    auth = Path(a.authorization).read_bytes()
    require(sha(auth) == a.authorization_sha256 and json.loads(auth) == dict(
        request_sha256=a.request_sha256, explicit_user_authorization=True), "separate authorization")
    q = json.loads(raw)
    require(sys.flags.isolated and sys.dont_write_bytecode and q["single_attempt"] is True
            and q["status"] == "AWAITING_EXPLICIT_AUTHORIZATION"
            and q["schema"] == "bcsp-cpr-p1-a2-execution-v1", "final isolated execution request")
    require(verified_path(q["entry"]) == Path(__file__).resolve(), "entry identity")
    phase = q["phase"]
    require(phase in ("reference", "visible") and 0 < q["limits"]["seconds"] <= 1200
            and 0 < q["limits"]["rss_bytes"] <= 8 * 2**30
            and 0 < q["limits"]["output_bytes"] <= 8 * 2**30, "fixed a2 budget")
    expected = {"reference": {"case_id", "source_id", "defective", "implant", "reference_expectation"},
                "visible": {"case_id", "source_id", "point", "cache", "partial_sha256", "array_hashes",
                            "provenance", "S_sha256"}}
    require(all(set(row) == expected[phase] for row in q["rows"]), "isolated phase row fields")
    run(q, a.request_sha256, phase, model_worker if phase=="visible" else None)


if __name__ == "__main__":
    main()
