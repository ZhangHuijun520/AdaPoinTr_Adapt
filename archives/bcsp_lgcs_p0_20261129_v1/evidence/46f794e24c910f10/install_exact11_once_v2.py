"""One bounded authorized installation; all checks before any remote mutation."""
from pathlib import Path
import base64
import hashlib
import json
import subprocess
import sys
import zlib

D=Path(__file__).resolve().parent
E=D/('install_static_preview_v6' if sys.argv[1:] == ['--static-only'] else 'authorized_installation_v2')
T=D/'transport_iu955s_v1'
def main():
    m=json.loads((T/'LGCS_P0_first2_native6_iu955s_install_mapping_v1.json').read_bytes())
    assert hashlib.sha256((T/'LGCS_P0_first2_native6_iu955s_install_mapping_v1.json').read_bytes()).hexdigest()=='48a24ffb077cec0001ad13d6f931db0eab4ea800bf43faa2be98bb7f9bae84ed'
    receipt=json.loads((D/'uploaded_readonly_v3/readonly_upload_verification_receipt_v1.json').read_bytes())
    assert receipt['status']=='UPLOADED_ARCHIVE_11_MEMBERS_57_ASSETS_TARGETS_READONLY_PASS'
    E.mkdir(exist_ok=False)
    code='''import os,socket,sys,hashlib,json,tarfile,time
from pathlib import Path
u=UPLOAD;p=Path(u['path']);assert p.resolve()==p and not any(x.is_symlink() for x in (p,*p.parents))
assert p.stat().st_size==u['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==u['sha256']
assert Path(str(p)+'.sha256').read_text().strip()==u['sha256']+'  '+p.name
assert Path(str(p)+'.size').read_text().strip()==str(u['bytes'])
with tarfile.open(p,'r:gz') as t:
 members=t.getmembers();assert len(members)==11 and len({x.name for x in members})==11
 raw={}
 for x in members:
  assert x.isfile() and not x.issym() and not x.islnk() and x.size<=2000000
  assert not x.name.startswith('/') and '..' not in Path(x.name).parts
  raw[x.name]=t.extractfile(x).read()
qb=raw[QN];assert hashlib.sha256(qb).hexdigest()==QH;q=json.loads(qb)
r=q['parent']['p2_support'];p=Path(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'] and p.resolve()==p
ns=dict(__name__='lgcs_install_helpers');exec(compile(b,str(p),'exec'),ns);clean=ns['clean'];exact=ns['exact']
i=q['identity'];assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
root=clean(q['install_root'])
expected={str(Path(r['path']).relative_to(root)):r for r in q['payload_assets']}
expected[QN]=dict(path=str(root/QN),bytes=len(qb),sha256=QH)
assert len(expected)==11 and set(raw)==set(expected)
dirs=[root,root/'raw']
for s in dirs+[clean(r['path']) for r in expected.values()]+[clean(q['output']),clean(q['launcher_evidence_root'])]+[clean(q['controls'][k]) for k in ('authorization','runtime')]:assert not os.path.lexists(s),str(s)
for s in (root.parent,Path(q['output']).parent):assert s.resolve(strict=True)==s and s.is_dir() and os.access(s,os.W_OK|os.X_OK)
for name,r in expected.items():
 assert str(root/name)==r['path'] and len(raw[name])==r['bytes'] and hashlib.sha256(raw[name]).hexdigest()==r['sha256']
for r in q['reused_assets']:exact(r)
lim=q['resources'];ns['resources'](dict(identity=i,resources=lim),Path(q['output']),initial=True)
v=os.statvfs(root.parent);assert v.f_bavail*v.f_frsize>=lim['minimum_disk_bytes']+sum(len(b) for b in raw.values())
assert time.time()+lim['wall_seconds']<=DEADLINE
for s in dirs:s.mkdir()
done=[]
for name in sorted(expected):
 r=expected[name];target=clean(r['path'])
 with target.open('xb') as f:f.write(raw[name]);f.flush();os.fsync(f.fileno())
 exact(r);done.append(r)
assert len(done)==11
print(json.dumps(dict(status='EXACT11_NONOVERWRITE_INSTALLATION_AND_IMMEDIATE_READBACK_PASS',files=done,directories=[str(s) for s in dirs],request_sha256=QH,model_calls=0,execution_authorized=False)),flush=True)
'''
    support=json.loads((D/'support_binding_v1.json').read_bytes())['binding']
    from datetime import datetime
    values=dict(DEADLINE=repr(datetime.fromisoformat(m['deadline']).timestamp()),SUPPORT=repr(support),UPLOAD=repr(m['upload']),AH=repr(m['upload']['sha256']),AS=str(m['upload']['bytes']),QN=repr(Path(m['controls']['request']).name),QH=repr(m['request_sha256']),ROOT=repr(m['new_install_root']))
    # Replace only dedicated uppercase identifier tokens, never substrings.
    import re
    code=re.sub(r'\b(DEADLINE|SUPPORT|UPLOAD|AH|AS|QN|QH|ROOT)\b',lambda x:values[x.group()],code)
    compile(code,'<LGCS-exact11-install>','exec')
    (E/'remote_install_source_v1.py').write_text(code,encoding='utf-8')
    blob=base64.b85encode(zlib.compress(code.encode(),9)).decode()
    # Outer POSIX single quotes protect base85 dollar/backtick characters.
    expression='exec(__import__("zlib").decompress(__import__("base64").b85decode("'+blob+'")))'
    assert "'" not in expression
    cmd=m['identity']['python_realpath']+" -I -S -B -c '"+expression+"'"
    import shlex,ast
    argv=shlex.split(cmd);assert len(argv)==6 and argv[-1]==expression
    ast.parse(argv[-1]);assert zlib.decompress(base64.b85decode(blob))==code.encode()
    (E/'render_check_v1.json').write_text(json.dumps(dict(command_bytes=len(cmd.encode()),maximum=2048,static_compile_pass=True,automatic_retry=False)),encoding='utf-8')
    assert len(cmd.encode())<=2048,'bounded short installation call'
    if sys.argv[1:] == ['--static-only']:
        print(json.dumps(dict(status='STATIC_READY',command_bytes=len(cmd.encode()))));return
    r=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','30','--',cmd],capture_output=True,timeout=40)
    v=dict(returncode=r.returncode,stdout=r.stdout.decode('utf-8','replace'),stderr=r.stderr.decode('utf-8','replace'),automatic_retry=False)
    (E/'installation_transport_v1.json').write_text(json.dumps(v,indent=2),encoding='utf-8')
    assert r.returncode==0,'failed: stop, preserve evidence, no retry'
    got=json.loads(v['stdout'].splitlines()[-1]);assert got['status']=='EXACT11_NONOVERWRITE_INSTALLATION_AND_IMMEDIATE_READBACK_PASS'
    assert sorted(got['files'],key=lambda x:x['path'])==sorted([dict(path=x['target'],bytes=x['bytes'],sha256=x['sha256']) for x in m['files']],key=lambda x:x['path'])
    (E/'installation_receipt_v1.json').write_text(json.dumps(got,indent=2),encoding='utf-8')
    print(json.dumps(dict(status=got['status'],installed_files=11,created_directories=2,model_calls=0,formal_post_installation_audit_done=False)))

if __name__=='__main__':main()
