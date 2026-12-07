"""Verify the offline solver receipt and freeze an installation space budget."""
from collections import Counter
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit

from fetch_artifacts_v1 import digest_file

ROOT = Path(__file__).resolve().parent
GIB = 2**30
BASE_PAYLOAD_BYTES = 144262409
LAST_PERSISTENT_FREE_BYTES = 21019754496


def identity(path):
    return {"bytes": path.stat().st_size, "sha256": digest_file(path)}


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def main():
    manifest = read("offline_verified_manifest_v1.json")
    rows = manifest["artifacts"]
    sizes = Counter()
    wheels = {}
    for row in rows:
        path = ROOT / row["local_path"]
        assert identity(path) == {"bytes": row["bytes"], "sha256": row["local_sha256"]}
        sizes[row["group"]] += row["bytes"]
        if path.suffix == ".whl":
            wheels[path.name] = row
    checked = {}
    dry_run = read("pip_offline_dry_run_v1.json")
    assert dry_run["environment"]["python_full_version"] == "3.10.20"
    assert dry_run["environment"]["platform_system"] == "Linux"
    assert dry_run["environment"]["platform_machine"] == "x86_64"
    for pkg in dry_run["install"]:
        rec = pkg["download_info"]
        url = urlsplit(rec["url"])
        assert url.scheme == "file" and not url.netloc
        filename = Path(unquote(url.path)).name
        assert filename not in checked and filename in wheels
        checked[filename] = rec["archive_info"]["hashes"]["sha256"]
        assert checked[filename] == wheels[filename]["local_sha256"]
    assert set(checked) == set(wheels) and len(checked) == 120
    index = read("official_wheel_index_check.json")
    for name, row in index.items():
        assert next(a for a in rows if a["name"] == name)["local_sha256"] == row["local_sha256"]

    wheel_payload = sum(row["payload_bytes"] for row in wheels.values())
    sap_source = next(row["payload_bytes"] for row in rows if row["name"] == "SAP")
    pytorch3d_source = next(row["payload_bytes"] for row in rows if row["name"] == "PyTorch3D")
    transport = sum(sizes.values())
    persistent_base = BASE_PAYLOAD_BYTES + wheel_payload + sap_source
    reserves = dict(persistent_final_wheel_and_filesystem_slack_bytes=GIB,
                    temporary_conda_cache_pip_and_metadata_bytes=GIB//2,
                    temporary_pytorch3d_build_bytes=3*GIB)
    persistent_projection = persistent_base + reserves["persistent_final_wheel_and_filesystem_slack_bytes"]
    temporary_projection = (transport + pytorch3d_source
                            + reserves["temporary_conda_cache_pip_and_metadata_bytes"]
                            + reserves["temporary_pytorch3d_build_bytes"])
    assert persistent_base > 6*GIB
    assert persistent_projection < 9*GIB and temporary_projection < 8*GIB
    assert persistent_projection + temporary_projection < 17*GIB
    receipt = dict(
        status="OFFLINE_CLOSURE_VERIFIED_BUDGET_PENDING_AUTHORIZATION",
        date_client="2026-12-06", authorized_installation=False, uploaded=False,
        prior_plan_sha256="e5816dc7d039a131fd6deec2ebd159c0e14dcf25ec880cd4fd117a8e5679427a",
        target=dict(hostname="shu-common-25721452-notebook-nv0dr7-0",
                    gpu_uuid="GPU-8871928d-7504-c5fe-1c06-8c436f9e56d5",
                    persistent_root="/home/jovyan/pv_scale_sap", temporary_root="/tmp/pv_scale_sap_nv0dr7_v1",
                    conda_abi="linux-64 glibc >=2.31 target", python="3.10.20",
                    PyTorch3D_compile_device="sm_89", CUDA="11.8", max_build_jobs=2),
        artifact_count=len(rows), wheel_count=len(checked), conda_count=25, by_group_bytes=dict(sizes),
        manifests={name: identity(ROOT / name) for name in (
            "offline_verified_manifest_v1.json", "pip_offline_exact.txt", "pip_offline_dry_run_v1.json",
            "requirements.lock", "conda_solve.json", "official_wheel_index_check.json")},
        local_bootstrap_environment_logical_bytes=BASE_PAYLOAD_BYTES,
        last_persistent_free_bytes=LAST_PERSISTENT_FREE_BYTES, transport_artifacts_bytes=transport,
        wheel_payload_bytes=wheel_payload, sap_source_payload_bytes=sap_source,
        pytorch3d_source_payload_bytes=pytorch3d_source, persistent_known_base_bytes=persistent_base,
        reserves_not_measured=reserves, projected_persistent_bytes=persistent_projection,
        projected_temporary_bytes=temporary_projection, projected_combined_bytes=persistent_projection+temporary_projection,
        proposed_GiB_caps=dict(persistent=9, temporary=8, combined=17, persistent_start_min=18,
                              temporary_start_min=12, persistent_stop_floor=8, temporary_stop_floor=4),
        transport_rule="Use individual verified files or resumable batches of individual files; one copy under temporary root.",
        outstanding=["Recheck target containers and mounts immediately before transport and installation.",
                     "Prepare explicitly authorized install request with budget guards and new temporary and persistent roots.",
                     "Measure actual target PyTorch3D build size, import ABI and system shared-library availability; stop at caps."],
        exclusions="No remote entries created or files uploaded; no target install, compiled extension, GPU or demo run.")
    path = ROOT / "PV_SCALE_G1_SAP_offline_budget_freeze_v1.json"
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(receipt, out, indent=2)
        out.write("\n")
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
