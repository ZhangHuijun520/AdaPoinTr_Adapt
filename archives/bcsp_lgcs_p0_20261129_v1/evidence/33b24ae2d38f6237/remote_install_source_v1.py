import os,socket,sys,hashlib,json,tarfile,time
from pathlib import Path
from datetime import datetime
r={'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_p2_20261124_v1/oasg_p2_worker_v1.py', 'bytes': 13035, 'sha256': '1622238a71861c842617733c9d5e1c47a1bb22b02491f0e0a48369997d651dfb'};p=Path(r['path']);b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'] and p.resolve()==p
s=dict(__name__='lgcs_install_helpers');exec(compile(b,str(p),'exec'),s);clean=s['clean'];exact=s['exact']
p=exact({'path': '/home/jovyan/LGCS_P0_first2_native6_iu955s_transport_v1.tar.gz', 'bytes': 764019, 'sha256': '755b7a684b0be7747e3e95fcd787b8cb94983a5ecedf5d287003f948802c159f'})
assert Path(str(p)+'.sha256').read_text().strip()=='755b7a684b0be7747e3e95fcd787b8cb94983a5ecedf5d287003f948802c159f'+'  '+p.name
assert Path(str(p)+'.size').read_text().strip()==str(764019)
with tarfile.open(p,'r:gz') as t:
 members=t.getmembers();assert len(members)==11 and len({x.name for x in members})==11
 raw={}
 for x in members:
  assert x.isfile() and not x.issym() and not x.islnk() and x.size<=2000000
  assert not x.name.startswith('/') and '..' not in Path(x.name).parts
  raw[x.name]=t.extractfile(x).read()
qb=raw['LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json'];assert hashlib.sha256(qb).hexdigest()=='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0';q=json.loads(qb)
i=q['identity'];assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
root=clean(q['install_root']);assert str(root)=='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1'
expected={str(Path(r['path']).relative_to(root)):r for r in q['payload_assets']}
expected['LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json']=dict(path=str(root/'LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json'),bytes=len(qb),sha256='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0')
assert len(expected)==11 and set(raw)==set(expected)
dirs=[root,root/'raw']
for s in dirs+[clean(r['path']) for r in expected.values()]+[clean(q['output']),clean(q['launcher_evidence_root'])]+[clean(q['controls'][k]) for k in ('authorization','runtime')]:assert not os.path.lexists(s),str(s)
for s in (root.parent,Path(q['output']).parent):assert s.resolve(strict=True)==s and s.is_dir() and os.access(s,os.W_OK|os.X_OK)
for name,r in expected.items():
 assert str(root/name)==r['path'] and len(raw[name])==r['bytes'] and hashlib.sha256(raw[name]).hexdigest()==r['sha256']
for r in q['reused_assets']:exact(r)
lim=q['resources'];s['resources'](dict(identity=i,resources=lim),Path(q['output']),initial=True)
v=os.statvfs(root.parent);assert v.f_bavail*v.f_frsize>=lim['minimum_disk_bytes']+sum(len(b) for b in raw.values())
assert time.time()+lim['wall_seconds']<=datetime.fromisoformat(q['deadline']).timestamp()
print(json.dumps(dict(stage='ALL_PREWRITE_CHECKS_PASS',files=11,reused_assets=57)),flush=True)
for s in dirs:s.mkdir()
done=[]
for name in sorted(expected):
 r=expected[name];target=clean(r['path'])
 with target.open('xb') as f:f.write(raw[name]);f.flush();os.fsync(f.fileno())
 exact(r);done.append(r)
assert len(done)==11
print(json.dumps(dict(status='EXACT11_NONOVERWRITE_INSTALLATION_AND_IMMEDIATE_READBACK_PASS',files=done,directories=[str(s) for s in dirs],request_sha256='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0',model_calls=0,execution_authorized=False)),flush=True)
