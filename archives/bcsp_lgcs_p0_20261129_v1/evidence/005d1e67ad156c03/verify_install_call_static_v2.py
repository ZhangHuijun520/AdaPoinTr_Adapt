"""Static AST, namespace-lifetime and shell roundtrip checks; no remote call."""
from pathlib import Path
import ast
import base64
import hashlib
import json
import shlex
import zlib

D=Path(__file__).resolve().parent
E=D/'install_call_revision_review_v3'
E.mkdir(exist_ok=False)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_bytes())
before=D/'authorized_installation_v1/remote_install_source_v1.py'
after=D/'install_static_preview_v6/remote_install_source_v1.py'
old=ast.parse(before.read_bytes());new=ast.parse(after.read_bytes())
compile(new,str(after),'exec')
class NormalizeNamespace(ast.NodeTransformer):
    def visit_Name(self,node):
        if node.id=='ns':node.id='s'
        return node
normalized=NormalizeNamespace().visit(ast.parse(after.read_bytes()))
assert ast.dump(old,include_attributes=False)==ast.dump(normalized,include_attributes=False)
stores=[n for n in ast.walk(new) if isinstance(n,ast.Name) and n.id=='ns' and isinstance(n.ctx,ast.Store)]
assert len(stores)==1
loads=[n for n in ast.walk(new) if isinstance(n,ast.Name) and n.id=='ns' and isinstance(n.ctx,ast.Load)]
assert len(loads)==4  # exec globals, clean, exact, resources
assert not any(isinstance(n,(ast.For,ast.comprehension)) and any(isinstance(x,ast.Name) and x.id=='ns' for x in ast.walk(n.target)) for n in ast.walk(new))
source=after.read_text(encoding='utf-8')
assert source.index("ns['resources']")<source.index('for s in dirs:s.mkdir()')
assert source.index("for r in q['reused_assets']:exact(r)")<source.index('for s in dirs:s.mkdir()')
assert "target.open('xb')" in source and 'extractall' not in source and 'os.remove' not in source
mapping=D/'transport_iu955s_v1/LGCS_P0_first2_native6_iu955s_install_mapping_v1.json'
assert sha(mapping)=='48a24ffb077cec0001ad13d6f931db0eab4ea800bf43faa2be98bb7f9bae84ed'
m=load(mapping)
request=D/'final_freeze_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json'
assert sha(request)==m['request_sha256']=='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0'
archive=D/'transport_iu955s_v1'/Path(m['upload']['path']).name
assert sha(archive)==m['upload']['sha256']=='755b7a684b0be7747e3e95fcd787b8cb94983a5ecedf5d287003f948802c159f'
payload=load(D/'final_freeze_v1/pending_payload_sources_v1.json')
for r in payload['files']:
    p=Path(r['local']['path']);assert p.stat().st_size==r['local']['bytes'] and sha(p)==r['local']['sha256']
# Installer compresses the rendered source string with LF; the saved Windows
# evidence file may use CRLF. Compare semantic source string, not file newline bytes.
rendered=source.encode('utf-8')
blob=base64.b85encode(zlib.compress(rendered,9)).decode()
expression='exec(__import__("zlib").decompress(__import__("base64").b85decode("'+blob+'")))'
assert "'" not in expression
command=m['identity']['python_realpath']+" -I -S -B -c '"+expression+"'"
argv=shlex.split(command);assert len(argv)==6 and argv[-1]==expression
assert zlib.decompress(base64.b85decode(blob))==rendered
compile(expression,'<LGCS-short-expression>','exec')
assert len(command.encode())==2031<=2048
for p in (D/'install_exact11_once_v1.py',D/'install_exact11_once_v2.py'):
    ast.parse(p.read_bytes())
receipt=dict(status='INSTALL_CALL_V2_STATIC_REVIEW_PASS_NO_REMOTE_RETRY',checks=dict(rendered_remote_compiles=True,only_remote_AST_change='helper dictionary variable s -> ns; loop variables unchanged',helper_namespace_assignments=1,helper_namespace_consumers=4,no_loop_overwrites_helper=True,all_prewrite_guards_AST_unchanged=True,prewrite_resource_and57_asset_checks_preserved=True,exclusive_file_creation_preserved=True,shell_POSIX_roundtrip=True,compressed_roundtrip=True,short_call_bytes=2031,short_call_max_bytes=2048,all11_local_payload_hashes_unchanged=True,request_archive_mapping_unchanged=True),failed_state_audit=load(D/'failed_install_readonly_audit_v1/failed_state_audit_receipt_v1.json'),files=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p)) for p in (before,after,D/'install_exact11_once_v1.py',D/'install_exact11_once_v2.py',request,archive,mapping)],old_failure_preserved=True,scientific_or_model_change=False,installation_attempts_this_revision=0,server_writes_this_revision=0,new_installation_attempt_authorized=False,execution_authorized=False,model_calls=0)
(E/'static_revision_receipt_v2.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps(dict(status=receipt['status'],command_bytes=2031,all_guards_unchanged=True,server_operations=0)))
