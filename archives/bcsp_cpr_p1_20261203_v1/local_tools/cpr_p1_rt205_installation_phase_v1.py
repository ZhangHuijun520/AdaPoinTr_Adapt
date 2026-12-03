"""First RT205 production phase, read-only server preflight and bound receipt."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import shlex
import subprocess

def exact(record):
    path=Path(record["path"])
    if path.resolve(strict=True)!=path or path.stat().st_size!=record["bytes"]:
        raise ValueError("artifact path or size")
    if hashlib.sha256(path.read_bytes()).hexdigest()!=record["sha256"]:
        raise ValueError("artifact hash")
    return path

def main():
    if not (sys.flags.isolated and sys.dont_write_bytecode):
        raise ValueError("isolated startup required")
    envelope=json.load(sys.stdin)
    if envelope["name"]!="device_and_installation":
        raise ValueError("phase identity")
    q=json.loads(exact(envelope["phase_control"]).read_bytes())
    entry=exact(q["entry"])
    cfg=json.loads(exact(q["control"]).read_bytes())
    before=json.loads(exact(q["last_formal_receipt"]).read_bytes())
    spec=importlib.util.spec_from_file_location("rt_install_audit",entry)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    current=mod.run(cfg)
    for key in ("status","device","remote_binding_sha256","files","remote_paths_absent"):
        if current[key]!=before[key]:
            raise ValueError("changed server installation evidence: "+key)
    if len(current["files"])!=205 or current["status"]!="RT205_FORMAL_READONLY_CACHE_INSTALLATION_PASS":
        raise ValueError("live installation admission")
    if "runtime_install_audit" in q:
        runtime=json.loads(exact(q["runtime_install_audit"]).read_bytes())
        if (runtime["status"]!="FC_RUNTIME_FORMAL_READONLY_INSTALL_AUDIT_PASS"
                or runtime["device"]!=current["device"]
                or runtime["materialization_output_absent"]!=current["remote_paths_absent"][0]
                or len(runtime["members"])!=4
                or runtime["cache_audit_sha256"]!=q["last_formal_receipt"]["sha256"]):
            raise ValueError("FC runtime audit binding")
        device=runtime["device"]
        verify="""import hashlib,json,os,sys
root,out=sys.argv[1:]
assert os.path.isdir(root) and os.path.realpath(root)==root and not os.path.lexists(out)
rows=[]
for name in sorted(os.listdir(root)):
 p=os.path.join(root,name)
 assert os.path.realpath(p)==p and os.path.isfile(p) and os.stat(p).st_size<300000
 with open(p,'rb') as f:b=f.read()
 rows.append([name,len(b),hashlib.sha256(b).hexdigest()])
print(json.dumps(rows))"""
        guard='test "$(hostname)" = '+shlex.quote(device["hostname"])+' && test "$(id -u)" = '+str(device["uid"])
        command=guard+" && "+shlex.join([device["python"],"-I","-B","-c",verify,
                                       runtime["target"],runtime["materialization_output_absent"]])
        if len(command.encode())>2048:
            raise ValueError("bounded FC check")
        proc=subprocess.run(cfg["client"]+["--timeout","30","--",command],capture_output=True,timeout=38)
        if proc.returncode or json.loads(proc.stdout)!=runtime["members"]:
            raise ValueError("installed FC file identity changed")
    counts={"installed_cache":205}
    report=dict(name=envelope["name"],request_sha256=envelope["request_sha256"],counts=counts,
                new_output_bytes=0,device=current["device"],free_disk_bytes=current["disk"],
                installation_audit_sha256=q["last_formal_receipt"]["sha256"])
    rp=Path(envelope["receipt_path"])
    if rp.parent.resolve(strict=True)!=rp.parent:
        raise ValueError("phase receipt parent")
    with rp.open("x",encoding="utf8",newline="\n") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
    raw=rp.read_bytes()
    print(json.dumps(dict(status="COMPLETE",name=envelope["name"],request_sha256=envelope["request_sha256"],
          counts=counts,receipt=dict(path=str(rp),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))))

if __name__=="__main__":
    main()

