"""Freeze the three pending Fold C measurement files and their install mapping."""

import gzip
import io
import json
from pathlib import PurePosixPath
import tarfile

from freeze_resource_c_request import ENTRY, HERE, LAUNCH, OUTPUT, READY, REQUEST, SCOPE_SHA, STAGE, encode, write
from pv_mq_resource_c_once import need, sha

REQUEST_SHA = "85644166887f5b80125600a7bfff4f19d0f2af29efc67bcd124bd47f5dded38d"
PREFIX = "PV_MQ_MT_C_resource_way2lg"
MEMBERS = (ENTRY, LAUNCH, REQUEST)


def main():
    contents = {name: (HERE / name).read_bytes() for name in MEMBERS}
    q = json.loads(contents[REQUEST])
    need(sha(contents[REQUEST]) == REQUEST_SHA and
         (HERE / (REQUEST + ".sha256")).read_text().split() == [REQUEST_SHA, REQUEST], "frozen request")
    need(q["schema"] == "PV_MQ_MT_C_RESOURCE_ONCE_V1" and q["fold"] == "C"
         and q["status"] == "PENDING_EXPLICIT_AUTHORIZATION" and not q["automatic_retry"]
         and q["stage"] == STAGE and q["output"] == OUTPUT and set(q["payload"]) == {ENTRY, LAUNCH}, "request scope")
    evidence = {
        "readiness_sha256": READY,
        "input_scope_sha256": HERE / "PV_MQ_MT_C_resource_input_scope_v1.json",
        "request_contract_sha256": HERE / "PV_MQ_MT_C_resource_request_contract_v1.json",
    }
    need(q["input_scope_sha256"] == SCOPE_SHA, "input scope identity")
    for key, path in evidence.items():
        need(sha(path.read_bytes()) == q[key], key)

    rows = []
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buffer, mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for name, data in contents.items():
                target = str(PurePosixPath(STAGE) / name)
                item = tarfile.TarInfo(name)
                item.mode = 0o700 if name == LAUNCH else 0o600
                item.size = len(data)
                digest = sha(data)
                if name != REQUEST:
                    need(q["payload"][name] == dict(path=target, bytes=item.size, sha256=digest), name)
                tar.addfile(item, io.BytesIO(data))
                rows.append(dict(member=name, destination=target, mode=oct(item.mode), bytes=item.size, sha256=digest))
    archive = buffer.getvalue()
    archive_sha = sha(archive)
    archive_name = PREFIX + "_transport_v1.tar.gz"
    mapping = dict(
        schema="PV_MQ_MT_C_RESOURCE_NO_OVERWRITE_INSTALL_V1", fold="C", hostname=q["hostname"],
        uid=q["uid"], device=q["device"], parent_devices=q["parent_devices"],
        upload_source=f"/home/jovyan/{archive_name}", archive_bytes=len(archive),
        archive_sha256=archive_sha, request_sha256=REQUEST_SHA,
        members=rows, create_directories=[STAGE], install_directory_mode="0o700", overwrite=False,
        output_must_be_absent_and_is_created_only_by_worker=OUTPUT,
        minimum_disk_bytes=q["limits"]["min_disk_bytes"], minimum_gpu_free_mib=q["limits"]["min_gpu_free_mib"],
        minimum_host_available_bytes=q["limits"]["min_host_available_bytes"],
        preparation_readiness_sha256=q["readiness_sha256"], input_scope_sha256=q["input_scope_sha256"],
        request_contract_sha256=q["request_contract_sha256"],
        reused_asset_pins={key: q[key] for key in ("python", "p0_request", "p0_worker", "foldc_adapter",
                                                  "foldc_constructor", "historical_train_request", "checkpoints",
                                                  "batch", "inputs")},
        reused_native_dependency_source="Fold C historical request via collect_native_assets; attention_8k.py from the frozen P0 request",
        install_starts_measurement=False, separate_measurement_authorization_required=True,
    )
    out = HERE / "transport_way2lg_v1"
    out.mkdir(exist_ok=True)
    archive_path = out / archive_name
    mapping_path = out / (PREFIX + "_install_mapping_v1.json")
    sidecar = out / (archive_name + ".sha256")
    write(archive_path, archive)
    write(sidecar, f"{archive_sha}  {archive_name}\n".encode("ascii"))
    write(mapping_path, encode(mapping))

    saved_map = json.loads(mapping_path.read_bytes())
    need(saved_map == mapping and sha(archive_path.read_bytes()) == archive_sha and
         sidecar.read_text(encoding="ascii").split() == [archive_sha, archive_name], "transport and mapping readback")
    with tarfile.open(archive_path, "r:gz") as tar:
        for member, row in zip(tar, saved_map["members"], strict=True):
            need(member.isfile() and member.name == row["member"] and member.size == row["bytes"] and
                 oct(member.mode) == row["mode"] and tar.extractfile(member).read() == contents[row["member"]],
                 f"transport member: {row['member']}")
    print(json.dumps(dict(archive_bytes=len(archive), archive_sha256=archive_sha,
                          mapping_sha256=sha(mapping_path.read_bytes()), members=rows)))


if __name__ == "__main__":
    main()
