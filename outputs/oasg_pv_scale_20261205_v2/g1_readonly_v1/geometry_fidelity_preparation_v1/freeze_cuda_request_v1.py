"""Freeze and validate the local G1-Q request and staged transport."""

import hashlib
import json
from pathlib import Path, PurePosixPath
import tarfile

from g1q_cuda_once_v1 import COUNTS, GPU, HOST, LEVELS, LIMITS, NAMES, OUT, ROOT, STAGE


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.write("\n")


def linux_path(local_representation):
    """Preserve absolute Linux paths in manifests produced by Windows Python."""
    posix = PurePosixPath(local_representation.as_posix())
    if not posix.is_absolute() or "\\" in str(posix):
        raise ValueError(f"not an absolute Linux path: {posix}")
    return posix


def main():
    here = Path(__file__).resolve().parent
    fixtures = here / "fixtures_v1"
    transform = here / "transform_receipt.json"
    mesh = here / "mesh_cpu_contract_receipt.json"
    manifest = fixtures / "manifest.json"
    records = json.loads(manifest.read_bytes())
    if json.loads(transform.read_bytes())["verified_files"] != 24 or json.loads(mesh.read_bytes())["status"] != "PASS":
        raise ValueError("contract not ready")
    jobs = [[name, n] for name in NAMES for n in COUNTS] + [[NAMES[0], COUNTS[0]]]
    files = {f"{name}_{n}.ply": fixtures / f"{name}_{n}.ply" for name, n in jobs}
    for name, n in jobs:
        if digest(files[f"{name}_{n}.ply"]) != records["cases"][name]["inputs"][str(n)]["sha256"]:
            raise ValueError("fixture changed")
    files.update({p: here / p for p in ("g1q_cuda_once_v1.py", "g1q_sap_worker_v1.py",
                 "g1q_mesh_v1.py", "g1q_transform_v1.py", "g1q_geometry_v1.py", "transform_receipt.json")})
    files["manifest.json"] = manifest
    source_pins = json.loads((here / "remote_pins_v1.json").read_bytes())
    root, stage, output = map(linux_path, (ROOT, STAGE, OUT))
    pins = {str(root / p): sha for p, sha in source_pins.items()}
    pins.update({str(stage / p): digest(src) for p, src in files.items() if not p.endswith(".ply")})
    delivery = here / "cuda_transport_v2"
    delivery.mkdir()
    request = delivery / "request.json"
    write(request, {
        "schema": "PV_SCALE_G1Q_CUDA_ONCE_V1", "hostname": HOST, "gpu": GPU, "gpu_driver": "570.190",
        "stage": str(stage), "output": str(output), "jobs": jobs, "levels": LEVELS,
        "fixed_profile": {"seed": 1457, "epochs_inclusive": [0, 1000],
            "initial_source_rows": 20000, "resample_after_epochs": [200, 400, 600, 800],
            "level_lr": [.002, .0014, .00098], "psr_sigma": 2, "zero_level": 0,
            "do_not_train_network_weights": True, "final_mesh_coordinates": "world_mm"},
        "limits": LIMITS, "pins": pins, "automatic_retry": False,
        "local_evidence": {"mesh_cpu_contract_sha256": digest(mesh),
                           "transform_cpu_contract_sha256": digest(transform),
                           "fixture_contract_sha256": digest(here / "cpu_contract_receipt_v1.json")},
    })
    files["request.json"] = request
    tar_path = delivery / "PV_SCALE_G1Q_nv0dr7_transport_v2.tar.gz"
    with tarfile.open(tar_path, "x:gz") as bundle:
        for name, path in files.items():
            bundle.add(path, arcname=name)
    with tarfile.open(tar_path, "r:gz") as bundle:
        members = bundle.getmembers()
        if [m.name for m in members] != list(files) or any(not m.isfile() for m in members):
            raise ValueError("archive member identity differs")
        for member in members:
            with bundle.extractfile(member) as stored:
                if hashlib.sha256(stored.read()).hexdigest() != digest(files[member.name]):
                    raise ValueError("archive member hash differs")
    write(delivery / "transport_mapping.json", {"policy": "no overwrite; paths must be absent",
        "create_directories": [str(stage)], "destination_root": str(stage),
        "archive": {"file": tar_path.name, "bytes": tar_path.stat().st_size, "sha256": digest(tar_path)},
        "request_sha256": digest(request),
        "members": [{"member": p, "destination": str(stage / p),
                     "bytes": src.stat().st_size, "sha256": digest(src)} for p, src in files.items()]})
    print(json.dumps({"request": digest(request), "archive": digest(tar_path), "file_count": len(files)}))


if __name__ == "__main__":
    main()
