"""Replay the original Native score contract for the fixed C/D cases."""

from p0_cpu_contract import HERE, J0, J0_SHA, ROOT, load_module, read_bound, require, sha
import json


def main():
    target = HERE / "PV_MQ_P0_CPU_scoring_replay_v1.json"
    require(not target.exists(), "scoring receipt exists")
    raw = J0.read_bytes()
    require(sha(raw) == J0_SHA, "J0 SHA256 mismatch")
    j0 = json.loads(raw)
    record = j0["scoring/m0_geometry_replay_v1.py"]
    read_bound(record)
    scorer = load_module("pv_mq_frozen_m0_replay", record["path"])
    contract_raw = (J0.parent / "PV_MQ_J0_candidate_contract_v1.json").read_bytes()
    require(sha(contract_raw) == "fff3d094fa69348307bf255d00ecbd7d459384ab003f9768c0e690a3bf288ae4",
            "J0 candidate contract mismatch")
    contract = json.loads(contract_raw)
    sealed = set().union(*(x["BR_HO_overlap"] for x in contract["folds"].values()))
    freeze = ROOT / "outputs/bcsp_oasg_20261124_v1/OASG_paper_main_results_freeze_v1.json"
    freeze_raw = freeze.read_bytes()
    freeze_sha = sha(freeze_raw)
    require(freeze_sha == "b12756d8090f7432420e41f65b733f9e01f4bbd698543c492b074158026f646c",
            "OASG paper freeze SHA256")
    groups = json.loads(freeze_raw)["comparisons"]
    reports = []
    for name in ("C_seed1", "D_seed1", "D_seed2"):
        case = scorer.FIXED[name]
        require(case in contract["folds"][name[0]]["dev_cases"] and case not in sealed,
                "case must be frozen development and outside BR-HO")
        report = scorer.replay(name, groups[name], case)
        reports.append(report)
        print(name, case, report["pair_scalar_error"], flush=True)
    result = dict(status="P0_CPU_HISTORICAL_SCORER_REPLAY_PASS", reports=reports,
                  entry_sha256=sha(__file_path.read_bytes()), frozen_replay_sha256=record["sha256"],
                  freeze_sha256=freeze_sha, replayed_arms=6, new_predictions=0, optimizer_steps=0)
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(result["status"], sha(target.read_bytes()))


if __name__ == "__main__":
    from pathlib import Path
    __file_path = Path(__file__)
    main()
