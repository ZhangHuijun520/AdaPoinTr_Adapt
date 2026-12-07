"""Prepare the non-overwriting S0 preflight binding correction."""
import ast
import hashlib
import io
import json
from pathlib import Path
import tarfile

root = Path(__file__).resolve().parent
prior = root / "transport_v8ot2r_v2"
dest = root / "transport_v8ot2r_v3"
worker = "run_attribution_once_v3.py"
launcher = "launch_attribution_v3.sh"
req = "request_v3.json"
sha = lambda data: hashlib.sha256(data).hexdigest()
encode = lambda obj: (json.dumps(obj, indent=2, allow_nan=False) + "\n").encode()
old = json.loads((prior / "request.json").read_bytes())
assert sha((prior / "request.json").read_bytes()) == "6cd9c629b3e91d8daef43a5b940ad569492ad81e7f6edccaa611c7e2a249d129"
source = (prior / "run_attribution_once_v2.py").read_bytes()
launch = (prior / "launch_attribution_v2.sh").read_bytes()
assert sha(source) == old["payload"]["run_attribution_once_v2.py"]
assert sha(launch) == old["payload"]["launch_attribution_v2.sh"]
data = {
    worker: source.replace(b'STAGE / "request.json"', b'STAGE / "request_v3.json"')
                  .replace(b'"run_attribution_once_v1.py"', b'Path(__file__).name')
                  .replace(b'"launch_attribution_v2.sh"', b'"launch_attribution_v3.sh"'),
    launcher: launch.replace(b"run_attribution_once_v2.py", worker.encode())
                    .replace(b"/request.json", b"/request_v3.json"),
}
defs = lambda code: {n.name: ast.dump(n) for n in ast.parse(code).body if isinstance(n, ast.FunctionDef)}
assert {k:v for k,v in defs(data[worker]).items() if k != "prepare"} == {
    k:v for k,v in defs(source).items() if k != "prepare"}
new = dict(old, payload={worker: sha(data[worker]), "attribution_math_v1.py": old["payload"]["attribution_math_v1.py"],
                         launcher: sha(data[launcher])})
data[req] = encode(new)
dest.mkdir()
for name, raw in data.items():
    (dest / name).write_bytes(raw)
archive = dest / "PV_SCALE_S0_grad_attr_v8ot2r_transport_v3.tar.gz"
with tarfile.open(archive, "x:gz") as tar:
    for name, raw in data.items():
        info = tarfile.TarInfo(name)
        info.mode, info.size = 0o600, len(raw)
        tar.addfile(info, io.BytesIO(raw))
with tarfile.open(archive) as tar:
    assert tar.getnames() == list(data)
    assert all(tar.extractfile(n).read() == raw for n, raw in data.items())
mapping = dict(hostname=old["hostname"], gpu_uuid=old["gpu_uuid"], request_sha256=sha(data[req]),
               upload_source="/home/jovyan/" + archive.name, archive_sha256=sha(archive.read_bytes()),
               archive_bytes=archive.stat().st_size, create_directories=[], overwrite=False,
               members=[dict(member=n, destination=old["stage"] + "/" + n, bytes=len(raw), sha256=sha(raw))
                        for n, raw in data.items()])
(dest / "transport_mapping.json").write_bytes(encode(mapping))
print(mapping["request_sha256"], mapping["archive_sha256"])
