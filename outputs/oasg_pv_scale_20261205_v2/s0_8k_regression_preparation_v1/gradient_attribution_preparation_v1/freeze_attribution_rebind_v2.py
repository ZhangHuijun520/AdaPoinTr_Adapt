"""Create the v8ot2r transport without rewriting the original freeze."""
import ast
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile


HERE = Path(__file__).resolve().parent
HOST = "shu-common-25721452-notebook-v8ot2r-0"
GPU = "GPU-34a1b996-2bd7-88e6-9dca-164b718caea6"
STAGE = PurePosixPath("/tmp/pv_scale_s0_grad_attr_v8ot2r_v2")
RECOVERY = PurePosixPath("/tmp/pv_scale_s0_8k_nv0dr7_v1")
OUT = "/home/jovyan/pv_scale_s0_grad_attr_v2"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"unexpected source pattern: {old}")
    return text.replace(old, new, 1)


def rev_worker(raw):
    source = raw.decode()
    source = replace_once(source, "import socket\n", "import socket\nimport subprocess\n")
    source = replace_once(source, 'STAGE = Path("/tmp/pv_scale_s0_grad_attr_nv0dr7_v1")',
                          f'STAGE = Path("{STAGE}")\nHOST = "{HOST}"\nGPU = "{GPU}"')
    source = replace_once(source, 'OUT = Path("/home/jovyan/pv_scale_s0_grad_attr_v1")', f'OUT = Path("{OUT}")')
    source = replace_once(source, "def prepare(path, digest):", '''def current_gpu_free():
    raw = subprocess.check_output(
        ["/usr/bin/nvidia-smi", "--query-gpu=uuid,driver_version,memory.free", "--format=csv,noheader,nounits"],
        timeout=10, text=True)
    gpu, driver, free = (item.strip() for item in raw.strip().split(","))
    if (gpu, driver) != (GPU, "570.190"):
        raise ValueError("rebound GPU UUID or driver differs")
    return int(free)


def prepare(path, digest):''')
    source = replace_once(source, "PV_SCALE_S0_GRAD_ATTR_ONCE_V1", "PV_SCALE_S0_GRAD_ATTR_ONCE_V2")
    source = replace_once(source, '"launch_attribution_v1.sh"', '"launch_attribution_v2.sh"')
    source = replace_once(source, "import HOST, GPU, PYTHON, OLD, OLD_SHA, TRAIN, exact, load, load_module, smi",
                          "import PYTHON, OLD, OLD_SHA, TRAIN, exact, load")
    source = replace_once(source, "STAGE.stat().st_dev == 210 and OUT.parent.stat().st_dev == 197",
                          "STAGE.stat().st_dev == PREV.stat().st_dev == 165 and OUT.parent.stat().st_dev == 149")
    source = replace_once(source, "smi() >= LIMITS", "current_gpu_free() >= LIMITS")
    return source.encode()


def guard_contract(worker):
    source = ast.parse(worker)
    guards = [n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == "current_gpu_free"]
    assert len(guards) == 1

    class Stub:
        def check_output(self, *args, **kwargs):
            return self.output

    smi = Stub()
    scope = {"subprocess": smi, "GPU": GPU}
    exec(compile(ast.Module(body=guards, type_ignores=[]), "gpu_guard", "exec"), scope)
    smi.output = f"{GPU}, 570.190, 24090\n"
    assert scope["current_gpu_free"]() == 24090
    smi.output = "GPU-8871928d-7504-c5fe-1c06-8c436f9e56d5, 570.190, 24090\n"
    try:
        scope["current_gpu_free"]()
    except ValueError:
        pass
    else:
        raise ValueError("host rebind accepts old GPU")


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()


def main():
    parent = HERE.parent
    v1 = HERE / "transport_v1"
    q1_raw = (v1 / "request.json").read_bytes()
    q1 = json.loads(q1_raw)
    assert digest(q1_raw) == "ec979c429d7e9dfb275ca015a35b0c98a4b56f991a280e9904cc353d15b780fd"
    original = {name: (HERE / name).read_bytes() for name in q1["payload"]}
    assert {k: digest(v) for k, v in original.items()} == q1["payload"]
    prior = (parent / "pending_execution_v1/request.json").read_bytes()
    assert digest(prior) == q1["previous_request_sha256"]
    previous = json.loads(prior)
    recovery = {"request.json": prior}
    for name in ("s0_regression_once_v1.py", "s0_chamfer_v1.py", "s0_native_observer_v1.py"):
        recovery[name] = (parent / name).read_bytes()
        assert digest(recovery[name]) == previous["payload"][name]
    worker = rev_worker(original["run_attribution_once_v1.py"])
    guard_contract(worker)
    tree = lambda raw: {n.name: ast.dump(n) for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef)}
    assert tree(worker)["run"] == tree(original["run_attribution_once_v1.py"])["run"]
    launch = original["launch_attribution_v1.sh"].decode()
    launch = replace_once(launch, q1["stage"], str(STAGE))
    launch = replace_once(launch, "run_attribution_once_v1.py", "run_attribution_once_v2.py")
    new = {"run_attribution_once_v2.py": worker, "attribution_math_v1.py": original["attribution_math_v1.py"],
           "launch_attribution_v2.sh": launch.encode()}
    q2 = dict(q1, schema="PV_SCALE_S0_GRAD_ATTR_ONCE_V2", hostname=HOST, gpu_uuid=GPU,
              stage=str(STAGE), output=OUT, payload={k: digest(v) for k, v in new.items()},
              rebind={"prior_attribution_request_sha256": digest(q1_raw), "home_mount_dev": 149,
                      "tmp_mount_dev": 165, "prior_s0_device_differs": True})
    new["request.json"] = encode(q2)
    archive_files = {group + "/" + name: (str(root / name), data)
                     for group, root, entries in (("recovery", RECOVERY, recovery), ("attribution", STAGE, new))
                     for name, data in entries.items()}
    dest = HERE / "transport_v8ot2r_v2"
    dest.mkdir()
    for name, data in new.items():
        with (dest / name).open("xb") as handle:
            handle.write(data)
    bundle = dest / "PV_SCALE_S0_grad_attr_v8ot2r_transport_v2.tar.gz"
    with tarfile.open(bundle, "x:gz") as tar:
        for name, (_, data) in archive_files.items():
            entry = tarfile.TarInfo(name)
            entry.size, entry.mode = len(data), 0o600
            tar.addfile(entry, io.BytesIO(data))
    with tarfile.open(bundle, "r:gz") as tar:
        assert tar.getnames() == list(archive_files)
        for member in tar:
            assert member.isfile() and tar.extractfile(member).read() == archive_files[member.name][1]
    mapping = dict(hostname=HOST, gpu_uuid=GPU, request_sha256=digest(new["request.json"]),
                   upload_source="/home/jovyan/" + bundle.name, archive_sha256=digest(bundle.read_bytes()),
                   archive_bytes=bundle.stat().st_size, create_directories=[str(RECOVERY), str(STAGE)], overwrite=False,
                   members=[dict(member=name, destination=path, bytes=len(data), sha256=digest(data))
                            for name, (path, data) in archive_files.items()])
    with (dest / "transport_mapping.json").open("xb") as f:
        f.write(encode(mapping))
    print(json.dumps({k: mapping[k] for k in ("request_sha256", "archive_sha256", "archive_bytes")}))


if __name__ == "__main__":
    main()
