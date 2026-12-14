"""Read-only A3-R cost audit and conservative projection of the frozen paired design."""
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path

import freeze_a3r_construct_v2 as frozen
import run_a3r_construct_once_v2 as common
import run_a3r_cost_calibration_once_v2 as cost
from freeze_p0b_request import remote


HERE = Path(__file__).resolve().parent
TRANSPORT = HERE / "cost_calibration_transport_1l68oj_v2"
MIB = 1 << 20


def canonical(value):
    raw = json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


def quantile(values, fraction):
    values = sorted(values)
    index = (len(values)-1)*fraction
    lo = math.floor(index)
    return values[lo] + (values[math.ceil(index)]-values[lo])*(index-lo)


def metrics(rows):
    out = dict(measured=len(rows))
    for key in ("wall_ms","event_ms"):
        values = [row[key] for row in rows if row[key] is not None]
        out[key] = dict(p50=quantile(values,.5),p95=quantile(values,.95),maximum=max(values)) if values else None
    out["memory"] = {key:max(row[key] for row in rows) for key in (
        "peak_allocated","peak_reserved","added_allocated","added_reserved")}
    out["minimum_device_free_endpoint"] = min(row[k] for row in rows for k in ("device_free_before","device_free_after"))
    return out


def remote_batch(output, names):
    return remote(f"""import hashlib,json,os,stat
from pathlib import Path
p=Path({output!r}); files={{}}; data={{}}
for n in {names!r}:
 f=p/n; s=f.lstat()
 assert f.resolve()==f and stat.S_ISREG(s.st_mode) and s.st_uid==1000 and s.st_size<=1048576
 with os.fdopen(os.open(f,os.O_NOFOLLOW|os.O_RDONLY),'rb') as r:
  a=os.fstat(r.fileno()); b=r.read(); c=os.fstat(r.fileno())
 assert len(b)==s.st_size and (a.st_ino,a.st_size,a.st_mtime_ns)==(c.st_ino,c.st_size,c.st_mtime_ns)==(s.st_ino,s.st_size,s.st_mtime_ns)
 files[n]=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
 if n.endswith(('_attempt.json','_result.json')) or n in ('attempt.json','completion.json'):
  v=json.loads(b)
  if n=='completion.json':
   v['unit_sha256']=[hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest() for x in v.pop('units')]
  data[n]=v
 elif n.endswith('.stdout'):
  data[n]=[json.loads(x.partition('=')[2]) for x in b.decode().splitlines() if x.startswith('A3R_COST_WORKER_ENV=')]
 elif n.endswith('.stderr'):
  data[n]=dict(traceback=b'Traceback (most recent call last)' in b)
print('P0B '+json.dumps(dict(files=files,data=data)))
""")


def expected_state(q, fold, arm):
    c=q["construction"]
    if arm in ("M8","T8"):
        return c["mt"]["folds"][fold]["checkpoints"][arm]["state_sha256"]
    if arm=="Ada8-DN":
        return c["ada"]["checkpoints"][fold]["model_state_sha256"]
    return {k:c["s8"]["expected"][fold][k] for k in ("parameters","buffers","grid")}


def validate_unit(q, index, job, unit,total_mem):
    phase,fold,arm=job
    assert tuple(unit[k] for k in ("phase","fold","arm"))==job
    counts=dict(forward=9, post_fps=9 if arm=="S8" else 0, backward=0, optimizer_step=0)
    assert all(unit[k]==v for k,v in counts.items())
    assert unit["state_before"]==unit["state_after"]==expected_state(q,fold,arm)
    assert unit["rng_preserved"] is True and 0<unit["host_rss_bytes"]<=q["limits"]["ram_bytes"]
    assert 0<unit["setup_seconds"]<unit["total_seconds"]<=q["limits"]["unit_seconds"]
    calls=[(case,repeat) for case in cost.CASES for repeat in range(3)]
    assert [(row["case"],row["repeat"]) for row in unit["rows"]]==calls
    for row,(_,repeat) in zip(unit["rows"],calls):
        assert row["warmup"] is (repeat==0) and 0<row["wall_ms"]<1e6
        if phase=="NET-HOT":
            assert 0<row["event_ms"]<1e6
        else:
            assert row["event_ms"] is None
        assert row["output_shapes"]==[[1,128 if arm=="S8" else 256,3],[1,8192,3]]
        assert 0<=row["allocated"]<=row["reserved"] and 0<=row["peak_allocated"]<=row["peak_reserved"]<=total_mem*.9
        for key in ("allocated","reserved"):
            assert row["added_"+key]==row["peak_"+key]-row[key] and row["added_"+key]>=0
        assert all(max(2<<30,(total_mem+9)//10)<=row[key]<=total_mem for key in ("device_free_before","device_free_after"))
    return counts


def project(request,matrix,units,elapsed,resource):
    by_job={(u["phase"],u["fold"],u["arm"]):u for u in units}
    phase_cost={}
    assert matrix["total_forward"]==7680 and matrix["forward_counts"]=={"NET-HOT":5760,"E2E-WARM":1920}
    costs=request["budget_assessment"]
    assert costs["gpu_phase_cap_seconds"]==matrix["gpu_seconds_cap"]==9000
    factor=costs["conservative_allowance_factor"]
    # Overhead excluded from timed rows remains in the projection. Charge all extra
    # parent wall time to each phase rather than assuming equal phase shares.
    parent_overhead=max(0.,elapsed-sum(u["total_seconds"] for u in units))
    for phase in cost.PHASES:
        rows=[x for x in matrix["scope"] if x["path"]==phase]
        assert len(rows)==48 and len({(x["fold"],x["session"],x["arm"],x["case_id"]) for x in rows})==48
        assert sum(x["warmup"]+x["measured"] for x in rows)==matrix["forward_counts"][phase]
        duration=0.
        for row in rows:
            unit=by_job[phase,row["fold"],row["arm"]]
            values=[x for x in unit["rows"] if x["case"]==row["case_id"]]
            warm, measured=max(x["wall_ms"] for x in values if x["warmup"]),max(x["wall_ms"] for x in values if not x["warmup"])
            duration+=(max(warm,measured)*row["warmup"]+measured*row["measured"])/1000
        repeats=Counter((x["fold"],x["session"],x["arm"]) for x in rows)
        assert set(repeats.values())=={3} and len(repeats)==16
        setup,residual=0.,0.
        for fold,_,arm in repeats:
            unit=by_job[phase,fold,arm]
            setup+=unit["setup_seconds"]
            residual+=max(0.,unit["total_seconds"]-unit["setup_seconds"]-sum(x["wall_ms"] for x in unit["rows"])/1000)
        phase_cost[phase]=dict(forward=matrix["forward_counts"][phase],timed_path_seconds=duration,
                               setup_seconds=setup,unit_residual_seconds=residual,
                               parent_overhead_seconds_charged=parent_overhead,
                               budget_seconds=factor*(duration+setup+residual+parent_overhead))
    spent=costs["construct_elapsed_seconds"]+costs["failed_v1_dispatch_elapsed_ceiling_seconds"]+elapsed
    net=phase_cost["NET-HOT"]["budget_seconds"]
    combined=net+phase_cost["E2E-WARM"]["budget_seconds"]
    left=matrix["gpu_seconds_cap"]-spent
    return dict(phases=phase_cost,allowance_factor=factor,construction_and_calibration_seconds_charged=spent,
                budget_seconds=matrix["gpu_seconds_cap"],remaining_before_matrix_seconds=left,
                complete_net_fits=net<=left,complete_net_plus_e2e_fits=combined<=left,
                combined_projection_seconds=combined,remaining_after_both_seconds=left-combined,
                current_resource_snapshot=resource,net_first=True,
                e2e_requires_full_paired_block_after_rechecking_net_actual_and_remaining_window=True,
                scope="Cost estimate from one calibration session, not a continuous GPU reservation or formal benchmark.")


def audit():
    request=HERE/cost.REQUEST
    q=frozen.read(request); digest=common.sha(request)
    assert digest=="86b03486b4e7517505beba0d098b817e84bca3d0da648c16f7fcb33f48f7c64e"
    previous=TRANSPORT/"cost_completion_readback_v2.json"
    readback=frozen.read(previous)
    launch=TRANSPORT/"cost_launch_receipt_v2.json"
    client=TRANSPORT/"cost_client_outcome_v2.json"
    assert frozen.read(client)["client_exit"]==readback["client_exit"]==0
    assert frozen.read(client)["request_sha256"]==frozen.read(launch)["request_sha256"]==digest
    matrix_path=HERE/"A3R_inference_matrix_v1.json"
    assert common.sha(matrix_path)==q["provenance"]["original_inference_matrix"]["sha256"]
    assert common.sha(HERE/"run_a3r_cost_calibration_once_v2.py")==q["entry"]["sha256"]
    base=q["output"]
    inventory=remote(f"""import json,os,socket,stat
from pathlib import Path
p=Path({base!r})
assert p.resolve()==p and p.is_dir() and p.stat().st_dev=={q['mount_dev']} and socket.gethostname()=={q['host']!r}
print('P0B '+json.dumps({{str(x.relative_to(p)):stat.S_IFMT(x.lstat().st_mode) for x in sorted(p.rglob('*'))}}))
""")
    common_files=remote_batch(base,["attempt.json","completion.json"])
    files=common_files["files"]
    attempt=common_files["data"]["attempt.json"]; completion=common_files["data"]["completion.json"]
    for name,row in files.items():
        assert all(row[k]==readback["observed"][name][k] for k in ("bytes","sha256"))
    assert attempt==dict(request_sha256=digest,automatic_retry=False,child_cublas_workspace_config=":4096:8")
    assert completion["status"]=="COMPLETE_PENDING_READONLY_AUDIT" and completion["request_sha256"]==digest
    assert 0<completion["elapsed_seconds"]<=q["limits"]["wall_seconds"] and len(completion["unit_sha256"])==16
    totals=Counter(); units=[]; all_rows=defaultdict(list); directories=set()
    launch_gpu=frozen.read(launch)["site"]["gpu"]
    assert launch_gpu[:3]==q["gpu"]
    total_mem=int(launch_gpu[4])*MIB
    for index,job in enumerate(cost.JOBS):
        tag=f"{index:02d}"; scratch=tag+"_scratch"; directories.add(scratch)
        caches=sorted(n for n in inventory if n.startswith(scratch+"/"))
        assert not caches or (job[-1]=="Ada8-DN" and caches==[scratch+"/fontlist-v390.json"])
        names=[tag+s for s in ("_attempt.json","_result.json",".stdout",".stderr")]+caches
        batch=remote_batch(base,names); files.update(batch["files"])
        checked=batch["data"]
        assert checked[tag+"_attempt.json"]==dict(job=list(job))
        assert checked[tag+".stdout"]==[dict(index=index,CUBLAS_WORKSPACE_CONFIG=":4096:8")]
        assert checked[tag+".stderr"]["traceback"] is False
        row=checked[tag+"_result.json"]
        assert canonical(row)==completion["unit_sha256"][index]
        totals.update(validate_unit(q,index,job,row,total_mem))
        units.append(row)
        for sample in row["rows"]:
            if not sample["warmup"]:
                for fold in (job[1],"pooled_folds"):
                    all_rows[(job[0],fold,job[2])].append(sample)
    assert len(files)==70 and set(files)|directories==set(inventory) and all(inventory[n]==32768 for n in files)
    assert all(inventory[n]==16384 for n in directories)
    assert dict(totals)==q["counts"]==completion["counts"]==cost.COUNTS
    assert sum(len(x["rows"]) for x in units)==144 and sum(sum(not v["warmup"] for v in x["rows"]) for x in units)==96
    resource=remote(f"""import json,shutil,socket,subprocess
from pathlib import Path
p=Path('/home/jovyan')
def smi(x):
 return subprocess.check_output(['/usr/bin/nvidia-smi','--query-'+x,'--format=csv,noheader,nounits'],text=True,timeout=8).strip()
c=Path('/sys/fs/cgroup/memory')
ram=int((c/'memory.limit_in_bytes').read_text())-int((c/'memory.usage_in_bytes').read_text())
print('P0B '+json.dumps(dict(host=socket.gethostname(),gpu=smi('gpu=uuid,compute_cap,driver_version,memory.free,memory.total').split(', '),
 compute_apps=smi('compute-apps=pid'),free_bytes=shutil.disk_usage(p).free,ram_bytes=ram,device=p.stat().st_dev)))
""")
    assert (resource["host"],resource["device"],resource["gpu"][:3])==(q["host"],q["mount_dev"],q["gpu"])
    statistics={"/".join(key):metrics(rows) for key,rows in all_rows.items()}
    budget=project(q,frozen.read(matrix_path),units,completion["elapsed_seconds"],resource)
    return dict(status="PASS",request_sha256=digest,completion_sha256=files["completion.json"]["sha256"],
                readback_sha256=common.sha(previous),inventory=files,directories=sorted(directories),
                counts=dict(totals),warmups=48,measured=96,worker_environment_records=16,
                units=units,statistics=statistics,budget=budget,
                evidence_limits=dict(rng="Worker-checked preservation Boolean; raw RNG states were not serialized.",
                    state="Audited effective parameter/buffer/grid digest comparisons; no model replay.",
                    memory="Allocator absolute and incremental peaks, and device-free endpoints. No continuous device-wide sampled peak.",
                    timing="Linear within-group quantiles from two measured calls per case. Cost calibration, not confirmatory resource statistics."))


if __name__=="__main__":
    record=audit()
    path=TRANSPORT/"A3R_cost_formal_readonly_audit_v2.json"
    common.write(path,record)
    print(json.dumps(dict(sha256=common.sha(path),files=len(record["inventory"]),counts=record["counts"],
                          budget=record["budget"],pooled={k:v for k,v in record["statistics"].items() if "/pooled_folds/" in k})))
