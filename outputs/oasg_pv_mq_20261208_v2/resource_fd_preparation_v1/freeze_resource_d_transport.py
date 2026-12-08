"""Build and verify the three-file transport for the frozen PV-MQ resource run."""

import gzip
import io
import json
from pathlib import Path, PurePosixPath
import tarfile

import pv_mq_resource_d_once as worker

HERE = Path(__file__).resolve().parent
SHA = "4c52fbdf73e21f1f537cf9a160e57e6ed3f63a45e4ac18eb5c112e13e18ec045"
PREFIX = "PV_MQ_MT_D_resource_way2lg"
MEMBERS = (worker.ENTRY, worker.LAUNCH, worker.REQUEST)


def main():
    request = HERE / worker.REQUEST
    raw_request = request.read_bytes()
    worker.need(worker.sha(raw_request) == SHA, "frozen request SHA256")
    q = json.loads(raw_request)
    worker.need(q["schema"] == "PV_MQ_MT_D_RESOURCE_ONCE_V1"
                and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION"
                and q["stage"] == worker.STAGE and q["output"] == worker.OUTPUT
                and set(q["payload"]) == set(MEMBERS[:2]), "pending installation scope")
    for kind in ("CPU_contract", "readiness"):
        name = f"PV_MQ_MT_D_resource_{kind}_v1"
        worker.need(worker.sha((HERE / f"{name}.json").read_bytes()) == q[f"{name}_sha256"],
                    f"frozen {kind} SHA256")

    stage = PurePosixPath(q["stage"])
    content = {name: (HERE / name).read_bytes() for name in MEMBERS}
    rows = []
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buffer, mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for name in MEMBERS:
                data = content[name]
                item = tarfile.TarInfo(name)
                item.mode = 0o700 if name == worker.LAUNCH else 0o600
                item.size = len(data)
                digest = worker.sha(data)
                dest = str(stage / name)
                if name != worker.REQUEST:
                    worker.need(q["payload"][name] == dict(path=dest, bytes=len(data), sha256=digest),
                                f"frozen payload identity: {name}")
                tar.addfile(item, io.BytesIO(data))
                rows.append(dict(member=name, destination=dest, mode=oct(item.mode), bytes=item.size, sha256=digest))
    payload = buffer.getvalue()
    archive_name = PREFIX + "_transport_v1.tar.gz"
    archive_sha = worker.sha(payload)
    mapping = dict(
        schema="PV_MQ_MT_D_RESOURCE_NO_OVERWRITE_INSTALL_V1", hostname=q["hostname"], uid=q["uid"],
        device=q["device"], upload_source=f"/home/jovyan/{archive_name}", archive_bytes=len(payload),
        archive_sha256=archive_sha, request_sha256=SHA, members=rows, create_directories=[str(stage)],
        install_directory_mode="0o700", overwrite=False, parent_devices=q["parent_devices"],
        output_must_be_absent_and_is_created_only_by_worker=q["output"],
        minimum_disk_bytes=q["limits"]["min_disk_bytes"], minimum_gpu_free_mib=q["limits"]["min_gpu_free_mib"],
        minimum_host_available_bytes=q["limits"]["min_host_available_bytes"],
        preparation_readiness_sha256=q["PV_MQ_MT_D_resource_readiness_v1_sha256"],
        reused_asset_pins={k: q[k] for k in ("python", "p0_request", "p0_worker", "checkpoints",
                                            "historical_train_request", "batch", "inputs")},
        reused_native_dependency_source="Frozen P0 request via collect_native_assets plus attention_8k.py",
        install_starts_measurement=False, separate_measurement_authorization_required=True,
    )
    out = HERE / "transport_way2lg_v1"
    out.mkdir()
    archive_path = out / archive_name
    with archive_path.open("xb") as stream:
        stream.write(payload)
    sidecar = out / (archive_name + ".sha256")
    with sidecar.open("x", encoding="ascii", newline="\n") as stream:
        stream.write(f"{archive_sha}  {archive_name}\n")
    mapping_path = out / (PREFIX + "_install_mapping_v1.json")
    worker.emit(mapping_path, mapping)

    saved_map = json.loads(mapping_path.read_bytes())
    worker.need(saved_map == mapping and worker.sha(archive_path.read_bytes()) == archive_sha
                and sidecar.read_text(encoding="ascii").split() == [archive_sha, archive_name],
                "transport and mapping readback")
    with tarfile.open(archive_path, "r:gz") as tar:
        for member, row in zip(tar, saved_map["members"], strict=True):
            worker.need(member.isfile() and member.name == row["member"] and member.size == row["bytes"]
                        and oct(member.mode) == row["mode"]
                        and worker.sha(tar.extractfile(member).read()) == row["sha256"],
                        f"transport member: {row['member']}")
    print(json.dumps(dict(archive_bytes=len(payload), archive_sha256=archive_sha,
                          mapping_sha256=worker.sha(mapping_path.read_bytes()), members=len(rows))))


if __name__ == "__main__":
    main()
