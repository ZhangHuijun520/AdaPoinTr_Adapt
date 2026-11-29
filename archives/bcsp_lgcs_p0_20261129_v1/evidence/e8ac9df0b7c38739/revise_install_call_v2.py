"""Local-only exact call-variable correction. Frozen request/payload unchanged."""
from pathlib import Path
import ast
import hashlib
import json

D=Path(__file__).resolve().parent
old=(D/'install_exact11_once_v1.py').read_text(encoding='utf-8')
replacements={
    'install_static_preview_v5':'install_static_preview_v6',
    "else 'authorized_installation_v1'":"else 'authorized_installation_v2'",
    "s=dict(__name__='lgcs_install_helpers');exec(compile(b,str(p),'exec'),s);clean=s['clean'];exact=s['exact']":"ns=dict(__name__='lgcs_install_helpers');exec(compile(b,str(p),'exec'),ns);clean=ns['clean'];exact=ns['exact']",
    "lim=q['resources'];s['resources']":"lim=q['resources'];ns['resources']",
}
new=old
for a,b in replacements.items():
    assert new.count(a)==1,(a,new.count(a))
    new=new.replace(a,b)
ast.parse(new)
with (D/'install_exact11_once_v2.py').open('x',encoding='utf-8') as f:f.write(new)
restored=new
for a,b in reversed(list(replacements.items())):
    assert restored.count(b)==1
    restored=restored.replace(b,a)
assert restored==old
print(json.dumps(dict(status='EXACT_LOCAL_CALL_CORRECTION_ONLY',replacement_sites=4,server_operations=0)))
