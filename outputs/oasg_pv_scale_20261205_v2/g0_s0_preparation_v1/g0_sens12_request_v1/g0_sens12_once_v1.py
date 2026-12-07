"""SENS12, one bounded CPU reading of frozen R8/R16/R32 points."""
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
PILOT = PREP / "g0_pilot5_request_v1"
SENS30 = PREP / "g0_sens30_request_v1"
OUTPUT = HERE / "G0_SENS12_once_v1"
REQUEST = HERE / "PV_SCALE_G0_SENS12_request_v1.json"
NATIVE = PREP.parents[1] / "oasg_pv_metric_20261205_v2/sens_bridge_j0_v1/native_s23_v1"
sys.path[:0] = [str(PILOT), str(NATIVE)]
import g0_pilot5_once_v1 as core
import native_s23_v1 as geom

np = core.np
LIMITS = dict(core.LIMITS, stage_wall_seconds=1800, case_wall_seconds=150, output_bytes=16*2**20)
COUNTS = dict(cases=12, sources=6, views=36, forward_combinations=108,
              reverse_unique_rows_per_reference=393216, HO_reads=0, SAP_calls=0,
              model_calls=0, generated_point_clouds=0)
BIND = dict(entry=Path(__file__).resolve(), pilot_core=PILOT/"g0_pilot5_once_v1.py",
            sampler=PREP/"g0_sampling_v1.py", geometry=NATIVE/"native_s23_v1.py",
            roster=PREP.parent/"j0_readonly_v1/PV_SCALE_J0_case_roster_v1.json",
            pilot_request=PILOT/"PV_SCALE_G0_pilot5_request_v1.json",
            sens30_request=SENS30/"PV_SCALE_G0_SENS30_remaining25_request_v1.json",
            freeze=SENS30/"G0_SENS30_formal_readonly_freeze_v1.json",
            test=HERE/"prepare_sens12_v1.py", evidence=HERE/"G0_SENS12_artificial_validation_v1.json")
LEVELS = (1, 2, 4)
SIZES = dict(R8=8192, R16=16384, R32=32768)
PAIRS = (("R16", "R8"), ("R32", "R16"), ("R32", "R8"))


def ordered_cases(roster):
    groups = roster["SENS30"]
    if len(groups) != 6 or len({g["source_id"] for g in groups}) != 6:
        raise ValueError("unexpected source cohort")
    expected = [(g["case_ids"][k], g["source_id"]) for i, g in enumerate(groups)
                for k in (i % 5, (i+2) % 5)]
    sealed = {x for g in roster["HO_identity_only"] for x in g["case_ids"]}
    if ([c for c, _ in expected] != roster["SENS12"] or len(set(expected)) != 12
            or any(cid in sealed or not cid.replace("_", "").isalnum() for cid, _ in expected)):
        raise ValueError("SENS12 roster or HO conflict")
    return expected


def order(req):
    return [row["case_id"] for row in req["rows"]]


def environment():
    return dict(python=sys.version.split()[0], exe=sys.executable, numpy=np.__version__,
                scipy=core.scipy.__version__, pynrrd=core.nrrd.__version__, psutil=core.psutil.__version__)


def validate(req):
    if (req["schema"] != "PV_SCALE_G0_SENS12_v1" or req["environment"] != environment()
            or req["output"] != str(OUTPUT) or req["limits"] != LIMITS or req["counts"] != COUNTS
            or req["automatic_retry"] is not False or set(req["assets"]) != set(BIND)):
        raise ValueError("request boundary changed")
    for k, path in BIND.items():
        core.check(path, req["assets"][k])
    if [(r["case_id"],r["source_id"]) for r in req["rows"]] != ordered_cases(core.load(BIND["roster"])):
        raise ValueError("request cohort mismatch")
    for row in req["rows"]:
        for role in ("D","G"):
            core.check(row[role]["path"],row["file_identities"][role])
        for key in ("master","base_result"):
            core.check(row[key]["path"],row[key])


def floor(path):
    ram=core.psutil.virtual_memory().available
    disk=shutil.disk_usage(path).free
    if ram<LIMITS["min_available_ram_bytes"] or disk<LIMITS["min_disk_bytes"]:
        raise RuntimeError("RAM or disk below frozen floor")
    return dict(available_ram_bytes=ram, free_disk_bytes=disk)


def reference(D,G,grid):
    if not D.any() or np.any(D&G):
        raise ValueError("invalid D/G mask pairing")
    A=np.array(grid["axes"],float)
    faces=core.sampling.exposure(G,A,np.array(grid["origin"],float))
    neighbors=faces.voxel.copy()
    neighbors[np.arange(len(neighbors)),faces.axis]+=faces.side
    valid=np.all((neighbors>=0)&(neighbors<np.array(D.shape)),axis=1)
    j=np.zeros(len(neighbors),bool)
    j[valid]=D[tuple(neighbors[valid].T)]
    if not j.any() or j.all():
        raise ValueError("both partition reference areas required")
    return geom.Surface(dict(a_centers=faces.centers,a_weights=faces.area,a_is_j=j,a_axes=faces.axis,affine=A))


def vector_id(values):
    raw=np.asarray(values,dtype="<f8").tobytes()
    return dict(rows=len(values),sha256=core.sha(raw))


def check_baseline(record, base):
    for part in ("E","J"):
        a1=record["forward"]["1"][part]
        previous=base["forward"][part]
        if (abs(a1["p95_mm"]-previous["p95_mm"])>1e-8
                or abs(a1["area_mm2"]-previous["area_mm2"])>1e-7
                or any(abs(a1["coverage"][k]["value"]-v)>1e-10 for k,v in previous["coverage"].items())):
            raise ValueError("A1 historical replay mismatch")
    a4=record["reverse"]["A2"]
    if abs(a4["p95_mm"]-base["reverse_A2_p95_mm"])>1e-8 or abs(a4["far20"]-base["reverse_far20"])>1e-10:
        raise ValueError("A4 historical reverse replay mismatch")


def evaluate(surface, points, baseline=None):
    # One R32 reverse evaluation, with exact prefix reuse for the smaller views.
    stage={}
    t=time.monotonic()
    trees={k:geom.cKDTree(surface.subdivision(k)[0]) for k in LEVELS}
    discrete={k:geom.nearest(tree,points) for k,tree in trees.items()}
    rev, peak=surface.continuous(points)
    ids=np.unique(np.r_[np.linspace(0,len(points)-1,32,dtype=int),
                       [np.argmax(d-rev) for d in discrete.values()]])
    error=float(np.max(abs(surface.brute_rectangles(points[ids])-rev[ids])))
    if error>geom.ATOL:
        raise ValueError("continuous reverse oracle mismatch")
    for k,d in discrete.items():
        slack=geom.ATOL+geom.RTOL*np.maximum(d,rev)
        if np.any((rev>d+slack)|(d>rev+surface.radii.max()/k+slack)):
            raise ValueError("discrete reverse fill-radius violation")
    stage["reverse_seconds"]=time.monotonic()-t
    t=time.monotonic()
    prediction_trees={key:geom.cKDTree(points[:n]) for key,n in SIZES.items()}
    result={key:dict(forward={},reverse={},forward_vectors={},reverse_vectors={},threshold_ties={}) for key in SIZES}
    for k in LEVELS:
        prev=None
        for key, tree in prediction_trees.items():
            stats,d,ties=geom.forward(surface,tree,k)
            if prev is not None and np.any(d>prev+1e-12):
                raise ValueError("nested forward distances increased")
            result[key]["forward"][str(k)]=stats
            result[key]["forward_vectors"][f"A{k*k}"]=vector_id(d)
            result[key]["threshold_ties"][f"A{k*k}"]=ties
            prev=d
    stage["forward_seconds"]=time.monotonic()-t
    for key,n in SIZES.items():
        rec=result[key]
        for label, d in (("A1",discrete[1]),("A2",discrete[2]),("A2_16",discrete[4]),("continuous",rev)):
            d=d[:n]
            rec["reverse"][label]=dict(p95_mm=core.p95(d),far20=float(np.mean(d>20)))
            rec["reverse_vectors"][label]=vector_id(d)
        if baseline is not None:
            check_baseline(rec,baseline[key])
    pairs={}
    for high,low in PAIRS:
        pair=geom.pair(result[high],result[low])
        pair["reverse_p95_A_minus_B_mm"]["A1"]=result[high]["reverse"]["A1"]["p95_mm"]-result[low]["reverse"]["A1"]["p95_mm"]
        pairs[f"{high}_minus_{low}"]=pair
    return dict(views=result,paired=pairs,face_rows=len(surface.centers),timings=stage,
                oracle_rows=ids.tolist(),oracle_max_abs_mm=error,max_reverse_candidates=peak,
                reverse_reference_keys=dict(A1="A1",A2="A4",A2_16="A16"))


def score(row,cell):
    t=time.monotonic()
    D,dgrid=core.mask_from_asset(row,"D")
    G,ggrid=core.mask_from_asset(row,"G")
    if dgrid!=ggrid:
        raise ValueError("D/G grid mismatch")
    surface=reference(D,G,ggrid)
    del D,G
    if len(surface.centers)!=row["face_rows"]:
        raise ValueError("frozen reference face count mismatch")
    for key in ("master","base_result"):
        core.check(row[key]["path"],row[key])
    prior=core.load(row["base_result"]["path"])
    if prior["case_id"]!=row["case_id"] or prior["outputs"]["prefixes"]!=row["prefixes"]:
        raise ValueError("baseline provenance mismatch")
    with np.load(row["master"]["path"],allow_pickle=False) as archive:
        coords=archive["normalized"]
    if (coords.shape!=(32768,3) or coords.dtype!=np.float32 or not np.isfinite(coords).all()
            or any(core.sha(coords[:n].tobytes())!=row["prefixes"][str(n)] for n in SIZES.values())):
        raise ValueError("frozen prediction row mismatch")
    norm=row["normalization"]
    points=coords.astype(float)*norm["scale"]+np.asarray(norm["center"])
    result=evaluate(surface,points,prior["metrics"])
    result.update(case_id=row["case_id"],source_id=row["source_id"],prefixes=row["prefixes"],
                  wall_seconds=time.monotonic()-t)
    core.put(cell/"result.json",result)


def dispatch(digest,index,case):
    return dict(request_sha256=digest,index=index,case_id=case)


def worker(req,digest,index):
    if not 0<=index<COUNTS["cases"]:
        raise ValueError("index outside authorized set")
    row=req["rows"][index]
    cell=OUTPUT/row["case_id"]
    if (core.load(OUTPUT/"attempt_started.json")!=dict(request_sha256=digest,order=order(req))
            or core.load(cell/"dispatch.json")!=dispatch(digest,index,row["case_id"])):
        raise ValueError("worker lacks matching dispatch")
    with (cell/"worker_started").open("xb"):
        pass
    score(row,cell)


def outcome(scores):
    by_source={}
    for rec in scores:
        by_source.setdefault(rec["source_id"],[]).append(rec)
    if len(by_source)!=6 or any(len(items)!=2 for items in by_source.values()):
        raise ValueError("incomplete two-case source groups")
    def paired(source_rows,key,part,component):
        values=[r["paired"][key]["forward"][part] for r in source_rows]
        if component!="p95":
            values=[v["coverage"][component] for v in values]
        pool=lambda field:[float(np.mean([v[field][i] for v in values])) for i in range(len(values[0][field]))]
        return dict(delta_by_A1_A4_A16=pool("A_minus_B_k124"),continuous_bound=pool("bound"))
    def source_summary(rows):
        return {key:dict(
            forward={part:{metric:paired(rows,key,part,metric) for metric in ("p95",*map(str,geom.TAUS))}
                     for part in ("E","J")},
            reverse_p95_delta_mm={ref:float(np.mean([r["paired"][key]["reverse_p95_A_minus_B_mm"][ref] for r in rows]))
                                  for ref in ("A1","A2","A2_16","continuous")})
            for key in rows[0]["paired"]}
    return dict(source={key:source_summary(rows) for key,rows in by_source.items()},
                source_macro=source_summary(scores),
                macro_weighting="Equal weights for six sources, exactly two cases per source.",
                note="Forward bounds are geometric enclosures, not statistical intervals.")


def run(req,digest):
    started=time.monotonic()
    validate(req)
    startup=floor(HERE)
    OUTPUT.mkdir()
    resources=[]
    scores=[]
    fault=None
    try:
        core.put(OUTPUT/"attempt_started.json",dict(request_sha256=digest,order=order(req)))
        for index,row in enumerate(req["rows"]):
            headroom=floor(HERE)
            if time.monotonic()-started>=LIMITS["stage_wall_seconds"]:
                raise RuntimeError("stage wall limit before dispatch")
            cell=OUTPUT/row["case_id"]
            cell.mkdir()
            core.put(cell/"dispatch.json",dispatch(digest,index,row["case_id"]))
            t=time.monotonic()
            peak=0
            error=None
            with (cell/"worker.log").open("xb") as log:
                proc=subprocess.Popen([sys.executable,"-B",str(BIND["entry"]),"_worker",digest,str(index)],
                                      stdout=log,stderr=subprocess.STDOUT)
                try:
                    while proc.poll() is None:
                        try:
                            peak=max(peak,core.psutil.Process(proc.pid).memory_info().rss)
                        except core.psutil.NoSuchProcess:
                            break
                        now=time.monotonic()
                        if (peak>LIMITS["case_rss_bytes"] or now-t>LIMITS["case_wall_seconds"]
                                or now-started>LIMITS["stage_wall_seconds"]):
                            error="wall or RSS cap"
                            break
                        time.sleep(.1)
                finally:
                    killed=proc.poll() is None
                    if killed:
                        proc.kill()
                    proc.wait()
            resources.append(dict(case_id=row["case_id"],wall_seconds=time.monotonic()-t,peak_worker_RSS=peak,
                                  killed=killed,exit_code=proc.returncode,guard=error,**headroom))
            if killed or error or proc.returncode:
                raise RuntimeError(f"worker stopped at {row['case_id']}")
            result=core.load(cell/"result.json")
            if result["case_id"]!=row["case_id"] or set(result["views"])!=set(SIZES):
                raise ValueError("invalid worker receipt")
            scores.append(result)
            resources[-1]["result"]=core.identity(cell/"result.json")
        summary=outcome(scores)
        if time.monotonic()-started>LIMITS["stage_wall_seconds"]:
            raise RuntimeError("stage wall cap before summary")
        if sum(p.stat().st_size for p in OUTPUT.rglob("*") if p.is_file())+2**20>LIMITS["output_bytes"]:
            raise RuntimeError("output cap")
        core.put(OUTPUT/"SENS12_summary.json",dict(request_sha256=digest,case_order=order(req),**summary))
    except BaseException as exc:
        fault=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        summary=OUTPUT/"SENS12_summary.json"
        core.put(OUTPUT/"completion.json",dict(
            status="FAILED_STOP" if fault else "COMPLETE",error=fault,completed=len(scores),
            request_sha256=digest,summary=None if fault else core.identity(summary),resources=resources,
            wall_seconds=time.monotonic()-started,startup=startup,HO_reads=0,SAP_calls=0,model_calls=0,
            generated_point_clouds=0,automatic_retry=False))


def main(args):
    raw=REQUEST.read_bytes()
    digest=core.sha(raw)
    if len(args)<2 or digest!=args[1]:
        raise ValueError("complete authorized SHA256 required")
    req=core.json.loads(raw)
    if args[0]=="run" and len(args)==2:
        run(req,digest)
    elif args[0]=="_worker" and len(args)==3:
        worker(req,digest,int(args[2]))
    else:
        raise ValueError("invalid mode")


if __name__=="__main__":
    main(sys.argv[1:])
