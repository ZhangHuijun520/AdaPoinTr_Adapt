"""Download and verify the listed offline artifacts. Partial files stay local."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import sys
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent


def digest_file(path):
    with path.open("rb") as handle:
        h = hashlib.sha256()
        for block in iter(lambda: handle.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def get(row):
    target = ROOT / row["group"] / row["filename"]
    target.parent.mkdir(exist_ok=True)
    expected = row.get("publisher_sha256") or row.get("stream_sha256")
    if not target.exists():
        part = target.with_suffix(target.suffix + ".part")
        u = row["url"]
        request = urllib.request.Request(u, headers={"Accept-Encoding": "identity"})
        with urllib.request.urlopen(request, timeout=90) as response, part.open("wb") as out:
            for block in iter(lambda: response.read(2**20), b""):
                out.write(block)
                if out.tell() > row["bytes"]:
                    raise ValueError(f"source byte cap exceeded: {target.name}")
        if part.stat().st_size != row["bytes"] or (expected and digest_file(part) != expected):
            raise ValueError(f"source integrity check failed: {target.name}")
        os.replace(part, target)
    identity = digest_file(target)
    if target.stat().st_size != row["bytes"] or (expected and identity != expected):
        raise ValueError(f"local artifact identity failed: {target.name}")
    print(f"{target.name} {identity}", flush=True)
    return dict(row, local_sha256=identity, local_path=target.relative_to(ROOT).as_posix())


def main():
    phase = sys.argv[1]
    if phase == "known":
        manifest = json.loads((ROOT.parent / "PV_SCALE_G1_SAP_offline_candidate_inventory_v1.json").read_text(encoding="utf-8"))
        rows = []
        for row in manifest["published_artifacts"]:
            src = row["name"] in ("SAP", "PyTorch3D")
            filename = row.get("filename") or (
                row["name"] + "-" + row["url"].split("/")[-1] + ".tar.gz" if src
                else urllib.parse.unquote(row["url"].split("/")[-1])
            )
            rows.append(dict(row, filename=filename, group="sources" if src or filename.endswith(".tar.gz") else "wheels"))
    else:
        rows = json.loads((ROOT / (phase + "_download_spec.json")).read_text(encoding="utf-8"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        records = list(pool.map(get, rows))
    with (ROOT / (phase + "_downloads.json")).open("x", encoding="utf-8") as handle:
        json.dump(records, handle, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
