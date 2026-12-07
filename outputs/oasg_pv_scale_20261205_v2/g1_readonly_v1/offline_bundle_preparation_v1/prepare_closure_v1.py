"""Select target artifacts from frozen resolver output and compute final space inputs."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import sys
import tarfile
import urllib.request
import zipfile

from pip._internal.utils.compatibility_tags import get_supported
from pip._vendor.packaging.utils import canonicalize_name, parse_wheel_filename
from fetch_artifacts_v1 import digest_file

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def save(name, data):
    with (ROOT / name).open("x", encoding="utf-8") as out:
        json.dump(data, out, indent=2)
        out.write("\n")


def python_spec():
    inventory = json.loads((ROOT.parent / "PV_SCALE_G1_SAP_offline_candidate_inventory_v1.json").read_text(encoding="utf-8"))
    direct = {canonicalize_name(row["name"]) for row in inventory["published_artifacts"]}
    lock = (ROOT / "requirements.lock").read_text(encoding="utf-8")
    entries = re.split(r"(?m)(?=^[a-zA-Z0-9][a-zA-Z0-9_.-]*==)", lock)
    target_tags = get_supported(version="310", platforms=[
        *(f"manylinux_2_{minor}_x86_64" for minor in range(31, 4, -1)), "linux_x86_64"],
        impl="cp", abis=["cp310"])
    priority = {tag: i for i, tag in enumerate(target_tags)}

    def spec(entry):
        match = re.match(r"^([\w.-]+)==([^\s;]+)", entry)
        if not match:
            return None
        name, version = match.groups()
        if canonicalize_name(name) in direct:
            return None
        # Direct URL entries can occur between versioned records in the lock.
        body = re.split(r"(?m)^[\w.-]+ @ ", entry)[0]
        hashes = set(re.findall(r"--hash=sha256:([a-f0-9]{64})", body))
        with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=25) as handle:
            files = json.load(handle)["urls"]
        candidates = []
        for fo in files:
            if fo["yanked"] or not fo["filename"].endswith(".whl") or fo["digests"]["sha256"] not in hashes:
                continue
            tags = parse_wheel_filename(fo["filename"])[3]
            rank = min((priority[t] for t in tags if t in priority), default=len(priority))
            if rank < len(priority):
                candidates.append((rank, fo["filename"], fo))
        if not candidates:
            raise ValueError(f"No locked target wheel for {name}=={version}")
        fo = min(candidates)[2]
        return dict(name=name, version=version, filename=fo["filename"], group="wheels", bytes=fo["size"],
                    url=fo["url"], publisher_sha256=fo["digests"]["sha256"])

    with ThreadPoolExecutor(max_workers=12) as pool:
        rows = [item for item in pool.map(spec, entries) if item]
    assert len({row["name"] for row in rows}) == len(rows)
    save("transitive_download_spec.json", rows)


def conda_spec():
    solution = load("conda_solve.json")
    assert solution["success"]
    actions = solution["actions"]
    listed = {row["fn"] for row in actions["LINK"]}
    to_fetch = actions["FETCH"]
    assert listed == {row["fn"] for row in to_fetch}
    rows = []
    for row in to_fetch:
        assert row["subdir"] in ("linux-64", "noarch") and row["sha256"]
        rows.append(dict(name=row["name"], version=row["version"], filename=row["fn"], group="condapkgs",
                         bytes=row["size"], url=row["url"], publisher_sha256=row["sha256"], subdir=row["subdir"]))
    save("conda_download_spec.json", rows)


def verify_closure():
    rows = [row for phase in ("known", "transitive", "conda") for row in load(phase + "_downloads.json")]
    built = list((ROOT / "built_wheels").glob("iopath-0.1.10-*.whl"))
    if len(built) != 1:
        raise ValueError("Missing locally built iopath wheel")
    p = built[0]
    rows.append(dict(name="iopath-built", filename=p.name, group="built_wheels", bytes=p.stat().st_size,
                     local_path=p.relative_to(ROOT).as_posix(), local_sha256=digest_file(p)))
    p = ROOT / "local_tools/micromamba"
    rows.append(dict(name="micromamba-bootstrap", version="2.3.3", filename=p.name,
                     group="local_tools", bytes=p.stat().st_size,
                     local_path=p.relative_to(ROOT).as_posix(), local_sha256=digest_file(p)))
    assert len({row["local_path"] for row in rows}) == len(rows)
    for row in rows:
        path = ROOT / row["local_path"]
        assert path.stat().st_size == row["bytes"] and digest_file(path) == row["local_sha256"]
        if path.suffix == ".whl":
            with zipfile.ZipFile(path) as archive:
                row["payload_bytes"] = sum(item.file_size for item in archive.infolist())
        elif path.suffix == ".gz":
            with tarfile.open(path) as archive:
                row["payload_bytes"] = sum(item.size for item in archive if item.isfile())
    save("offline_verified_manifest_v1.json", dict(status="ARTIFACT_BYTES_VERIFIED", artifacts=rows))
    with (ROOT / "pip_offline_exact.txt").open("x", encoding="ascii", newline="\n") as out:
        for row in rows:
            if not row["filename"].endswith(".whl"):
                continue
            name, version, _, _ = parse_wheel_filename(row["filename"])
            out.write(f'{name}=={version} --hash=sha256:{row["local_sha256"]}\n')


if __name__ == "__main__":
    {"conda": conda_spec, "python": python_spec, "verify": verify_closure}[sys.argv[1]]()
