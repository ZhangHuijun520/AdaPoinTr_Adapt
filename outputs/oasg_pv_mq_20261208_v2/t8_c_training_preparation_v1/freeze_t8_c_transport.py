"""Package the frozen T8_C request and exact installation members locally."""

import gzip
import io
import json
from pathlib import Path, PurePosixPath
import tarfile

import pv_mq_t8_c_train as worker

HERE = Path(__file__).resolve().parent
PAIR = HERE.parent / "foldc_pair_contract_v1"
REQUEST_SHA = "5cee3584394f74a55c20bc3019ee84b5c5c019317a97e938061a46dad8aaae6e"
PREFIX = "PV_MQ_T8_C_way2lg"


def main():
    request = HERE / worker.REQUEST
    contents = request.read_bytes()
    worker.need(worker.digest(contents) == REQUEST_SHA, "unchanged T8_C request digest")
    q = json.loads(contents)
    stage = PurePosixPath(worker.STAGE)
    worker.need(q["stage"] == str(stage) and q["output"] == worker.OUTPUT
                and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION" and q["run_identity"] == worker.IDENTITY
                and set(q["payload"]) == {worker.ENTRY, worker.LAUNCH} and set(q["controls"]) == worker.NAMES,
                "exact authorized transport scope")
    pins = [(name, HERE / name, q["payload"][name]) for name in (worker.ENTRY, worker.LAUNCH)]
    for pin in q["controls"].values():
        name = PurePosixPath(pin["path"]).name
        pins.append((name, PAIR / name, pin))
    pins.append((request.name, request, dict(path=str(stage / request.name), bytes=len(contents), sha256=REQUEST_SHA)))
    worker.need(len(pins) == len({row[0] for row in pins}) == 9, "nine distinct members")
    rows = []
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buffer, mode="wb", mtime=0) as zipped:
        with tarfile.open(fileobj=zipped, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for name, local, pin in pins:
                data = local.read_bytes()
                destination = str(stage / name)
                worker.need(pin == dict(path=destination, bytes=len(data), sha256=worker.digest(data)),
                            f"binding: {name}")
                member = tarfile.TarInfo(name)
                member.size = len(data)
                member.mode = 0o700 if name == worker.LAUNCH else 0o600
                tar.addfile(member, io.BytesIO(data))
                rows.append(dict(member=name, destination=destination, mode=oct(member.mode),
                                 bytes=len(data), sha256=pin["sha256"]))

    data = buffer.getvalue()
    archive_sha = worker.digest(data)
    name = PREFIX + "_transport_v1.tar.gz"
    mapping = dict(schema="PV_MQ_T8_C_NO_OVERWRITE_INSTALL_V1", hostname=q["hostname"], uid=q["uid"],
                   device=q["device"], upload_source="/home/jovyan/" + name, archive_bytes=len(data),
                   archive_sha256=archive_sha, request_sha256=REQUEST_SHA,
                   members=rows, create_directories=[str(stage)], overwrite=False, install_directory_mode="0o700",
                   output_must_be_absent_and_is_created_only_by_worker=q["output"],
                   fold_c_pair_contract_sha256=q["controls"]["pair"]["sha256"],
                   preparation_readiness_sha256=q["controls"]["readonly"]["sha256"],
                   parent_devices=q["parent_devices"], minimum_disk_bytes=q["limits"]["min_disk_bytes"],
                   minimum_gpu_free_mib=q["limits"]["min_gpu_free_mib"],
                   minimum_host_available_bytes=q["limits"]["min_host_available_bytes"],
                   reused_asset_pins={k: q[k] for k in ("python", "p0_request", "p0_worker",
                                                       "lifecycle_source", "historical_train_request")},
                   reused_training_rows_sha256=q["controls"]["rows"]["sha256"], reused_training_point_files=315,
                   reused_native_dependency_source="exact Fold C historical request via P0 collect_native_assets",
                   install_starts_training=False, separate_training_authorization_required=True,
                   GPU_availability_confirmation_required_before_training=True)
    out = HERE / "transport_way2lg_v1"
    out.mkdir()
    archive_path = out / name
    with archive_path.open("xb") as stream:
        stream.write(data)
    checksum = out / (name + ".sha256")
    with checksum.open("x", encoding="ascii", newline="\n") as stream:
        stream.write(f"{archive_sha}  {name}\n")
    map_path = out / (PREFIX + "_install_mapping_v1.json")
    with map_path.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(mapping, stream, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")
    worker.need(json.loads(map_path.read_bytes()) == mapping and worker.digest(archive_path.read_bytes()) == archive_sha
                and checksum.read_text(encoding="ascii").split() == [archive_sha, name], "local transport readback")
    with tarfile.open(archive_path, "r:gz") as tar:
        for member, row in zip(tar, rows, strict=True):
            worker.need(member.isfile() and member.name == row["member"] and member.size == row["bytes"]
                        and oct(member.mode) == row["mode"] and worker.digest(tar.extractfile(member).read()) == row["sha256"],
                        f"archive member readback: {row['member']}")
    print(json.dumps(dict(archive_bytes=len(data), archive_sha256=archive_sha,
                          mapping_sha256=worker.digest(map_path.read_bytes()), request_sha256=REQUEST_SHA,
                          verified_members=len(rows))))


if __name__ == "__main__":
    main()
