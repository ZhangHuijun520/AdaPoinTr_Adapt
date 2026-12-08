"""Build and verify the four-file Fold C Native prediction transport."""

import gzip
import io
import json
from pathlib import Path, PurePosixPath
import tarfile

import pv_mq_foldc_native210_once as worker
from derive_foldc_native210_entry import ENTRY, LAUNCH, REQUEST, SCOPE, STAGE, OUTPUT
from freeze_foldc_native210_request import READY, frozen

HERE = Path(__file__).resolve().parent
REQUEST_SHA = "32a69b5523820ddf0d9afc45225d2200837934d60b4a9c7eb0237bdf0d1a5fc6"
PREFIX = "PV_MQ_MT_C_native210_way2lg"
CONTENTS = (ENTRY, LAUNCH, SCOPE, REQUEST)


def main():
    stage, output = PurePosixPath(STAGE), PurePosixPath(OUTPUT)
    q = frozen(HERE / REQUEST, REQUEST_SHA)
    worker.verify_contract(q, stage, output)
    scope = frozen(HERE / SCOPE, q["payload"][SCOPE]["sha256"])
    rows = worker.read_scope(scope, PurePosixPath(q["input_root"]))
    readiness = frozen(HERE / READY, q["readiness_sha256"])
    worker.need(readiness["inputs_verified"] == len(rows) == 105
                and set(readiness["core"]["targets"]) == {STAGE, OUTPUT}
                and len(set(CONTENTS)) == 4, "bound readiness")
    inventory = []
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buffer, mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for member in CONTENTS:
                data = (HERE / member).read_bytes()
                dest = str(stage / member)
                sha = worker.digest(data)
                if member == REQUEST:
                    worker.need(sha == REQUEST_SHA, "unchanged request")
                else:
                    worker.need(q["payload"][member] == dict(path=dest, bytes=len(data), sha256=sha),
                                f"payload drift: {member}")
                info = tarfile.TarInfo(member)
                info.mode = 0o700 if member == LAUNCH else 0o600
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
                inventory.append(dict(member=member, destination=dest, bytes=info.size,
                                      mode=oct(info.mode), sha256=sha))
    raw = buffer.getvalue()
    archive_sha = worker.digest(raw)
    archive_name = PREFIX + "_transport_v1.tar.gz"
    mapping = dict(
        schema="PV_MQ_MT_C_NATIVE210_NO_OVERWRITE_INSTALL_V1",
        hostname=q["hostname"], uid=q["uid"], device=q["device"],
        upload_source="/home/jovyan/" + archive_name, archive_bytes=len(raw), archive_sha256=archive_sha,
        request_sha256=REQUEST_SHA, create_directories=[STAGE], install_directory_mode="0o700",
        overwrite=False, output_must_be_absent_and_is_created_only_by_worker=OUTPUT,
        members=inventory, parent_devices=q["parent_devices"],
        minimum_disk_bytes=q["limits"]["min_disk_bytes"], minimum_gpu_free_mib=q["limits"]["min_gpu_free_mib"],
        minimum_host_available_bytes=q["limits"]["min_host_available_bytes"],
        preparation_readiness_sha256=q["readiness_sha256"],
        reused_asset_pins={k:q[k] for k in ("python", "p0_request", "p0_worker", "observer", "checkpoints",
                                            "historical_train_request", "foldc_constructor", "foldc_adapter")},
        reused_development_point_files=len(rows), reused_development_scope_sha256=q["payload"][SCOPE]["sha256"],
        reused_native_dependency_rows=readiness["core"]["dependency_count"],
        reused_native_dependency_source="Fold C historical request via frozen P0 collector and the bound attention adapter",
        install_starts_prediction=False, separate_prediction_authorization_required=True,
    )
    folder = HERE / "transport_way2lg_v1"
    folder.mkdir()
    archive = folder / archive_name
    with archive.open("xb") as f:
        f.write(raw)
    sha_path = folder / (archive_name + ".sha256")
    with sha_path.open("x", encoding="ascii", newline="\n") as f:
        f.write(f"{archive_sha}  {archive_name}\n")
    map_path = folder / (PREFIX + "_install_mapping_v1.json")
    worker.emit(map_path, mapping)
    worker.need(json.loads(map_path.read_bytes()) == mapping and worker.file_hash(archive) == archive_sha
                and sha_path.read_text(encoding="ascii").split() == [archive_sha, archive_name], "archive and map readback")
    with tarfile.open(archive, "r:gz") as tar:
        for m, row in zip(tar, inventory, strict=True):
            worker.need(m.isfile() and m.name == row["member"] and m.size == row["bytes"]
                        and oct(m.mode) == row["mode"] and worker.digest(tar.extractfile(m).read()) == row["sha256"],
                        "member readback " + m.name)
    print(json.dumps(dict(archive_bytes=len(raw), archive_sha256=archive_sha,
                          mapping_sha256=worker.file_hash(map_path), request_sha256=REQUEST_SHA, members=len(inventory))))


if __name__ == "__main__":
    main()
