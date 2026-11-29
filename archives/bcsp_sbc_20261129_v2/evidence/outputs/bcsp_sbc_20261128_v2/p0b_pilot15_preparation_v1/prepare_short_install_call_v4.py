"""Local-only render of staged short calls; never contacts the server."""
from pathlib import Path
import ast,base64,hashlib,json,zlib
HERE=Path(__file__).resolve().parent
OUT=HERE/'short_install_call_v4'
old=(HERE/'installation_attempt_v1/remote_install_once_v1.py').read_text()
common=old[:old.index("parent=q['parent'];refs={}")]
assets=old[old.index("parent=q['parent'];refs={}"):old.index('def before():')]
before=old[old.index('def before():'):old.index('resources=before();')]
write=old[old.index('os.mkdir(root,0o755);'):]
# All phases pin the same original uploaded bytes and exact request.
tiny=common[:common.index('data={}')] + '''
with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile(REQNAME).read(131073)
assert hashlib.sha256(raw).hexdigest()==REQSHA
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
'''
# Substitute already frozen literal values only; no scientific or request changes.
m=json.loads((HERE/'transport_mt93wz_v1/SBC_P0b_pilot15_mt93wz_install_mapping_v1.json').read_bytes())
tiny=tiny.replace('REQNAME',repr(Path(m['files'][-1]['member']).name)).replace('REQSHA',repr(m['request_sha256']))
# For absence/resource checks the request alone provides all21 exact target records.
targets="files=list(q['bindings'].values())+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0])]\n"
resource_before=before.replace("+sum(map(len,data.values()))",'+131072*21')
# Compact receipts only; all assertions, resource tests and writes stay present.
resource_before=resource_before.replace("return dict(gpu_used_MiB=int(a[4]),gpu_free_MiB=int(a[5]),disk_free_bytes=free,rss_bytes=rss)","return [int(a[4]),int(a[5]),free,rss]")
write=write[:write.rindex('print(json.dumps(')]+"print(json.dumps([21,2,REQSHA]),flush=True)\n"
write=write.replace('REQSHA',repr(m['request_sha256']))
# A verifies all69 dependencies. B verifies every new target and original resource guards.
# C rereads the same frozen archive, verifies all21 member bytes, rechecks absence/parents,
# and uses only exclusive mkdir/open operations; it executes no project code.
check_absent='''
for parent in (root.parent,clean(q['output']).parent):
 assert parent.resolve(strict=True)==parent and parent.is_dir() and os.access(parent,os.W_OK|os.X_OK)
for target in [root,root/'labels',clean(q['output'])]+[clean(x['path']) for x in files]+[clean(x) for x in q['control_paths'][1:]]:
 assert not os.path.lexists(target),str(target)
'''
phases={
 'A_reused69_readonly':tiny+assets,
 'B_targets_resources_readonly':tiny+targets+resource_before+"print(json.dumps(dict(stage='all_prewrite_conditions_pass',resources=before())),flush=True)\n",
 'C_exclusive_install_once':common+check_absent+write,
}
OUT.mkdir(exist_ok=False)
records=[]
for name,code in phases.items():
 code=code.replace(',io,stat,',',')
 if name!='B_targets_resources_readonly':code=code.replace(',subprocess','')
 code=code.replace("dict(stage='all_prewrite_conditions_pass',resources=before())","before()")
 ast.parse(code);p=OUT/(name+'.py');p.open('x',encoding='utf-8',newline='\n').write(code)
 enc=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd=m['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+enc+'\')))"'
 records.append(dict(phase=name,path=str(p.resolve()),sha256=hashlib.sha256(code.encode()).hexdigest(),command_bytes=len(cmd.encode()),command=cmd))
(OUT/'rendered_calls_v2.json').open('x',encoding='utf-8').write(json.dumps(records,indent=2))
print(json.dumps([{k:r[k] for k in ('phase','command_bytes')} for r in records]))
