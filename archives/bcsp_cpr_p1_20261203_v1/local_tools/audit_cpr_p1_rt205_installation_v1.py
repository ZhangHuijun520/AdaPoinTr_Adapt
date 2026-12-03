"""RT205 install audit. Read-only against frozen paths. Prints a JSON receipt."""
import hashlib
import json
import shlex
import subprocess
from pathlib import Path
import sys


def run(q):
    host=q["device"]["hostname"]
    ident='test "$(hostname)" = '+shlex.quote(host)+' && test "$(id -u)" = '+str(q["device"]["uid"])
    def remote(args):
        command=ident+" && "+shlex.join(args)
        if len(command.encode())>2048:
            raise ValueError("bounded command")
        p=subprocess.run(q["client"]+["--timeout","35","--",command],capture_output=True,timeout=43)
        if p.returncode:
            raise RuntimeError(p.stderr.decode("utf8","replace").replace("\0","")[-1500:])
        return p.stdout.decode("utf8").strip().splitlines()
    d=q["device"]
    gpu=remote(["nvidia-smi","-i",d["gpu_uuid"],"--query-gpu=uuid,driver_version,memory.total,memory.free",
                "--format=csv,noheader,nounits"])
    uuid,driver,total,free=map(str.strip,gpu[0].split(","))
    if (uuid,driver,int(total))!=(d["gpu_uuid"],d["driver"],d["total_mib"]) or int(free)*2**20*.8<12*2**30:
        raise ValueError("GPU identity/resource")
    def py(source,*args):
        return remote([d["python"],"-I","-B","-c",source,*args])
    data=json.loads(py("""import json,os,shutil,sys
p,out,root,exe=sys.argv[1:]
assert os.path.realpath(sys.executable)==exe
assert not os.path.lexists(out)
assert os.path.realpath(root)==root
print(json.dumps(dict(root=os.path.isdir(root),cache=os.path.isdir(p),disk=shutil.disk_usage('/home/jovyan').free)))""",
        q["cache_dir"],q["output_root"],q["install_root"],d["python"])[-1])
    if data["disk"]<16*2**30:
        raise ValueError("disk at audit")
    if not data["cache"]:
        return dict(status="RT205_CACHE_INSTALLATION_ABSENT", device=d,disk=data["disk"],
                    install_root_exists=data["root"],installed_case_count=0, remote_writes=0)
    binding=Path(q["remote_binding"]["path"])
    raw=binding.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=q["remote_binding"]["sha256"]:
        raise ValueError("remote scope identity")
    frozen=json.loads(raw)
    if frozen["device"]!=d:
        raise ValueError("remote scope device")
    rows=[r["cache"] for r in frozen["rows"]]
    names=py("import os,sys,json;print(json.dumps(sorted(os.listdir(sys.argv[1]))))",q["cache_dir"])
    if len(rows)!=205 or json.loads(names[0])!=sorted(Path(r["path"]).name for r in rows):
        raise ValueError("exact cache membership")
    for i in range(0,len(rows),7):
        group=rows[i:i+7]
        got=py("""import hashlib,os,sys
for p in sys.argv[1:]:
 assert os.path.realpath(p)==p and os.path.isfile(p)
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 print(os.stat(p).st_size,h.hexdigest())""",*(r["path"] for r in group))
        if got!=[f'{r["bytes"]} {r["sha256"]}' for r in group]:
            raise ValueError(f"cache member identity group {i}")
    return dict(status="RT205_FORMAL_READONLY_CACHE_INSTALLATION_PASS",
                device=d,remote_binding_sha256=q["remote_binding"]["sha256"],files=rows,
                remote_paths_absent=[q["output_root"]],disk=data["disk"],remote_writes=0)


if __name__=="__main__":
    path,expected=sys.argv[1:]
    b=Path(path).read_bytes()
    if not (sys.flags.isolated and sys.dont_write_bytecode and hashlib.sha256(b).hexdigest()==expected):
        raise ValueError("audit control identity")
    q=json.loads(b)
    if q["schema"]!="bcsp-cpr-p1-rt205-install-audit-v1":
        raise ValueError("install audit scope")
    print(json.dumps(run(q)))

