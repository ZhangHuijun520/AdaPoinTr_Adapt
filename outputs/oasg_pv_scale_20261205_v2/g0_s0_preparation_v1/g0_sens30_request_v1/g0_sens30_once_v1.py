"""One authorized local continuation of G0, with the frozen pilot as read-only input."""
import json
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
J0 = PREP.parent / "j0_readonly_v1"
PILOT = PREP / "g0_pilot5_request_v1"
OLD = PILOT / "G0_pilot5_once_v1"
OUTPUT = HERE / "G0_SENS30_remaining25_once_v1"
REQUEST = HERE / "PV_SCALE_G0_SENS30_remaining25_request_v1.json"
BIND = {
    "entry": Path(__file__).resolve(),
    "pilot_entry": PILOT / "g0_pilot5_once_v1.py",
    "sampler": PREP / "g0_sampling_v1.py",
    "pilot_audit": PILOT / "G0_pilot5_formal_readonly_freeze_v1.json",
    "pilot_request": PILOT / "PV_SCALE_G0_pilot5_request_v1.json",
    "roster": J0 / "PV_SCALE_J0_case_roster_v1.json",
    "j0_receipt": J0 / "PV_SCALE_J0_readonly_receipt_v1.json",
    "j0_assets": J0 / "PV_SCALE_J0_asset_delta_manifest_v1.json",
    "geo_manifest": PREP.parents[1] / "cranial_bcsp_geov1_20261024/real_data_qc_v1/manifest_8192.jsonl",
    "contract_test": HERE / "g0_sens30_contract_v1.py",
    "contract_evidence": HERE / "G0_SENS30_artificial_validation_v1.json",
}

sys.path.insert(0, str(PILOT))
import g0_pilot5_once_v1 as core

LIMITS = dict(core.LIMITS, stage_wall_seconds=1500, output_bytes=80 * 2**20)
VIEWS = ("historical_G8", "R8", "R16", "R32")
SCHEMA = "PV_SCALE_G0_SENS30_REMAINING25_v1"
COUNTS = dict(new_cases=25, reused_cases=5, new_master_rows=819200,
              new_R_views=75, new_G8_scores=25, combined_R_views=90,
              combined_G8_scores=30, HO_reads=0, SAP_calls=0, model_calls=0)


def order(rows):
    return [row["case_id"] for row in rows]


def roster_orders(roster):
    groups = roster["SENS30"]
    all_ids = [case for group in groups for case in group["case_ids"]]
    old_ids = roster["G0_first_five"]
    sealed = {case for group in roster["HO_identity_only"] for case in group["case_ids"]}
    sealed_sources = {group["source_id"] for group in roster["HO_identity_only"]}
    if (len(groups) != 6 or len({g["source_id"] for g in groups}) != 6
            or any(len(g["case_ids"]) != 5 for g in groups)
            or len(set(all_ids)) != 30 or old_ids != all_ids[:5]
            or sealed.intersection(all_ids)
            or sealed_sources.intersection(g["source_id"] for g in groups)
            or any(not case.startswith(g["source_id"].replace(":", "__") + "__")
                   or not case.replace("_", "").isalnum()
                   for g in groups for case in g["case_ids"])):
        raise ValueError("SENS30 roster or HO boundary")
    return old_ids, all_ids[5:]


def verify_pilot(req, old_ids):
    audit = core.load(BIND["pilot_audit"])
    if (audit["status"] != "PASS_G0_PILOT5_FORMAL_READONLY_FREEZE"
            or req["reuse_manifest"] != audit["output_manifest"]
            or order(audit["cases"]) != old_ids
            or len(audit["output_manifest"]) != 27
            or audit["request"] != core.identity(BIND["pilot_request"])):
        raise ValueError("pilot audit or reuse identity mismatch")
    observed = {p.relative_to(OLD).as_posix() for p in OLD.rglob("*") if p.is_file()}
    if observed != set(req["reuse_manifest"]):
        raise ValueError("pilot file inventory mismatch")
    for path, rec in req["reuse_manifest"].items():
        core.check(OLD / path, rec)


def validate_request(req):
    env = dict(python=sys.version.split()[0], exe=sys.executable,
               numpy=core.np.__version__, scipy=core.scipy.__version__,
               pynrrd=core.nrrd.__version__, psutil=core.psutil.__version__)
    if (req["schema"] != SCHEMA or req["environment"] != env
            or req["output"] != str(OUTPUT) or req["limits"] != LIMITS
            or req["counts"] != COUNTS or req["automatic_retry"] is not False
            or set(req["assets"]) != set(BIND)):
        raise ValueError("request boundary or runtime changed")
    for name, path in BIND.items():
        core.check(path, req["assets"][name])
    roster = core.load(BIND["roster"])
    old_ids, new_ids = roster_orders(roster)
    if req["reused_case_ids"] != old_ids or order(req["rows"]) != new_ids:
        raise ValueError("pilot/new case dispatch order mismatch")
    verify_pilot(req, old_ids)
    for row in req["rows"]:
        for role in ("D", "G", "old_point_bank"):
            core.check(row[role]["path"], row["file_identities"][role])
    return roster["SENS30"]


def resource_floor(path):
    if (core.psutil.virtual_memory().available < LIMITS["min_available_ram_bytes"]
            or shutil.disk_usage(path).free < LIMITS["min_disk_bytes"]):
        raise RuntimeError("RAM or free disk below approved floor")


def dispatch(digest, index, case):
    return dict(request_sha256=digest, index=index, case_id=case)


def begin_worker(req, digest, index):
    if not 0 <= index < COUNTS["new_cases"]:
        raise ValueError("worker index outside new cases")
    row = req["rows"][index]
    cell = OUTPUT / row["case_id"]
    if (core.load(OUTPUT / "attempt_started.json") !=
            dict(request_sha256=digest, order=order(req["rows"]))
            or core.load(cell / "dispatch.json") != dispatch(digest, index, row["case_id"])):
        raise ValueError("worker has no matching dispatch")
    with (cell / "worker_started").open("xb"):
        pass
    return row, cell


def result_metrics(root, case):
    result = core.load(root / case / "result.json")
    master = root / case / "R32_master.npz"
    if result["case_id"] != case or set(result["metrics"]) != set(VIEWS):
        raise ValueError("case score table mismatch")
    core.check(master, result["outputs"]["master"])
    with core.np.load(master, allow_pickle=False) as sampled:
        if sampled["is_J"].shape != (32768,) or sampled["is_J"].dtype != bool:
            raise ValueError("invalid sampled partition")
        j = sampled["is_J"]
        norm = sampled["normalized"]
        face_ids = sampled["face_ids"]
    if norm.shape != (32768, 3) or norm.dtype != core.np.float32 or face_ids.shape != (32768,):
        raise ValueError("invalid sampled master")
    metrics = result["metrics"]
    for view, count in zip(VIEWS, (8192, 8192, 16384, 32768)):
        if metrics[view]["rows"] != count:
            raise ValueError("unexpected view row count")
        if view != "historical_G8":
            if core.sha(norm[:count].tobytes()) != result["outputs"]["prefixes"][str(count)]:
                raise ValueError("prefix identity mismatch")
            metrics[view]["sample_support"] = {
                "J_rows": int(j[:count].sum()), "E_rows": int((~j[:count]).sum()),
                "J_unique_sampled_faces": len(core.np.unique(face_ids[:count][j[:count]])),
                "E_unique_sampled_faces": len(core.np.unique(face_ids[:count][~j[:count]])),
            }
    return metrics


def numeric_means(records):
    return {
        key: (numeric_means([row[key] for row in records]) if isinstance(value, dict)
              else [statistics.fmean(row[key][i] for row in records) for i in range(len(value))]
              if isinstance(value, list) else statistics.fmean(row[key] for row in records))
        for key, value in records[0].items()
    }


def aggregate(groups, scores):
    combined_order = [case for group in groups for case in group["case_ids"]]
    if list(scores) != combined_order:
        raise ValueError("combined score order mismatch")
    by_source = {
        group["source_id"]: numeric_means([scores[c] for c in group["case_ids"]])
        for group in groups
    }
    return dict(case_order=combined_order, cases=scores, source_means=by_source,
                source_macro_mean=numeric_means(list(by_source.values())))


def output_size():
    return sum(path.stat().st_size for path in OUTPUT.rglob("*") if path.is_file())


def run_worker(cell, index, digest, start):
    t = time.monotonic()
    with (cell / "worker.log").open("xb") as log:
        proc = subprocess.Popen([sys.executable, "-B", str(BIND["entry"]), "_worker", digest, str(index)],
                                stdout=log, stderr=subprocess.STDOUT)
        peak, error = 0, None
        try:
            while proc.poll() is None:
                try:
                    peak = max(peak, core.psutil.Process(proc.pid).memory_info().rss)
                except core.psutil.NoSuchProcess:
                    break
                now = time.monotonic()
                if (peak > LIMITS["case_rss_bytes"] or now - t > LIMITS["case_wall_seconds"]
                        or now - start > LIMITS["stage_wall_seconds"]
                        or output_size() > LIMITS["output_bytes"]):
                    error = "wall, RSS or output cap exceeded"
                    break
                time.sleep(.1)
        finally:
            killed = proc.poll() is None
            if killed:
                proc.kill()
            proc.wait()
    return dict(case_id=cell.name, exit_code=proc.returncode, killed=killed, limit_error=error,
                wall_seconds=time.monotonic()-t, observed_peak_RSS=peak)


def run(req, digest):
    start = time.monotonic()
    groups = validate_request(req)
    resource_floor(HERE)
    OUTPUT.mkdir()  # Exclusive creation is the attempt boundary.
    resources = []
    verified = 0
    fault = None
    try:
        core.put(OUTPUT / "attempt_started.json", dict(request_sha256=digest, order=order(req["rows"])))
        scores = {case: result_metrics(OLD, case) for case in req["reused_case_ids"]}
        for i, row in enumerate(req["rows"]):
            resource_floor(HERE)
            if time.monotonic()-start >= LIMITS["stage_wall_seconds"]:
                raise RuntimeError("stage wall cap before dispatch")
            case = row["case_id"]
            cell = OUTPUT / case
            cell.mkdir()
            core.put(cell / "dispatch.json", dispatch(digest, i, case))
            result = run_worker(cell, i, digest, start)
            resources.append(result)
            if result["exit_code"] or result["killed"] or result["limit_error"]:
                raise RuntimeError(f"worker stopped at {case}")
            scores[case] = result_metrics(OUTPUT, case)
            verified += 1
        verify_pilot(req, req["reused_case_ids"])
        summary = aggregate(groups, scores)
        summary.update(request_sha256=digest, reused_case_ids=req["reused_case_ids"],
                       new_case_ids=order(req["rows"]), counts=COUNTS,
                       interpretation="Descriptive, six frozen sources; SENS12 and SAP outside this run.")
        summary_text = json.dumps(summary, indent=2, allow_nan=False) + "\n"
        if (time.monotonic()-start >= LIMITS["stage_wall_seconds"]
                or output_size() + len(summary_text.encode()) + 32768 > LIMITS["output_bytes"]):
            raise RuntimeError("final wall or output cap")
        with (OUTPUT / "SENS30_summary.json").open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(summary_text)
    except BaseException as exc:
        fault = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        summary_path = OUTPUT / "SENS30_summary.json"
        core.put(OUTPUT / "completion.json",
                 dict(request_sha256=digest, status="FAILED_STOP" if fault else "COMPLETE",
                      error=fault, cases=resources, verified_new_cases=verified,
                      summary=core.identity(summary_path) if not fault else None,
                      HO_reads=0, SAP_calls=0, model_calls=0, automatic_retry=False,
                      wall_seconds=time.monotonic()-start))


def main(args):
    raw = REQUEST.read_bytes()
    digest = core.sha(raw)
    if len(args) < 2 or args[1] != digest:
        raise ValueError("supply the complete authorized request SHA256")
    req = json.loads(raw)
    if args[0] == "run" and len(args) == 2:
        run(req, digest)
    elif args[0] == "_worker" and len(args) == 3:
        row, cell = begin_worker(req, digest, int(args[2]))
        core.run_case(row, cell)
    else:
        raise ValueError("invalid mode")


if __name__ == "__main__":
    main(sys.argv[1:])
