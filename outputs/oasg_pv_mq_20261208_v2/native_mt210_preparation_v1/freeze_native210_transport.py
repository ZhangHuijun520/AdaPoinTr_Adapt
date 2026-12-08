"""Freeze the four already-bound Native210 installation members locally."""

import gzip
import io
import json
from pathlib import Path, PurePosixPath
import tarfile

import freeze_native210_request as freeze
import pv_mq_native210_once as worker

HERE = Path(__file__).resolve().parent
REQUEST_SHA = "b81a40523b921e60f2680e6673c9afc32536c03643e4bab650089dd66a2b12f6"
PREFIX = "PV_MQ_MT_D_native210_way2lg"
CONTENTS = ("pv_mq_native210_once.py", "launch_pv_mq_native210_once.sh", freeze.SCOPE, worker.REQUEST)


def main():
    stage = PurePosixPath(worker.STAGE.as_posix())
    output = PurePosixPath(worker.OUTPUT.as_posix())
    request = freeze.frozen(HERE / worker.REQUEST, REQUEST_SHA)
    worker.verify_contract(request, stage, output)
    scope_record = request["payload"][freeze.SCOPE]
    scope = freeze.frozen(HERE / freeze.SCOPE, scope_record["sha256"])
    rows = worker.read_scope(scope, freeze.INPUT_ROOT)
    ready = freeze.frozen(HERE / freeze.READY, request["readiness_sha256"])
    worker.need(ready["inputs_verified"] == len(rows) == 105
                and set(ready["core"]["targets"]) == {str(stage), str(output)}, "bound readiness")
    members, content = [], {}
    for name in CONTENTS:
        raw = (HERE / name).read_bytes()
        mode = 0o700 if name.endswith(".sh") else 0o600
        pin = dict(path=str(stage / name), bytes=len(raw), sha256=worker.digest(raw))
        if name == worker.REQUEST:
            worker.need(pin["sha256"] == REQUEST_SHA, "request bytes")
        else:
            worker.need(pin == request["payload"][name], f"request payload drift: {name}")
        content[name] = raw
        members.append(dict(member=name, destination=pin["path"], mode=oct(mode),
                            bytes=pin["bytes"], sha256=pin["sha256"]))

    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buffer, mtime=0) as zipped:
        with tarfile.open(fileobj=zipped, mode="w", format=tarfile.USTAR_FORMAT) as archive:
            for row in members:
                name = row["member"]
                entry = tarfile.TarInfo(name)
                entry.size = row["bytes"]
                entry.mode = int(row["mode"], 8)
                archive.addfile(entry, io.BytesIO(content[name]))
    raw_archive = buffer.getvalue()
    archive_sha = worker.digest(raw_archive)
    archive_name = PREFIX + "_transport_v1.tar.gz"
    direct = {key: request[key] for key in ("python", "p0_request", "p0_worker", "observer", "checkpoints")}
    mapping = dict(
        schema="PV_MQ_MT_D_NATIVE210_NO_OVERWRITE_INSTALL_V1", hostname=request["hostname"], uid=request["uid"],
        device=request["device"], upload_source="/home/jovyan/" + archive_name,
        archive_bytes=len(raw_archive), archive_sha256=archive_sha, request_sha256=REQUEST_SHA,
        members=members, create_directories=[str(stage)], install_directory_mode="0o700",
        overwrite=False, output_must_be_absent_and_is_created_only_by_worker=str(output),
        parent_devices=request["parent_devices"], preparation_readiness_sha256=request["readiness_sha256"],
        minimum_disk_bytes=request["limits"]["min_disk_bytes"],
        minimum_gpu_free_mib=request["limits"]["min_gpu_free_mib"],
        minimum_host_available_bytes=request["limits"]["min_host_available_bytes"],
        reused_asset_pins=direct, reused_development_point_files=len(rows),
        reused_development_scope_sha256=scope_record["sha256"],
        reused_native_dependency_rows=ready["core"]["dependency_count"],
        reused_native_dependency_source="P0 request via collect_native_assets plus frozen attention_8k.py",
        install_starts_prediction=False, separate_prediction_authorization_required=True,
    )
    out = HERE / "transport_way2lg_v1"
    out.mkdir()
    with (out / archive_name).open("xb") as stream:
        stream.write(raw_archive)
    with (out / (archive_name + ".sha256")).open("x", encoding="ascii", newline="\n") as stream:
        stream.write(f"{archive_sha}  {archive_name}\n")
    mapping_file = out / (PREFIX + "_install_mapping_v1.json")
    worker.emit(mapping_file, mapping)
    worker.need(json.loads(mapping_file.read_bytes()) == mapping, "installation map roundtrip")
    worker.need(worker.file_hash(out / archive_name) == archive_sha, "archive roundtrip")
    with tarfile.open(out / archive_name, "r:gz") as archive:
        entries = archive.getmembers()
        worker.need([item.name for item in entries] == list(CONTENTS), "exact ordered archive membership")
        for item, row in zip(entries, members):
            worker.need(item.isfile() and item.size == row["bytes"] and item.mode == int(row["mode"], 8)
                        and worker.digest(archive.extractfile(item).read()) == row["sha256"],
                        f"archive member readback: {item.name}")
    print(json.dumps(dict(archive_bytes=len(raw_archive), archive_sha256=archive_sha,
                          mapping_sha256=worker.file_hash(mapping_file), request_sha256=REQUEST_SHA,
                          verified_members=len(members)), sort_keys=True))


if __name__ == "__main__":
    main()
