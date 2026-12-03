"""CPU timing of fixed CPR-P1 pilot components using saved outputs."""
import argparse
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sys
import time

import numpy as np
from scipy.spatial import cKDTree

GIB = 2**30
FEATURE_KEYS = ("point", "visible")


def load_helper(path):
    spec = importlib.util.spec_from_file_location("cpr_timing_launcher", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def geometry_features(points, d, scale, origin, fps):
    world = lambda x: np.asarray(x, dtype=np.float64) * scale + origin
    u = world(points)
    bones = world(d)
    f = fps(u, len(u)//2)
    half = len(u)//2
    assert len(f) == len(set(f)) == half and (f[1:] > f[:-1]).all() and f[0] == 0
    return u, bones, f


def neighbors(reference, queries, k, exclude=None):
    tree = cKDTree(reference)
    extra = k+1+int(exclude is not None)
    approx, ids = tree.query(queries, k=min(extra,len(reference)), workers=1)
    squared = np.sum((reference[ids]-queries[:,None])**2,axis=2)
    if exclude is not None:
        squared[ids==exclude[:,None]]=np.inf
    order = np.lexsort((ids,squared),axis=1)
    ids=np.take_along_axis(ids,order,axis=1)
    squared=np.take_along_axis(squared,order,axis=1)
    if squared.shape[1]>k:
        ties=np.flatnonzero(np.isclose(squared[:,k-1],squared[:,k],rtol=1e-14,atol=0))
        for i in ties:
            radius=np.sqrt(squared[i,k-1])*(1+2e-14)
            cand=np.asarray(tree.query_ball_point(queries[i],np.nextafter(radius,np.inf)),dtype=np.int64)
            if exclude is not None:
                cand=cand[cand!=exclude[i]]
            dist=np.sum((reference[cand]-queries[i])**2,axis=1)
            chosen=np.lexsort((cand,dist))[:k]
            ids[i,:k],squared[i,:k]=cand[chosen],dist[chosen]
    return np.sqrt(squared[:,:k]),ids[:,:k],tree


def dist_features(a):
    return np.log1p(np.column_stack((a[:,0],a[:,:8].mean(1),a.mean(1))))


def spectrum(points):
    center=points.mean(1)
    relative=points-center[:,None,:]
    values,vectors=np.linalg.eigh(relative.transpose(0,2,1) @ relative / points.shape[1])
    np.maximum(values,0,out=values)
    trace=values.sum(1)
    normal_ok=(trace>1e-12)&(values[:,1]-values[:,0]>1e-8*trace)
    normalized=np.divide(values,trace[:,None],out=np.zeros_like(values),where=trace[:,None]>1e-12)
    return center,normalized,vectors[:,:,0],normal_ok


def features(points,u,bones,q,f,scale):
    half=len(u)//2
    parents=np.tile(np.repeat(np.arange(len(q)),half//len(q)),2)
    coarse=q[parents]
    offsets=points-coarse
    lengths=np.linalg.norm(offsets*scale,axis=1)
    x=np.empty((len(u),40),np.float64)
    x[:,:9]=np.column_stack((points,coarse,offsets))
    x[:,9]=np.log1p(lengths); x[:,10]=np.log1p(scale)
    x[:,11]=np.repeat([0,1],half)
    x[:,12]=0; x[f,12]=1
    paired=np.linalg.norm(u[:half]-u[half:],axis=1)
    x[:,27]=np.tile(np.log1p(paired),2)
    children=half//len(q)
    norms=lengths.reshape(-1,children)
    x[:,25]=np.repeat(np.log1p(norms.mean(1)),children)
    x[:,26]=np.repeat(np.log1p(norms.std(1)),children)
    for start,end,other in ((0,half,u[half:]),(half,len(u),u[:half])):
        own=u[start:end]
        self_dist,self_ids,_=neighbors(own,own,16,np.arange(half))
        cross_dist,_,tree=neighbors(other,own,16)
        x[start:end,13:16]=dist_features(self_dist)
        x[start:end,16:19]=spectrum(own[self_ids])[1]
        x[start:end,19:22]=dist_features(cross_dist)
        for i,radius in enumerate((1.,2.,3.)):
            x[start:end,22+i]=np.log1p(tree.query_ball_point(own,radius,return_length=True,workers=1))
        minimum=cross_dist[:,0]
        x[start:end,28:30]=np.log1p([np.median(minimum),np.partition(minimum,(95*half+99)//100-1)[(95*half+99)//100-1]])
    distances,idx,_=neighbors(bones,u,16)
    center,spec,normal,ok=spectrum(bones[idx])
    x[:,30:33]=dist_features(distances)
    x[:,33:36]=(u-center)/scale
    x[:,36:39]=spec
    x[:,39]=np.log1p(np.where(ok,np.abs(np.sum((u-center)*normal,axis=1)),0))
    assert np.isfinite(x).all()
    return x


def near(queries, target, reverse=False):
    if not len(target):
        return np.full(len(queries),np.inf)
    tree=cKDTree(target[::-1] if reverse else target,balanced_tree=not reverse)
    return tree.query(queries,k=1,workers=1)[0]


def summarize(a,d1,de,dj,f):
    half=len(a)//2
    rank=(95*half+99)//100-1
    line=float(np.partition(a[half:],rank)[rank]+.5)
    r=a>line
    b=d1<=3.
    y=r&~b
    outside=np.ones(len(a),np.bool_)
    outside[f]=False
    return dict(a=a,d1=d1,dE=de,dJ=dj,b_E=de<=3.,b_J=dj<=3.,
                r=r,b=b,y=y,far20=a>20.,
                line=np.array(line),counts=np.array([y[f].sum(),(~r&outside).sum(),
                ((a<=20)&outside).sum(),((a<=20)&~r&outside).sum()],np.int64),
                rb=np.bincount(r.astype(np.int64)*2+b,minlength=4))


def labels(u,a1,a2,j,f,reverse=False):
    return summarize(near(u,a2,reverse),near(u,a1,reverse),near(u,a1[~j],reverse),
                     near(u,a1[j],reverse),f)


def verify_neighbors(x,u,bones,case_indices):
    for i in case_indices:
        half=len(u)//2
        own=u[:half] if i<half else u[half:]
        other=u[half:] if i<half else u[:half]
        d_own=np.linalg.norm(own-u[i],axis=1)
        d_own[i%half]=np.inf
        d_other=np.linalg.norm(other-u[i],axis=1)
        d_bones=np.linalg.norm(bones-u[i],axis=1)
        for distances, start in ((d_own,13),(d_other,19),(d_bones,30)):
            expected=dist_features(np.sort(distances)[:16][None,:])[0]
            np.testing.assert_allclose(x[i,start:start+3],expected,rtol=1e-12,atol=1e-12)
        np.testing.assert_allclose(x[i,22:25],np.log1p([(d_other<=r).sum() for r in (1,2,3)]))


def install_read_guard(allowed,output):
    paths=set(allowed)
    def guard(event,args):
        if event=="open" and not isinstance(args[0],int):
            path=Path(os.fsdecode(args[0])).resolve()
            protected=path.suffix.lower() in (".npz",".npy",".nrrd",".nhdr",".pth",".pt")
            if protected and path!=output:
                if path not in paths or args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
                    raise PermissionError("out-of-phase data access")
    sys.addaudithook(guard)


def load_npz(helper,entry,keys):
    with np.load(helper.exact(entry),allow_pickle=False) as z:
        return [z[k] for k in keys]


def worker(q):
    import psutil
    process=psutil.Process()
    rss=[process.memory_info().rss]
    helper=load_helper(Path(q["helper"]["path"]))
    mode=q["mode"]
    row=q["row"]
    out=helper.fresh(q["output"])
    assert mode in ("visible","supervision")
    keys=FEATURE_KEYS if mode=="visible" else ("selection","reference")
    allowed=[row[k] for k in keys]
    install_read_guard([Path(x["path"]) for x in allowed],out)
    times={}
    tick=time.perf_counter()
    if mode=="visible":
        d,=load_npz(helper,row["point"],("partial",))
        n,s,coarse,h,parents=load_npz(helper,row["visible"],("N","S","Q","H","parent_id"))
        assert d.shape==n.shape==s.shape==(8192,3) and coarse.shape==(256,3) and h.shape==(256,384)
        assert np.array_equal(parents,np.repeat(np.arange(256),32))
        assert hashlib.sha256(d.tobytes()).hexdigest()==row["point_partial_sha256"]
        points=np.concatenate((n,s)).astype(np.float64)
        tree=ast.parse(helper.exact(q["fps_source"]).read_bytes())
        func,=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=="fps"]
        ns={"np":np}
        exec(compile(ast.Module(body=[func],type_ignores=[]),q["fps_source"]["path"],"exec"),ns)
        times["load_s"]=time.perf_counter()-tick
        tick=time.perf_counter()
        u,bones,f=geometry_features(points,d,row["scale"],np.asarray(row["center"]),ns["fps"])
        times["historical_full_pool_FPS_s"]=time.perf_counter()-tick
        rss.append(process.memory_info().rss)
        tick=time.perf_counter()
        x=features(points,u,bones,coarse,f,row["scale"])
        times["G30_D10_s"]=time.perf_counter()-tick
        rss.append(process.memory_info().rss)
        tick=time.perf_counter()
        verify_neighbors(x,u,bones,np.linspace(0,len(u)-1,24,dtype=np.int64))
        payload=dict(world=u,F=f,G30_D10=x,H_parent=h)
    else:
        u,f=load_npz(helper,row["selection"],("world","F"))
        a1,a2,j=load_npz(helper,row["reference"],("A1","A2","A1_is_J"))
        assert len(a2)==4*len(a1) and j.any() and (~j).any()
        times["load_s"]=time.perf_counter()-tick
        tick=time.perf_counter()
        payload=labels(u,a1,a2,j,f)
        times["labels_s"]=time.perf_counter()-tick
        rss.append(process.memory_info().rss)
        tick=time.perf_counter()
        alternate=labels(u,a1,a2,j,f,reverse=True)
        for k,value in payload.items():
            if value.dtype.kind=="f":
                np.testing.assert_allclose(value,alternate[k],rtol=1e-12,atol=0)
            else:
                np.testing.assert_array_equal(value,alternate[k])
    times["independent_check_s"]=time.perf_counter()-tick
    rss.append(process.memory_info().rss)
    tick=time.perf_counter()
    compressed=io.BytesIO()
    np.savez_compressed(compressed,**payload)
    assert compressed.tell()<=q["available_output_bytes"], "pilot output budget"
    temporary=out.with_suffix(".tmp")
    with temporary.open("xb") as f:
        f.write(compressed.getbuffer())
        f.flush();os.fsync(f.fileno())
    with np.load(temporary,allow_pickle=False) as f:
        assert set(f.files)==set(payload)
        for k,value in payload.items():
            assert np.array_equal(f[k],value)
    os.rename(temporary,out)
    rec=dict(path=str(out),sha256=helper.digest(out),bytes=out.stat().st_size)
    times["write_readback_s"]=time.perf_counter()-tick
    rss.append(process.memory_info().rss)
    print(json.dumps(dict(artifact=rec,times=times,mode=mode,sampled_cpu_rss_peak_bytes=max(rss)),allow_nan=False),flush=True)


def run(a):
    helper=load_helper(Path(a.helper).resolve(strict=True))
    begun=time.monotonic()
    q=helper.read_bound(a.request,a.sha256)
    assert Path(sys.executable).resolve()==Path(q["python"]).resolve(strict=True)
    helper.exact(q["pilot_audit"])
    from importlib.metadata import version
    assert {k:version(k) for k in q["packages"]}==q["packages"]
    auth=helper.read_bound(a.authorization,a.authorization_sha256)
    assert auth==dict(request_sha256=a.sha256,explicit_user_authorization=True)
    assert q["schema"]=="bcsp-cpr-p1-a2-timing-v1" and q["execution_authorized"] is False
    assert helper.exact(q["entry"])==Path(__file__).resolve() and helper.exact(q["helper"])==Path(a.helper)
    rows=q["rows"]
    assert [x["case_id"] for x in rows]==["train__052__"+x for x in
           ("bilateral","frontoorbital","parietotemporal","random_1","random_2")]
    limits=dict(seconds=600,rss_bytes=8*GIB,output_bytes=128*2**20,start_disk_bytes=16*GIB)
    assert q["limits"]==limits
    out=helper.fresh(q["output"])
    assert shutil.disk_usage(out.parent).free>=limits["start_disk_bytes"]
    for row in rows:
        for key in (*FEATURE_KEYS,"reference"):helper.exact(row[key])
    helper.exact(q["fps_source"])
    out.mkdir()
    helper.exclusive_json(out/"attempt.json",dict(request_sha256=a.sha256,authorization_sha256=a.authorization_sha256))
    info=[]
    used=0
    try:
        for row in rows:
            result=dict(case_id=row["case_id"])
            info.append(result)
            for mode,keys in (("visible",FEATURE_KEYS),("supervision",("reference",))):
                p=dict(helper=q["helper"],mode=mode,output=str(out/(row["case_id"]+"_"+mode+".npz")),
                       row={k:row[k] for k in keys},available_output_bytes=limits["output_bytes"]-2**20-used)
                if mode=="visible":
                    p["row"].update({k:row[k] for k in ("scale","center","point_partial_sha256")})
                    p["fps_source"]=q["fps_source"]
                else:
                    p["row"]["selection"]=result["visible"]["artifact"]
                remaining=helper.remaining(begun+limits["seconds"])
                stdout=helper.supervise([sys.executable,"-I","-B",str(Path(__file__)),"--worker"],
                                     remaining,limits["rss_bytes"],dict(os.environ,**helper.THREAD_ENV),
                                     json.dumps(p))
                result[mode]=json.loads(stdout)
                artifact=result[mode]["artifact"]
                assert helper.exact(artifact)==Path(p["output"])
                used+=artifact["bytes"]
                assert used<=limits["output_bytes"]-2**20
        helper.remaining(begun+limits["seconds"])
        helper.exclusive_json(out/"completion.json",dict(status="COMPLETE_AWAITING_FREEZE",
               request_sha256=a.sha256,rows=info,elapsed_s=time.monotonic()-begun,bytes=used,
               forward=0,training=0,reference_rebuild=0))
    except BaseException as error:
        helper.exclusive_json(out/"failure.json",dict(status="FAILED_STOP_NO_RETRY",error=str(error),rows=info))
        raise


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--worker",action="store_true")
    for flag in ("request","sha256","authorization","authorization-sha256","helper"):
        p.add_argument("--"+flag)
    a=p.parse_args()
    assert sys.flags.isolated and sys.dont_write_bytecode
    if a.worker:
        worker(json.load(sys.stdin))
    else:
        run(a)



