"""Package the exact four M8_C transport members and their no-overwrite map."""

import gzip
import io
import json
from pathlib import Path, PurePosixPath
import tarfile

import pv_mq_m8_c_train as worker
from freeze_m8_c_request import T, T_REQ, T_AUDIT, AUDIT_NAME

HERE = Path(__file__).resolve().parent
REQUEST_SHA = "1a3a375793090363df52d5b7a87df433d275e9746720179f9d1988d95d068cd1"
PREFIX = "PV_MQ_M8_C_way2lg"


def main():
    request = HERE / worker.REQUEST
    blob = request.read_bytes()
    worker.need(worker.digest(blob) == REQUEST_SHA, "frozen request")
    q = json.loads(blob)
    stage = PurePosixPath(q["stage"])
    worker.need(str(stage) == worker.STAGE and q["output"] == worker.OUTPUT
                and set(q["payload"]) == {worker.ENTRY, worker.LAUNCH}
                and q["run_identity"] == worker.IDENTITY and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION"
                and q["t8_training_request_sha256"] == T_REQ and q["t8_pair_receipt"]["sha256"] == T_AUDIT,
                "M8_C frozen scope")
    receipt = T / "post_training_freeze_audit_v1" / AUDIT_NAME
    pins = [(HERE / worker.ENTRY, q["payload"][worker.ENTRY]),
            (HERE / worker.LAUNCH, q["payload"][worker.LAUNCH]),
            (receipt, q["t8_pair_receipt"]),
            (request, dict(path=str(stage / request.name), bytes=len(blob), sha256=REQUEST_SHA))]
    worker.need(len({p.name for p, _ in pins}) == 4, "four unique members")

    rows = []
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buffer, mode="wb", mtime=0) as zipped:
        with tarfile.open(fileobj=zipped, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for path, pin in pins:
                data = path.read_bytes()
                dest = str(stage / path.name)
                worker.need(pin == dict(path=dest, bytes=len(data), sha256=worker.digest(data)),
                            f"bound member {path.name}")
                entry = tarfile.TarInfo(path.name)
                entry.size = len(data)
                entry.mode = 0o700 if path.name == worker.LAUNCH else 0o600
                tar.addfile(entry, io.BytesIO(data))
                rows.append(dict(member=entry.name, destination=dest, bytes=entry.size,
                                 sha256=pin["sha256"], mode=oct(entry.mode)))
    data = buffer.getvalue()
    archive_sha = worker.digest(data)
    name = PREFIX + "_transport_v1.tar.gz"
    mapping = dict(schema="PV_MQ_M8_C_NO_OVERWRITE_INSTALL_V1", hostname=q["hostname"], uid=q["uid"], device=q["device"],
                   upload_source="/home/jovyan/" + name, archive_bytes=len(data), archive_sha256=archive_sha,
                   request_sha256=REQUEST_SHA, t8_pair_receipt_sha256=T_AUDIT, members=rows,
                   create_directories=[str(stage)], install_directory_mode="0o700", overwrite=False,
                   output_must_be_absent_and_is_created_only_by_worker=q["output"],
                   parent_devices=q["parent_devices"], minimum_disk_bytes=q["limits"]["min_disk_bytes"],
                   minimum_gpu_free_mib=q["limits"]["min_gpu_free_mib"],
                   minimum_host_available_bytes=q["limits"]["min_host_available_bytes"],
                   reused_asset_pins={k:q[k] for k in ("python","p0_request","p0_worker","historical_train_request",
                                                       "lifecycle_source","t8_c_entry","m8_initial")},
                   reused_control_pins=q["controls"], reused_training_point_files=315,
                   install_starts_training=False, separate_training_authorization_required=True)
    out = HERE / "transport_way2lg_v1"
    out.mkdir()
    archive_path = out / name
    with archive_path.open("xb") as f:
        f.write(data)
    checksum = out / (name + ".sha256")
    with checksum.open("x", encoding="ascii", newline="\n") as f:
        f.write(f"{archive_sha}  {name}\n")
    mapping_path = out / (PREFIX + "_install_mapping_v1.json")
    with mapping_path.open("x", encoding="utf8", newline="\n") as f:
        json.dump(mapping, f, indent=2, sort_keys=True, allow_nan=False)
        f.write("\n")
    worker.need(worker.digest(archive_path.read_bytes()) == archive_sha
                and checksum.read_text(encoding="ascii").split() == [archive_sha, name]
                and json.loads(mapping_path.read_bytes()) == mapping, "local readback")
    with tarfile.open(archive_path, "r:gz") as tar:
        for entry, row in zip(tar, rows, strict=True):
            worker.need(entry.isfile() and entry.name == row["member"] and entry.size == row["bytes"]
                        and oct(entry.mode) == row["mode"]
                        and worker.digest(tar.extractfile(entry).read()) == row["sha256"], "member readback")
    print(json.dumps(dict(archive_bytes=len(data), archive_sha256=archive_sha,
                          mapping_sha256=worker.digest(mapping_path.read_bytes()),
                          request_sha256=REQUEST_SHA, files=len(rows))))


if __name__ == "__main__":
    main()
