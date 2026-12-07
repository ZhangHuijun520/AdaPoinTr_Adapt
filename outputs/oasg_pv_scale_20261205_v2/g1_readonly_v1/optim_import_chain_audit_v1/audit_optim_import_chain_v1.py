"""Audit the reachable SAP imports from the fixed source archive without importing SAP."""
import ast
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parent/"offline_bundle_preparation_v1/sources/SAP-a094733f127b9be888aa8728d41cca3dd9b36394.tar.gz"


def imports(tree):
    def visit(node, context):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            yield node, context
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            context = "deferred_function"
        if isinstance(node, ast.If) and ast.unparse(node.test) in ("__name__ == '__main__'", "'__main__' == __name__"):
            for child in node.body:
                yield from visit(child, "main_guard")
            for child in node.orelse:
                yield from visit(child, context)
            return
        for child in ast.iter_child_nodes(node):
            yield from visit(child, context)
    yield from visit(tree, "import_time")


def dynamic_calls(tree):
    return [dict(line=n.lineno, expression=ast.unparse(n)) for n in ast.walk(tree)
            if isinstance(n, ast.Call) and
            (ast.unparse(n.func).split(".")[-1] in ("import_module", "__import__", "exec", "eval"))]


def main():
    frozen = json.loads((HERE/"remote_source_and_module_inventory_v1.json").read_bytes())
    files = frozen["sources"]
    blob = ARCHIVE.read_bytes()
    expected = "fe0bbb12116a733c1170a3fbd040264b83ce0707e18a9c3f28a0fa87313aba50"
    assert hashlib.sha256(blob).hexdigest() == expected
    sources = {}
    with tarfile.open(ARCHIVE) as tar:
        for member in tar:
            rel = member.name.partition("/")[2]
            if rel in files:
                content = tar.extractfile(member).read()
                assert hashlib.sha256(content).hexdigest() == files[rel], rel
                sources[rel] = ast.parse(content, filename=rel)
    assert sources.keys() == files.keys()
    def local(name):
        base = name.replace(".", "/")
        for p in (base+"/__init__.py", base+".py"):
            if p in sources:
                return p
    rows = {}
    external = defaultdict(list)
    seen = set()
    queue = deque(["optim.py"])
    deferred = []
    while queue:
        path = queue.popleft()
        if path in seen:
            continue
        seen.add(path)
        tree = sources[path]
        direct = []
        outgoing = set()
        for node, context in imports(tree):
            if isinstance(node, ast.Import):
                names = [x.name for x in node.names]
            else:
                assert node.level == 0
                names = [node.module] + [f"{node.module}.{x.name}" for x in node.names
                                         if local(f"{node.module}.{x.name}")]
            rec = dict(site=f"{path}:{node.lineno}", statement=ast.unparse(node), context=context)
            if context != "import_time":
                deferred.append(rec)
                continue
            direct.append(rec)
            for name in names:
                root = name.split(".")[0]
                if root == "src":
                    dest = local(name)
                    assert dest, name
                    outgoing.add(dest)
                    parts = name.split(".")
                    for k in range(1, len(parts)):
                        parent = local(".".join(parts[:k]))
                        if parent:
                            outgoing.add(parent)
                elif root not in sys.stdlib_module_names:
                    external[root].append(rec)
        queue.extend(sorted(outgoing))
        rows[path] = dict(import_sites=direct, local_edges=sorted(outgoing), dynamic_calls=dynamic_calls(tree))
    assert set(external) <= set(frozen["environment"])
    missing = sorted(k for k in external if not frozen["environment"][k][1])
    assert missing == ["ipdb"]
    report = dict(status="BOUNDED_STATIC_IMPORT_CHAIN_AUDIT",source_commit="a094733f127b9be888aa8728d41cca3dd9b36394",
                  source_archive_sha256=expected,matched_source_files=len(files),
                  reachable_files=rows,reachability_count=len(rows),deferred_import_sites=deferred,
                  top_level_third_party_imports={k:dict(installed=frozen["environment"][k],sites=v)
                                                for k,v in sorted(external.items())},
                  missing_required_top_level=missing,untraversed_sap_files=sorted(set(files)-seen),
                  note="No import of SAP or third-party package was executed. Dynamic or deferred branches require execution evidence.",
                  remote_writes=0,remote_import_calls=0)
    with (HERE/"optim_import_chain_audit_v1.json").open("x", encoding="utf-8") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
    print(json.dumps(dict(matched=len(files), reachable=list(rows), external=list(external),
                          missing=missing, dynamic={k:v["dynamic_calls"] for k,v in rows.items() if v["dynamic_calls"]})))


if __name__ == "__main__":
    main()
