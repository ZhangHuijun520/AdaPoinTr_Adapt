"""Freeze a one-forward replay of the three saved coordinate cotangents."""
import hashlib
import io
import json
from pathlib import Path
import tarfile

HERE = Path(__file__).resolve().parent
V3 = HERE / "transport_v8ot2r_v3"
DEST = HERE / "parameter_vjp_transport_v1"
WORKER = "run_parameter_vjp_once_v1.py"
LAUNCH = "launch_parameter_vjp_v1.sh"
REQUEST = "parameter_vjp_request_v1.json"
EVIDENCE = "/home/jovyan/pv_scale_s0_grad_attr_v2/coordinate_evidence.npz"
EVIDENCE_SHA = "f3fa13b131c33311f77892fd5f9435c94ca73d2ced25e358e9097cd190a106c4"
OUT = "/home/jovyan/pv_scale_s0_param_vjp_v1"
COUNTS = dict(training_forward=1, parameter_vjp=3, optimizer_step=0)
sha = lambda b: hashlib.sha256(b).hexdigest()
encode = lambda obj: (json.dumps(obj, indent=2) + "\n").encode()


def source():
    q = json.loads((V3 / "request_v3.json").read_bytes())
    raw = (V3 / "run_attribution_once_v3.py").read_bytes()
    assert sha(raw) == q["payload"]["run_attribution_once_v3.py"]
    s = raw.decode()
    s = s.replace('COUNTS = {"training_forward": 1, "historical_coordinate_terms": 2, "autograd_grad": 6,\n'
                  '          "parameter_gradient_calls": 0, "optimizer_step": 0}', f"COUNTS = {COUNTS!r}")
    s = s.replace('OUT = Path("/home/jovyan/pv_scale_s0_grad_attr_v2")',
                  f'OUT = Path("{OUT}")\nEVIDENCE = Path("{EVIDENCE}")\nEVIDENCE_SHA = "{EVIDENCE_SHA}"')
    s = s.replace('STAGE / "request_v3.json"', f'STAGE / "{REQUEST}"')
    s = s.replace("PV_SCALE_S0_GRAD_ATTR_ONCE_V2", "PV_SCALE_S0_PARAM_VJP_ONCE_V1")
    s = s.replace('"attribution_math_v1.py", "launch_attribution_v3.sh"', f'"{LAUNCH}"')
    s = s.replace("    legacy.OUT = OUT", '''    exact_hash(EVIDENCE, EVIDENCE_SHA)
    need(q["coordinate_evidence_sha256"] == EVIDENCE_SHA
         and q["parameter_names"] == history["parameter_names"] == prev["gradient_parameters"]
         and q["training_case_order"] == list(prev["training"]))
    legacy.OUT = OUT''')
    s = s.replace('        legacy.enforce_file_scope(allowed)', '        legacy.enforce_file_scope(allowed | {EVIDENCE})')
    s = s.replace('        from attribution_math_v1 import analyze_term\n        from s0_chamfer_v1 import nearest_indices\n', '')
    start = s.index('        state["rng"], state["zero_update"], state["terms"]')
    end = s.index("    except BaseException", start)
    s = s[:start] + '''        state["rng"], state["zero_update"], state["groups"] = {}, {}, {}
        names = q["parameter_names"]
        named = dict(model.named_parameters())
        params = tuple(named[name] for name in names)
        with helper.rng_preserved(torch, np, cuda=True, evidence=state["rng"]):
            with helper.no_update(torch, model, state["zero_update"]):
                count("training_forward")
                ret = model(x, epoch=0)
                outputs = (ret[0], ret[3])
                with np.load(EVIDENCE, allow_pickle=False) as frozen:
                    for name, tensor in zip(("Q", "P", "G"), (*outputs, y)):
                        actual = tensor.detach().cpu().numpy()
                        expected = frozen[name]
                        legacy.need(actual.shape == expected.shape and actual.dtype == expected.dtype
                                    and actual.tobytes() == expected.tobytes(), "coordinate replay differs: " + name)
                    state["coordinate_replay_bitwise"] = True
                    vectors = replay_vjp(torch, outputs, params, frozen, lambda: count("parameter_vjp"))
        results = {}
        for i, name in enumerate(names):
            old_vec, fixed, candidate = (row[i].numpy() for row in vectors)
            metrics = summarize(np, old_vec, fixed, candidate)
            previous = history["loss"]["gradients"][name]
            metrics["prior_relative_l2"] = previous["relative_l2"]
            metrics["prior_directional_gate_reproduced"] = (
                metrics["candidate_relative_l2"] > .001 and metrics["candidate_max_abs"] <= 1e-4)
            state["groups"][name] = metrics
            results.update({f"p{i}_{k}": v for k, v in
                            (("historical", old_vec), ("fixed_old_index", fixed), ("candidate", candidate))})
        artifact = OUT / "parameter_gradients.npz"
        with artifact.open("xb") as handle:
            np.savez_compressed(handle, **results)
        state["artifact_sha256"] = legacy.sha(artifact)
        state["state_before"], state["state_after"] = initial, helper.state_sha(model)
        legacy.need(initial == state["state_after"] and state["rng"]["rng_restored"]
                    and state["calls"] == COUNTS and all(p.grad is None for p in model.parameters()),
                    "status restoration or call ledger")
        resources()
        state["status"] = "COMPLETE_PENDING_READONLY_PARAMETER_ATTRIBUTION"
''' + s[end:]
    marker = 'if __name__ == "__main__":'
    funcs = '''def replay_vjp(torch, outputs, params, frozen, count):
    variants = ("old", "fixed_old_index", "candidate")
    result = []
    for i, variant in enumerate(variants):
        weights = tuple(torch.from_numpy(frozen[f"{label}_pred_{variant}_gradient"]).to(output.device)
                        for label, output in zip(("Q", "P"), outputs))
        if any(g.shape != x.shape or g.dtype != x.dtype or not torch.isfinite(g).all()
               for g, x in zip(weights, outputs)):
            raise ValueError("frozen coordinate cotangent identity")
        count()
        row = torch.autograd.grad(outputs, params, grad_outputs=weights, retain_graph=i < 2)
        if any(not torch.isfinite(g).all() for g in row):
            raise ValueError("nonfinite parameter VJP")
        result.append(tuple(g.detach().cpu() for g in row))
    return result


def summarize(np, historical, fixed, candidate):
    a, b, c = (x.astype(np.float64) for x in (historical, fixed, candidate))
    numeric, matching, total = b-a, c-b, c-a
    norm = lambda v: float(np.linalg.norm(v.ravel()))
    baseline = norm(a)
    if baseline == 0:
        raise ValueError("undefined relative parameter gradient")
    return dict(historical_l2=baseline, numeric_relative_l2=norm(numeric)/baseline,
                matching_relative_l2=norm(matching)/baseline, candidate_relative_l2=norm(total)/baseline,
                candidate_max_abs=float(np.max(np.abs(total))), numeric_max_abs=float(np.max(np.abs(numeric))),
                fixed_index_pass=norm(numeric)/baseline <= .001 and float(np.max(np.abs(numeric))) <= 1e-4,
                residual_l2=norm(total-numeric-matching), dot=float(np.vdot(numeric,matching)))


'''
    s = s.replace(marker, funcs + marker).replace("S0_ATTRIBUTION_READONLY_PREFLIGHT_PASS", "S0_PARAMETER_VJP_PREFLIGHT_PASS")
    assert 'COUNTS = {\'training_forward\': 1, \'parameter_vjp\': 3, \'optimizer_step\': 0}' in s
    return q, s.encode()


def main():
    previous, worker = source()
    compile(worker, WORKER, "exec")
    local = HERE / "formal_attribution_audit_v1"
    assert sha((local / "coordinate_evidence.npz").read_bytes()) == EVIDENCE_SHA
    audit = json.loads((local / "formal_audit_receipt_v1.json").read_bytes())
    assert audit["status"] == "PASS_COORDINATE_ATTRIBUTION"
    base = HERE.parent / "pending_execution_v1/request.json"
    prior = json.loads(base.read_bytes())
    launch = (V3 / "launch_attribution_v3.sh").read_bytes()
    assert sha(launch) == previous["payload"]["launch_attribution_v3.sh"]
    launch = launch.replace(b"run_attribution_once_v3.py", WORKER.encode()).replace(b"request_v3.json", REQUEST.encode())
    files = {WORKER: worker, LAUNCH: launch}
    q = {k: previous[k] for k in ("status", "hostname", "gpu_uuid", "stage", "limits",
                                   "previous_request_sha256", "previous_completion_sha256", "automatic_retry",
                                   "training_case_order")}
    q.update(schema="PV_SCALE_S0_PARAM_VJP_ONCE_V1", output=OUT, counts=COUNTS,
             parameter_names=prior["gradient_parameters"], coordinate_evidence=EVIDENCE,
             coordinate_evidence_sha256=EVIDENCE_SHA, coordinate_audit_sha256=sha((local/"formal_audit_receipt_v1.json").read_bytes()),
             payload={n:sha(b) for n,b in files.items()})
    files[REQUEST] = encode(q)
    DEST.mkdir()
    for name, blob in files.items():
        (DEST/name).write_bytes(blob)
    archive = DEST / "PV_SCALE_S0_parameter_vjp_transport_v1.tar.gz"
    with tarfile.open(archive, "x:gz") as t:
        for name, blob in files.items():
            member = tarfile.TarInfo(name)
            member.size, member.mode = len(blob), 0o600
            t.addfile(member, io.BytesIO(blob))
    with tarfile.open(archive) as t:
        assert t.getnames() == list(files)
        assert all(t.extractfile(n).read() == b for n,b in files.items())
    mapping = dict(hostname=q["hostname"], gpu_uuid=q["gpu_uuid"], create_directories=[], overwrite=False,
                   request_sha256=sha(files[REQUEST]), archive_sha256=sha(archive.read_bytes()),
                   upload_source="/home/jovyan/"+archive.name,
                   members=[dict(member=n, destination=q["stage"]+"/"+n, bytes=len(b), sha256=sha(b)) for n,b in files.items()])
    (DEST/"transport_mapping.json").write_bytes(encode(mapping))
    print(mapping["request_sha256"])


if __name__ == "__main__":
    main()
