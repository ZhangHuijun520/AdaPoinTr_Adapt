"""Verify the local download against the independent server freeze audit."""

from pathlib import Path
import tarfile

import freeze_native210_request as freeze
import pv_mq_native210_once as worker

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local_prediction_download_v1"
SERVER = HERE / "PV_MQ_MT_D_native210_formal_freeze_audit_v1.json"
SERVER_SHA = "93cb55c6bcd386f12556f8f36baf28e5a74fd8f219b3a4e96e4413dd3bed4f1c"
RECEIPT = LOCAL / "PV_MQ_MT_D_native210_local_download_receipt_v1.json"


def verify_members(archive, bindings):
    with tarfile.open(archive, "r:gz") as tar:
        for entry, pin in zip(tar, bindings, strict=True):
            worker.need(entry.isfile() and entry.name == pin["name"] and Path(entry.name).name == entry.name
                        and entry.size == pin["bytes"] and entry.size < 8 * 2**20, "local member inventory")
            data = tar.extractfile(entry).read()
            worker.need(len(data) == pin["bytes"] and worker.digest(data) == pin["sha256"],
                        f"local member hash: {entry.name}")


def main():
    evidence = freeze.frozen(SERVER, SERVER_SHA)
    worker.need(evidence["status"] == "PV_MQ_MT_D_NATIVE210_FORMAL_READONLY_FREEZE_AUDIT_PASS"
                and evidence["verified_archive_members"] == len(evidence["archive_members"]) == 211
                and evidence["paired_cases"] == 105, "prediction freeze receipt")
    files = {name: freeze.record(LOCAL / name) for name in evidence["observation"]["files"]}
    for name, pin in evidence["observation"]["files"].items():
        worker.need(all(files[name][k] == v for k, v in pin.items()), f"downloaded asset: {name}")
    archive = LOCAL / "predictions.tar.gz"
    worker.need((LOCAL / "predictions.tar.gz.sha256").read_text().split() ==
                [files[archive.name]["sha256"], archive.name], "archive SHA256 sidecar")
    verify_members(archive, evidence["archive_members"])
    worker.emit(RECEIPT, dict(status="LOCAL_DOWNLOAD_VERIFIED", files=files, verified_members=211,
                             case_pairs=105, prediction_audit_sha256=SERVER_SHA, prediction_request_sha256=evidence["request_sha256"]))
    print(worker.file_hash(RECEIPT))


if __name__ == "__main__":
    main()
