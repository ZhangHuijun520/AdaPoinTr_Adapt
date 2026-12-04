"""Hash-bound retiming of the five frozen P1-NET cases after exact query reuse."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import time

import numpy as np
import psutil


DEFECTS=("bilateral","frontoorbital","parietotemporal","random_1","random_2")


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def rec(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(2**20),b""):h.update(b)
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())


def checked(r,hash_bytes=True):
    p=Path(r["path"])
    need(p.is_absolute() and p.resolve(strict=True)==p and p.is_file() and
         p.stat().st_size==r["bytes"],"exact input "+p.name)
    if hash_bytes:
        need(rec(p)==r,"frozen bytes "+p.name)
    return p


def save(p,data):
    with p.open("x",encoding="utf8",newline="\n") as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write("\n")
    return rec(p)


def independent(q):
    """Rebuild full geometry from the same reference contract using separate calculations."""
    from scipy.spatial import cKDTree
    import skimage.measure

    m=runpy.run_path(str(checked(q["worker"])))
    job=q["evaluate"]
    met=m["module"](job["metric"],"net_reference_audit")
    pilot=m["module"](job["pilot"],"net_reader_audit")
    read=pilot.raw_reader(job["reader"])
    allowed=[j["path"] for j in (job["target"],job["frozen_deletion"],q["visible_job"]["visible"],
                                q["visible_job"]["scores"],q["result"])]
    allowed += [job["raw"][k]["path"] for k in ("defective","implant")]
    m["guard"](allowed,Path(q["output"]))
    result=json.loads(checked(q["result"]).read_bytes())
    world,f=m["npz"](q["visible_job"]["visible"],("world","F"))
    t,l,ts,ls=m["npz"](q["visible_job"]["scores"],("GD_T","GD_L","controls_T","controls_L"))
    k=q["visible_job"]["k"]
    pairs={"GD-NET":(t[:k],l[:k]),"B2-NET":(ts[2,:k],ls[2,:k]),"No-support-NET":(ts[12,:k],ls[12,:k])}
    old=m["npz"](job["frozen_deletion"],("deletion_A1_count","deletion_is_J","deletion_area",
                                        "deletion_F","deletion_retained"))
    g,=m["npz"](job["target"],("implant",))
    need(g.shape==(8192,3) and m["sha"](g.tobytes())==job["target_array_sha256"],"independent ordered G")
    gt=g.astype(np.float64)*job["world_frame"]["scale"]+job["world_frame"]["center"]
    d,a,o=read(checked(job["raw"]["defective"]))
    g,ga,go=read(checked(job["raw"]["implant"]))
    need(np.array_equal(a,ga) and np.array_equal(o,go) and
         m["sha"](np.column_stack((a,o)).tobytes())==job["raw"]["affine_sha256"],"independent physical frame")
    ref=met.surface_references(g,d,a,o)
    del g,d
    a1,w,j=(ref[k] for k in ("a_centers","a_weights","a_is_j"))
    a2=met.a2_reference(ref)[0]
    need(len(a1)==int(old[0]) and np.array_equal(np.unpackbits(old[1],count=len(a1)).astype(bool),j)
         and np.array_equal(old[2],w),"independent historical face identity")
    def tree(x):
        return cKDTree(x[::-1],balanced_tree=False)
    radius=np.array([.5,1.,2.,3.])
    def masks(dist):
        return dist[None,:]<=radius[:,None]
    def distance(t,x):
        return t.query(x,workers=1)[0]
    risk=distance(tree(a2),world)
    gt_tree=tree(gt)
    d_f=distance(tree(world[f]),a1)
    native=distance(tree(world[:8192]),a1)
    start=masks(d_f)
    need(np.array_equal(start,np.unpackbits(old[3],axis=1,count=len(a1)).astype(bool)),"old F bitmap")
    def compare(x,y,atol=1e-9):
        if x is None or y is None:
            need(x is y,"NA identity")
        else:
            np.testing.assert_allclose(x,y,rtol=1e-12,atol=atol)
    sets=dict(N=np.arange(8192),S=np.arange(8192,16384),F=f)
    dropped={}
    for name,(t,l) in pairs.items():
        kept=np.asarray(sorted(set(f)-set(t)),dtype=np.int64)
        sets[name]=np.asarray(sorted(set(kept)|set(l)),dtype=np.int64)
        need(len(kept)==8192-k and len(sets[name])==8192,"independent swap IDs")
        dropped[name]=masks(distance(tree(world[kept]),a1))
        if name=="GD-NET":
            need(np.array_equal(dropped[name],np.unpackbits(old[4],axis=1,count=len(a1)).astype(bool)),
                 "old GD deletion bitmap")
    for name,ids in sets.items():
        p=world[ids]
        tr=tree(p)
        if name=="F":
            forward=d_f
        elif name=="N":
            forward=native
        else:
            forward=distance(tr,a1)
        back=np.sort(risk[ids])
        got=result["arms"][name]
        p2g,g2p=distance(gt_tree,p).mean(),distance(tr,gt).mean()
        compare([got["CD_P_to_G_mm"],got["CD_G_to_P_mm"],got["CD_L1_mm"]],
                [p2g,g2p,(p2g+g2p)/2])
        for per in (50,90,95,99):
            compare(got["A2_rank_quantiles_mm"][str(per)],back[(per*8192+99)//100-1])
        compare(got["A2_far20_fraction"],(back>20).mean())
        final=masks(forward)
        for region,sel in (("E",~j),("J",j)):
            x,area=forward[sel],w[sel]
            order=np.argsort(x,kind="stable")
            cdf=np.cumsum(area[order])
            p95=x[order[np.searchsorted(cdf,.95*cdf[-1])]]
            compare(got["regions"]["A1"][region]["p95_mm"],p95)
            for i,t in enumerate(radius):
                v=final[i,sel]
                frac=lambda b:float(area[b].sum()/area.sum())
                compare(got["A1_coverage_pct"][region][f"{t:g}"],100*frac(v))
                if name in pairs:
                    s,u,n=start[i,sel],dropped[name][i,sel],native[sel]<=t
                    loss=s&~v; gain=v&~s
                    delete=s&~u
                    restore=delete&v
                    got_row=result["geometry"][name]["reference_F"][f"{region}@{t:g}"]
                    expected=dict(deleted_pp=100*frac(delete),restored_pp=100*frac(restore),
                                  loss_pp=100*frac(loss),gain_pp=100*frac(gain),net_pp=100*(frac(gain)-frac(loss)),
                                  native_loss_pp=100*frac(n&~v),native_gain_pp=100*frac(v&~n),
                                  native_net_pp=100*(frac(v&~n)-frac(n&~v)),
                                  recovery_fraction=frac(restore)/frac(delete) if delete.any() else None)
                    for key,value in expected.items():compare(got_row[key],value)
        need(got["severe"]==(got["regions"]["A1"]["E"]["p95_mm"]>20 or
                             got["A1_coverage_pct"]["J"]["2"]==0),"independent severe state")
        if name in pairs:
            compare(result["geometry"][name]["A2_mean_gain_mm"],risk[f].mean()-risk[ids].mean())
    print(json.dumps(save(Path(q["output"]),dict(status="INDEPENDENT_RECOMPUTATION_MATCH",
          case_id=job["case_id"],full_scores=6,deletion_bitmap_groups=8))),flush=True)


def managed(argv,payload,work,stem,deadline,limit):
    start=time.monotonic()
    env=os.environ.copy()
    for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
        env[key]="1"
    peak=0
    with (work/(stem+".stdout")).open("xb") as out,(work/(stem+".stderr")).open("xb") as err:
        proc=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=out,stderr=err,env=env)
        try:
            proc.stdin.write(json.dumps(payload).encode())
            proc.stdin.close()
            watch=psutil.Process(proc.pid)
            while proc.poll() is None:
                try:
                    peak=max(peak,watch.memory_info().rss)
                except psutil.NoSuchProcess:
                    break
                need(peak<=limit and time.monotonic()<deadline,"pilot time or worker memory cap")
                time.sleep(.05)
            need(proc.wait()==0,"stage failed: "+stem)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    receipt=json.loads((work/(stem+".stdout")).read_bytes())
    checked({k:receipt[k] for k in ("path","bytes","sha256")})
    return dict(receipt=receipt,wall_s=time.monotonic()-start,peak_sampled_RSS_bytes=peak,
                stdout=rec(work/(stem+".stdout")),stderr=rec(work/(stem+".stderr")))


def pilot(q,rh,ah):
    t0=time.monotonic()
    need(q["schema"]=="cpr-ds-p1-net-reuse-retiming-v2" and q["status"]=="AWAITING_EXPLICIT_AUTHORIZATION","retiming schema")
    need([v["visible"]["case_id"] for v in q["jobs"]]==["train__000__"+name for name in DEFECTS],"exact five cases")
    need(q["counts"]==dict(cases=5,complete_scores=30,independent_scores=30,model_calls=0,new_selection=0),
         "frozen workload")
    lim=q["limits"]
    work=Path(q["output"])
    need(work.parent.resolve(strict=True)==work.parent and not work.exists(),"fresh pilot output")
    need(psutil.virtual_memory().available>=lim["min_available_RAM_bytes"] and
         shutil.disk_usage(work.parent).free>=lim["min_free_disk_bytes"],"startup resource bounds")
    for file in q["bindings"].values():checked(file)
    worker=checked(q["worker"])
    for row in q["jobs"]:
        v,e=row["visible"],row["evaluate"]
        for k in ("visible","scores"):checked(v[k])
        for k in ("target","frozen_deletion"):checked(e[k],hash_bytes=False)
        for k in ("defective","implant"):checked(e["raw"][k],hash_bytes=False)
    work.mkdir()
    save(work/"attempt.json",dict(request_sha256=rh,authorization_sha256=ah))
    rows=[]
    dead=t0+lim["pilot_wall_s"]
    try:
        for row in q["jobs"]:
            tick=time.monotonic()
            v,e=row["visible"].copy(),row["evaluate"].copy()
            cid=v["case_id"]
            v.update(output=str(work/(cid+"_selected.npz")))
            vv=managed([sys.executable,"-I","-B",str(worker),"visible"],v,work,cid+"_visible",dead,lim["worker_RSS_bytes"])
            e.update(selected={k:vv["receipt"][k] for k in ("path","bytes","sha256")},
                     output=str(work/(cid+"_evaluation.json")))
            ev=managed([sys.executable,"-I","-B",str(worker),"evaluate"],e,work,cid+"_evaluation",dead,lim["worker_RSS_bytes"])
            check=dict(evaluate=e,visible_job=v,worker=q["worker"],result={k:ev["receipt"][k] for k in ("path","bytes","sha256")},
                       output=str(work/(cid+"_audit.json")))
            au=managed([sys.executable,"-I","-B",str(Path(__file__)),"--independent"],check,work,cid+"_audit",dead,lim["worker_RSS_bytes"])
            prev=row["prior"]
            def output_record(stage):
                return {k:stage["receipt"][k] for k in ("path","bytes","sha256")}
            need(checked(prev["visible"]).read_bytes()==checked(output_record(vv)).read_bytes(),
                 "old/new selected atom equality "+cid)
            old=json.loads(checked(prev["evaluation"]).read_bytes())
            new=json.loads(checked(output_record(ev)).read_bytes())
            need(old==new,"old/new full score equality "+cid)
            rows.append(dict(case_id=cid,visible=vv,evaluation=ev,independent=au,wall_s=time.monotonic()-tick))
            need(sum(p.stat().st_size for p in work.iterdir())<=lim["output_bytes"] and
                 time.monotonic()<dead,"end-of-case resource cap")
        worst=max(r["wall_s"] for r in rows)
        actual=time.monotonic()-t0
        total=q["prior_pilot_elapsed_s"]+actual+1.3*worst*50+360
        save(work/"completion.json",dict(status="RETIMING_COMPLETE_PENDING_READONLY_FREEZE",rows=rows,
             counts=q["counts"],elapsed_s=actual,projected_remainder_s=1.3*worst*50,
             audit_reserve_s=360,original_pilot_elapsed_s=q["prior_pilot_elapsed_s"],
             cumulative_budget_projection_s=total,projection_fits_30min=(total<=1800),
             unchanged_visible_and_scores=True,
             request_sha256=rh,authorization_sha256=ah,scientific_gate="NOT_RUN"))
        print(json.dumps(dict(status="RETIMING_COMPLETE_PENDING_READONLY_FREEZE",cases=len(rows),elapsed_s=actual)))
    except BaseException as e:
        save(work/"failure.json",dict(status="FAILED_STOP_NO_RETRY",error=str(e),completed=rows,elapsed_s=time.monotonic()-t0))
        raise


if __name__=="__main__":
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.optimize==0,"isolated Python")
    if sys.argv[1:]==["--independent"]:
        independent(json.load(sys.stdin))
    else:
        p=argparse.ArgumentParser()
        for name in ("request","request-sha256","authorization","authorization-sha256"):
            p.add_argument("--"+name,required=True)
        args=p.parse_args()
        rb,ab=(Path(s).read_bytes() for s in (args.request,args.authorization))
        need(hashlib.sha256(rb).hexdigest()==args.request_sha256 and
             hashlib.sha256(ab).hexdigest()==args.authorization_sha256 and
             json.loads(ab)==dict(request_sha256=args.request_sha256,explicit_user_authorization=True),"explicit authorization")
        request=json.loads(rb)
        need(checked(request["entry"])==Path(__file__).resolve() and
             Path(sys.executable).resolve()==Path(request["python"]),"bound pilot entry and Python")
        pilot(request,args.request_sha256,args.authorization_sha256)
