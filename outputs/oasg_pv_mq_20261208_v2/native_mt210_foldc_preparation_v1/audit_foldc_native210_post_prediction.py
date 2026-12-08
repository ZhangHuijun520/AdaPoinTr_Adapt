"""Read-only freeze audit of the Fold C dual-arm prediction artifacts."""

from collections import Counter
import json

import audit_foldc_native210_post_install as post_install
import dispatch_foldc_native210_once as dispatch
import freeze_foldc_native210_request as freeze
import install_foldc_native210_once as install
import pv_mq_foldc_native210_once as worker

LAUNCH_SHA = "3b9cb392df6d70f32f9459337df011da3edc98cf1756e2553c698dfe3aad2513"


def terminal(mapping, launch):
    return freeze.remote(f"""
import hashlib,json,os,socket,stat
from pathlib import Path
p=Path({launch["output"]!r})
assert socket.gethostname()=={mapping['hostname']!r} and p.resolve(strict=True)==p
proc=Path('/proc/{launch['pid']}/stat')
try: state=proc.read_text().rsplit(')',1)[1].split()[0]
except FileNotFoundError: state=None
assert state in (None,'Z')
names=['completion.json','predictions.tar.gz.sha256','prediction_manifest.json','predictions.tar.gz']
pins={{}}
for name in names:
 f=p/name
 assert stat.S_ISREG(f.lstat().st_mode)
 h=hashlib.sha256()
 with f.open('rb') as b:
  for block in iter(lambda:b.read(1048576),b''):h.update(block)
 pins[name]=dict(sha256=h.hexdigest(),bytes=f.stat().st_size)
assert (p/names[1]).read_text().split()==[pins[names[3]]['sha256'],names[3]]
assert {{x.name for x in p.iterdir()}}==set(names+['tmp','cache','triton','mpl','hf','predictions'])
assert all(not list((p/x).iterdir()) for x in ('tmp','cache','triton','mpl','hf'))
print(json.dumps(dict(files=pins,completion=json.loads((p/names[0]).read_bytes()),process_state=state)))
""")


def members(archive, manifest):
    return freeze.remote(f"""
import json,hashlib,tarfile,stat
from pathlib import Path
p=Path({worker.OUTPUT.as_posix()!r})
a=p/'predictions.tar.gz'
assert a.stat().st_size=={archive['bytes']}
with a.open('rb') as f:
 h=hashlib.sha256()
 for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()=={archive['sha256']!r}
 f.seek(0)
 with tarfile.open(fileobj=f,mode='r:gz') as t:
  top=t.next()
  assert top.name=='prediction_manifest.json' and top.isfile() and top.size=={manifest['bytes']}
  raw=t.extractfile(top).read()
  assert hashlib.sha256(raw).hexdigest()=={manifest['sha256']!r} and raw==(p/top.name).read_bytes()
  expected=json.loads(raw)['rows']
  assert len(expected)==210
  results=[]
  for r in expected:
   i=t.next(); z=r['member']
   assert i is not None and i.isfile() and i.name==z['name'] and Path(i.name).name==i.name and i.size==z['bytes']<8000000
   d=t.extractfile(i).read()
   f2=p/'predictions'/i.name
   assert stat.S_ISREG(f2.lstat().st_mode) and d==f2.read_bytes()
   h2=hashlib.sha256(d).hexdigest()
   assert len(d)==i.size and h2==z['sha256']
   results.append([i.name,len(d),h2])
  assert t.next() is None and len({{r[0] for r in results}})==210
print(json.dumps(results,separators=(',',':')))
""")


def pairs(directory, scope_sha, manifest_sha):
    return freeze.remote(f"""
import hashlib,json,math,re
from pathlib import Path
p=Path({worker.OUTPUT.as_posix()!r})
s=Path({directory!r})/{freeze.SCOPE!r}
def sha(b):return hashlib.sha256(b).hexdigest()
raw=s.read_bytes()
assert sha(raw)=={scope_sha!r}
scope=json.loads(raw)
raw=(p/'prediction_manifest.json').read_bytes()
assert sha(raw)=={manifest_sha!r}
m=json.loads(raw)
inputs=scope['inputs']
assert len(inputs)==105 and len(m['rows'])==210 and len({{r['case_id'] for r in inputs}})==105
arms=('M8','T8')
pairs=[]
names=set()
peaks={{}}
trace={{'F':[1,256,384],'Z':[1,1024],'decoder':[1,256,384],**{{f'L{{i}}_sorted':[1,256,384] for i in range(8)}}}}
for i,r in enumerate(m['rows']):
 arm=arms[i//105]
 x=inputs[i%105]
 assert all(r[k]==x[k] for k in ('case_id','source_id','partial_array_sha256'))
 assert r['arm']==arm and r['input_sha256']==x['input']['sha256'] and r['rng_restored'] is True
 label=arm+'__'+r['case_id']
 assert r['member']['name']==label+'.npz'
 side=p/'predictions'/(label+'.json')
 assert json.loads(side.read_bytes())==r
 names.update((side.name,r['member']['name']))
 assert math.isfinite(r['instrumented_forward_seconds']) and r['instrumented_forward_seconds']>0
 t=r['trace']
 assert set(t)=={{*trace,'fc_input'}}
 assert all(v['dtype']=='float32' and re.fullmatch('[0-9a-f]{{64}}',v['sha256']) for v in t.values())
 assert all(t[k]['shape']==v for k,v in trace.items())
 old=peaks.setdefault(arm,[0,0])
 peaks[arm]=[max(old[0],r['memory_reserved_bytes']),max(old[1],r['host_rss_peak_bytes'])]
 if arm=='M8':pairs.append([r['case_id'],r['source_id'],r['input_sha256'],r['partial_array_sha256']])
assert {{x.name for x in (p/'predictions').iterdir()}}==names and len(names)==420
print(json.dumps(dict(pairs=pairs,counts=m['counts'],peaks=peaks,sidecars=210,restored=210),separators=(',',':')))
""")


def main():
    transport, prefix = install.HERE, install.PREFIX
    mapping = freeze.frozen(transport / (prefix + "install_mapping_v1.json"), install.MAP_SHA)
    freeze.frozen(transport / (prefix + "independent_post_install_audit_v1.json"), dispatch.AUDIT_SHA)
    launch = freeze.frozen(transport / (prefix + "single_launch_receipt_v1.json"), LAUNCH_SHA)
    request = freeze.frozen(freeze.HERE / worker.REQUEST, dispatch.REQUEST_SHA)
    scope_sha = request["payload"][freeze.SCOPE]["sha256"]
    scope = freeze.frozen(freeze.HERE / freeze.SCOPE, scope_sha)
    worker.need(launch["request_sha256"] == mapping["request_sha256"] == dispatch.REQUEST_SHA
                and launch["output"] == request["output"] and launch["attempts_started"] == 1
                and launch["independent_post_install_audit_sha256"] == dispatch.AUDIT_SHA
                and launch["automatic_retry"] is False, "single launch lineage")
    observation = terminal(mapping, launch)
    done = observation["completion"]
    archive = observation["files"]["predictions.tar.gz"]
    manifest = observation["files"]["prediction_manifest.json"]
    worker.need(done["status"] == "COMPLETE_PENDING_READONLY_AUDIT"
                and done["request_sha256"] == dispatch.REQUEST_SHA and done["counts"] == request["counts"]
                and done["attempted_forwards"] == done["committed"] == 210 and done["archived_member_count"] == 211
                and done["archive"] == archive and done["manifest_sha256"] == manifest["sha256"], "terminal contract")
    worker.need(done["rng_restored"] is True and set(done["arms"]) == set(worker.ARMS)
                and done["readiness"]["input_count"] == 105
                and all(done["readiness"]["gpu"][key] == val for key, val in request["device"].items()),
                "run-level RNG and readiness")
    for arm, proof in done["arms"].items():
        worker.need(proof["state_before"] == proof["state_after"] == request["checkpoints"][arm]["state_sha256"]
                    and proof["gradients_absent"] is True and proof["rng_restored"] is True, f"{arm} state/RNG")
    ledger = members(archive, manifest)
    detail = pairs(request["stage"], scope_sha, manifest["sha256"])
    expected = [[r["case_id"], r["source_id"], r["input"]["sha256"], r["partial_array_sha256"]] for r in scope["inputs"]]
    worker.need(detail["pairs"] == expected and detail["counts"] == done["counts"]
                and detail["restored"] == detail["sidecars"] == 210, "pair identity and sidecars")
    names = [f"{arm}__{r[0]}.npz" for arm in worker.ARMS for r in expected]
    worker.need([r[0] for r in ledger] == names, "ordered archive membership")
    sources = Counter(r[1] for r in expected)
    worker.need(len(sources) == 21 and set(sources.values()) == {5}, "source coverage")
    for arm, (reserved, rss) in detail["peaks"].items():
        worker.need(reserved <= request["limits"]["peak_reserved_bytes"]
                    and rss <= request["limits"]["max_rss_bytes"], f"{arm} run resource guard")
    result = dict(
        status="PV_MQ_MT_C_NATIVE210_FORMAL_READONLY_FREEZE_AUDIT_PASS",
        request_sha256=dispatch.REQUEST_SHA, launch_receipt_sha256=LAUNCH_SHA,
        installation_audit_sha256=dispatch.AUDIT_SHA, audited_scope_sha256=scope_sha,
        observation=observation, paired_cases=len(expected), cases_by_source=dict(sources),
        verified_archive_members=1 + len(ledger), verified_rng_rows=detail["restored"],
        peaks=detail["peaks"], archive_members=[dict(name="prediction_manifest.json", **manifest)]
        + [dict(name=n, bytes=b, sha256=h) for n, b, h in ledger],
        assessment_scope="Saved state fingerprints and recorded RNG restore assertions; no new inference.",
        remote_writes=0, forward_calls_added=0,
    )
    out = freeze.HERE / "PV_MQ_MT_C_native210_formal_freeze_audit_v1.json"
    worker.emit(out, result)
    print(json.dumps(dict(receipt_sha256=worker.file_hash(out), archive=archive,
                          members=result["verified_archive_members"], case_pairs=len(expected))))


if __name__ == "__main__":
    main()
