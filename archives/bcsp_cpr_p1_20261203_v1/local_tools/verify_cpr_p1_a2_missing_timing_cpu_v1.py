"""Artificial contracts only. No real case data or model calls."""
import ast
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np

import cpr_p1_a2_missing_timing_v1 as timing

if __name__=="__main__":
    source=Path(__file__).with_name("cpr_p0_core_v1.py")
    node,=[n for n in ast.parse(source.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=="fps"]
    ns={"np":np}
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(source),"exec"),ns)
    points=np.zeros((64,3))
    points[:,0]=np.arange(64)%32
    points[32:,1]=1
    bones=np.column_stack((np.arange(32),np.zeros(32),np.ones(32)))
    coarse=np.zeros((2,3))
    u,d,f=timing.geometry_features(points,bones,1.,np.zeros(3),ns["fps"])
    assert np.array_equal(ns["fps"](np.zeros((6,3)),3),np.arange(3))
    x=timing.features(points,u,d,coarse,f,1.)
    assert x.shape==(64,40) and x[:,12].sum()==32
    timing.verify_neighbors(x,u,d,range(64))
    ref=np.zeros((32,3))
    dist,idx,_=timing.neighbors(ref,ref,16,np.arange(32))
    assert (dist==0).all()
    assert np.array_equal(idx[0],np.arange(1,17)) and np.array_equal(idx[17],np.arange(16))
    a=np.tile([20.,21.,22.,23.],2)
    out=timing.summarize(a,np.array([3,3.0001,0,3,3,4,4,4]),a,a,np.arange(4))
    assert out["line"]==23.5 and out["b"][0] and not out["b"][1]
    assert not out["far20"][0] and out["far20"][1]
    out=timing.summarize(np.array([23.5,23.50001,23,23,23,23,23,23]),np.full(8,4.),a,a,np.arange(4))
    assert not out["r"][0] and out["r"][1] and out["y"][1]
    a1=np.array([[0.,0.,0.],[10.,0.,0.]])
    a2=np.repeat(a1,4,axis=0)
    for key,value in timing.labels(u,a1,a2,np.array([False,True]),f).items():
        np.testing.assert_array_equal(value,timing.labels(u,a1,a2,np.array([False,True]),f,reverse=True)[key])
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        bad=temp/"labels.npz"
        np.savez(bad,x=[1])
        command=[sys.executable,"-I","-B","-c",
                "import runpy,sys,pathlib;m=runpy.run_path(sys.argv[1]);m['install_read_guard']([],pathlib.Path(sys.argv[2]));open(sys.argv[3],'rb')",
                timing.__file__,str(temp/"visible.npz"),str(bad)]
        r=subprocess.run(command,capture_output=True)
        assert r.returncode and b"out-of-phase data access" in r.stderr
    print("PASS artificial historical FPS, KNN ties and duplicate rows, geometric feature layout, label equality boundaries, recomputation and phase isolation")
