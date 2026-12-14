"""Isolated build of the single RD-4 MST binary. Never imports the candidate."""
import hashlib
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

PROJECT=Path("/home/jovyan")
STAGE=PROJECT/"pv_ssm_a3_rd4_mst_build_inputs_v1"
OUT=Path("/tmp/pv_ssm_a3_rd4_mst_build_v1")
CONTROL=PROJECT/"pv_ssm_a3_rd4_mst_build_control_v1"
SOURCES=("setup.py","expansion_penalty.cpp","expansion_penalty_cuda.cu")
SCOPE=dict(build_targets=["expansion_penalty"],build_attempts=1,candidate_imports=0,
           mst_forward=0,mst_backward=0,model_forward=0,updates=0)


def pin(path):
    path=Path(path)
    assert path.resolve(strict=True)==path
    with path.open("rb") as stream:
        t=os.fstat(stream.fileno())
        assert stat.S_ISREG(t.st_mode)
        h=hashlib.sha256()
        for b in iter(lambda:stream.read(4<<20),b""):h.update(b)
        after=os.fstat(stream.fileno())
        assert (t.st_ino,t.st_size,t.st_ctime_ns)==(after.st_ino,after.st_size,after.st_ctime_ns)
    return dict(path=str(path),bytes=t.st_size,sha256=h.hexdigest())


def save(p,v):
    with p.open("x",encoding="utf-8") as f:
        json.dump(v,f,indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def capture(args,env=None):
    return subprocess.check_output(args,text=True,timeout=20,env=env).strip()


def main():
    assert len(sys.argv)==3
    request=Path(sys.argv[1])
    assert request.parent==STAGE and request.name=="RD4_MST_build_request_v1.json"
    raw=request.read_bytes()
    assert pin(request)["sha256"]==hashlib.sha256(raw).hexdigest()==sys.argv[2]
    q=json.loads(raw)
    assert q["status"]=="AWAITING_EXPLICIT_BUILD_AUTHORIZATION" and q["scope"]==SCOPE
    assert (q["stage"],q["output"],q["control"])==tuple(map(str,(STAGE,OUT,CONTROL)))
    assert q["wall_seconds"]==900 and socket.gethostname()==q["host"] and os.getuid()==1000
    assert os.stat(PROJECT).st_dev==q["project_device"] and os.stat("/tmp").st_dev==q["scratch_device"]
    assert not any(os.path.lexists(x) for x in (OUT,CONTROL))
    assert shutil.disk_usage(PROJECT).free>=(8<<30)+(16<<20) and shutil.disk_usage("/tmp").free>=20<<30
    cg=Path("/sys/fs/cgroup/memory")
    assert int((cg/"memory.limit_in_bytes").read_text())-int((cg/"memory.usage_in_bytes").read_text())>=12<<30
    gpu=capture(["/usr/bin/nvidia-smi","--query-gpu=uuid,compute_cap,driver_version,memory.free",
                 "--format=csv,noheader,nounits"]).split(", ")
    assert gpu[:3]==q["gpu"] and int(gpu[3])>=20480
    assert not capture(["/usr/bin/nvidia-smi","--query-compute-apps=pid","--format=csv,noheader,nounits"])
    for x in [q["entry"],q["patch"],q["interpreter"],q["original_extension"],*q["sources"],*q["tools"]]:
        assert pin(x["path"])==x,x["path"]
    assert pin(Path(__file__))==q["entry"]
    python=Path(sys.executable).resolve()
    assert pin(python)==q["interpreter"]
    assert [x["path"] for x in q["sources"]]==[str(STAGE/n) for n in SOURCES]
    os.umask(0o077)
    OUT.mkdir(mode=0o700)
    CONTROL.mkdir(mode=0o700)
    started=time.monotonic()
    try:
        for label in ("src","lib","objects","tmp","jit"):
            (OUT/label).mkdir()
        for source in q["sources"]:
            p=Path(source["path"])
            dest=OUT/"src"/p.name
            with p.open("rb") as a,dest.open("xb") as b:shutil.copyfileobj(a,b)
            assert pin(dest)["sha256"]==source["sha256"]
        root=python.parents[1]
        cuda="/usr/local/cuda-11.8"
        env=dict(PATH=f"{root}/bin:{cuda}/bin:/usr/bin:/bin",
                 LD_LIBRARY_PATH=f"{root}/lib/python3.10/site-packages/torch/lib:{cuda}/lib64:{root}/lib",
                 CUDA_HOME=cuda,CUDA_VISIBLE_DEVICES="",TORCH_CUDA_ARCH_LIST="8.9",MAX_JOBS="2",
                 CXX="/usr/bin/g++",CUDAHOSTCXX="/usr/bin/g++",HOME=str(OUT/"tmp"),TMPDIR=str(OUT/"tmp"),
                 XDG_CACHE_HOME=str(OUT/"tmp"),TORCH_EXTENSIONS_DIR=str(OUT/"jit"),CUDA_CACHE_DISABLE="1",
                 PYTHONDONTWRITEBYTECODE="1",PYTHONNOUSERSITE="1",PIP_NO_INDEX="1")
        meta=json.loads(capture([str(python),"-I","-B","-c",
          "import torch,json,sysconfig;print(json.dumps([torch.__version__,torch.version.cuda,torch.compiled_with_cxx11_abi(),sysconfig.get_config_var('SOABI'),torch.cuda.is_initialized()]))"],env))
        assert meta==["2.4.1+cu118","11.8",False,"cpython-310-x86_64-linux-gnu",False]
        args=[str(python),"-I","-B","setup.py","build_ext","--build-lib",str(OUT/"lib"),"--build-temp",str(OUT/"objects")]
        save(CONTROL/"start.json",dict(request_sha256=sys.argv[2],args=args,env=env,abi=meta,scope=SCOPE))
        with (CONTROL/"build.log").open("xb") as log:
            p=subprocess.Popen(args,cwd=OUT/"src",env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            try:
                assert p.wait(timeout=max(1,900-(time.monotonic()-started)))==0,"candidate build failed"
            finally:
                if p.poll() is None:
                    import signal
                    os.killpg(p.pid,signal.SIGKILL)
                    p.wait()
        files=list((OUT/"lib").glob("*.so"))
        assert [p.name for p in files]==["expansion_penalty.cpython-310-x86_64-linux-gnu.so"]
        ninja=(OUT/"objects"/"build.ninja").read_text()
        assert "-D_GLIBCXX_USE_CXX11_ABI=0" in ninja and "-gencode=arch=compute_89,code=sm_89" in ninja
        assert pin(q["original_extension"]["path"])==q["original_extension"]
        save(CONTROL/"completion.json",dict(status="BUILT_PENDING_INDEPENDENT_AUDIT",binary=pin(files[0]),
             build_ninja=pin(OUT/"objects"/"build.ninja"),build_log=pin(CONTROL/"build.log"),
             elapsed_s=time.monotonic()-started,scope=SCOPE))
    except Exception as exc:
        save(CONTROL/"failure.json",dict(status="STOPPED",error=repr(exc)))
        raise


if __name__=="__main__":
    main()
