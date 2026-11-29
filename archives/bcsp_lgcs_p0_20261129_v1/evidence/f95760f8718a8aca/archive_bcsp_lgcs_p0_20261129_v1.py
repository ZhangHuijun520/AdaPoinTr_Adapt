"""Archive actual LGCS-P0 artifacts locally and stage a text-only public snapshot.

No server access, deletion, model call, or Git operation. Every copy/member verified.
"""
from pathlib import Path
import gzip
import hashlib
import io
import json
import shutil
import tarfile

ROOT=Path(__file__).resolve().parents[1]
B=ROOT/'outputs/bcsp_lgcs_p0_20261129_v2'
BACKUP=Path('E:/ResearchBackups/AdaPoinTr/BCSP_LGCS_P0/2026-11-29_archive_v1')
PUB=ROOT/'outputs/p1pub/archives/bcsp_lgcs_p0_20261129_v1'
REPORT=ROOT/'outputs/Cranial_BCSP_FullMamba_BCSP_LGCS_P0_完整实验报告_zh_2026-11-29_v1.md'
PLAN=ROOT/'outputs/BCSP-LGCS-P0_薄层表面邻域与实际聚合支持保真度审查_正式实验计划_2026-11-29_v2.md'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def rec(p):return dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p))
def load(p):return json.loads(p.read_bytes())
def put(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
def copy_exact(src,dst):
    assert src.is_file() and not src.is_symlink() and not dst.exists()
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst)
    assert src.stat().st_size==dst.stat().st_size and sha(src)==sha(dst)

def main():
    assert not BACKUP.exists() and not PUB.exists()
    # Closed and audited, with all pre-existing closure evidence unchanged.
    close=load(B/'closure_v1/LGCS_P0_formal_closure_record_v1.json')
    assert close['status']=='CLOSED_P0_REFERENCE_INSUFFICIENT_NO_ADVANCE'
    for r in load(B/'closure_v1/closure_hash_index_v1.json')['files']:
        assert rec(Path(r['path']))==r
    files={}
    def include(p,member):
        assert p.is_file() and not p.is_symlink() and '..' not in Path(member).parts
        assert member not in files
        files[member]=p
    for p in sorted(B.rglob('*')):
        if p.is_file():include(p,'experiment/'+p.relative_to(B).as_posix())
    include(REPORT,'documents/'+REPORT.name);include(PLAN,'documents/'+PLAN.name)
    review=ROOT/'outputs/bcsp_lgcs_p0_plan_review_20261129_v2'
    for p in sorted(review.iterdir()):
        if p.is_file():include(p,'plan_review/'+p.name)
    # Exact inherited model sources/configuration, not entire old experiment trees.
    p0=load(B/'p0a_local_readonly_v1/P0a_local_readonly_receipt_v1.json')
    dependency=[]
    for row in p0['source_bindings']:
        p=Path(row['path']);assert rec(p)=={k:row[k] for k in ('path','bytes','sha256')}
        member='inherited_sources/implementation/'+row['key']+p.suffix
        include(p,member);dependency.append(dict(remote_path=row['remote_path'],archived_member=member,bytes=row['bytes'],sha256=row['sha256']))
    parent=load(ROOT/'outputs/bcsp_oasg_20261124_v1/seed2_training_v1/OASG_seed2_A_D_training_execution_request_v1.json')
    mapping=load(ROOT/'outputs/p1pub/archives/bcsp_ejtc_20261128_v1/dependency_source_mapping_v1.json')
    lookup={x['remote_path']:ROOT/x['archived_path'] for x in mapping}
    scopepath=lookup[parent['parent_scope']['path']]
    assert sha(scopepath)==parent['parent_scope']['sha256']
    scope=load(scopepath)
    for row in scope['bindings']['candidate']+scope['bindings']['isolated_model_project_sources']:
        rel=row.get('relative_target',row.get('relative_path'))
        remote=parent['model_root']+'/'+rel
        candidates=[lookup[remote]] if remote in lookup else []
        candidates+=[Path(row['path'])]
        p=next((x for x in candidates if x.is_file() and x.stat().st_size==row['bytes'] and sha(x)==row['sha256']),None)
        assert p is not None,remote
        member='inherited_sources/project/'+rel
        include(p,member);dependency.append(dict(remote_path=remote,archived_member=member,bytes=row['bytes'],sha256=row['sha256']))
    for key in ('static_config','fold','point_manifest','training_order','sampler','raw_reader'):
        row=p0[key];p=Path(row['path']);assert rec(p)==row
        include(p,'inherited_sources/metadata/'+key+p.suffix)
    include(scopepath,'inherited_sources/metadata/frozen_scope_v3.json')
    support=ROOT/'outputs/bcsp_oasg_20261124_v1/p2_final_request_v1/oasg_p2_worker_v1.py'
    assert sha(support)==parent['p2_support']['sha256']
    include(support,'inherited_sources/implementation/oasg_resource_support.py')
    base=lookup[parent['model_root']+'/base_model.yaml'];assert sha(base)==scope['bindings']['base_config']['sha256']
    include(base,'inherited_sources/project/base_model.yaml')
    include(Path(__file__).resolve(),'archive_builder/archive_bcsp_lgcs_p0_20261129_v1.py')
    BACKUP.mkdir(parents=True);PUB.mkdir(parents=True)
    # Standalone local copy of the sole donor relevant to this diagnostic.
    donor=p0['donor'];donor_src=Path(donor['path']);assert rec(donor_src)==donor
    ckdir=BACKUP/'checkpoints';ckdir.mkdir()
    ck=ckdir/donor_src.name;copy_exact(donor_src,ck)
    ckreceipt=dict(status='INHERITED_OASG_DONOR_COPIED_AND_FULL_SHA256_VERIFIED',new_LGCS_checkpoint_created=False,new_training=False,checkpoint_count=1,original=donor,backup=rec(ck),role='Frozen OASG A_D seed2026112102 epoch99 step3900 used by LGCS-P0; no new model learned.',uploaded_to_GitHub=False)
    put(BACKUP/'checkpoint_backup_receipt_v1.json',ckreceipt)
    (ckdir/'SHA256SUMS').write_text(sha(ck)+'  '+ck.name+'\n',encoding='ascii')
    manifest=[dict(member=name,source=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p)) for name,p in sorted(files.items())]
    put(BACKUP/'code_results_member_manifest_v1.json',dict(files=manifest,count=len(manifest),uncompressed_bytes=sum(x['bytes'] for x in manifest),checkpoints_inside_archive=False))
    archive=BACKUP/'BCSP_LGCS_P0_code_results_20261129_v1.tar.gz'
    with archive.open('xb') as f:
        with gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as gz:
            with tarfile.open(fileobj=gz,mode='w',format=tarfile.PAX_FORMAT) as t:
                for row in manifest:
                    p=files[row['member']];b=p.read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
                    info=tarfile.TarInfo(row['member']);info.size=len(b);info.mode=0o644;info.mtime=0;info.uid=info.gid=0
                    t.addfile(info,io.BytesIO(b))
    with tarfile.open(archive,'r:gz') as t:
        members=t.getmembers();assert len(members)==len(manifest)
        for member,row in zip(members,manifest):
            assert member.name==row['member'] and member.isfile() and not member.issym() and not member.islnk()
            b=t.extractfile(member).read();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
    ar=rec(archive)
    (BACKUP/(archive.name+'.sha256')).write_text(ar['sha256']+'  '+archive.name+'\n',encoding='ascii')
    (BACKUP/(archive.name+'.size')).write_text(str(ar['bytes'])+'\n',encoding='ascii')
    localreceipt=dict(status='FULL_LOCAL_CODE_RESULTS_ARCHIVE_ALL_MEMBERS_VERIFIED',archive=ar,member_count=len(manifest),uncompressed_bytes=sum(x['bytes'] for x in manifest),all_members_reopened_and_hashed=True,all_original_files_preserved=True,checkpoint_backup_receipt=rec(BACKUP/'checkpoint_backup_receipt_v1.json'),experiment_status=close['status'],model_calls_during_archive=0,server_operations=0)
    put(BACKUP/'local_archive_receipt_v1.json',localreceipt)
    # Publish only text, preserving original contents and reversible source mapping.
    allow={'.py','.json','.md','.yaml','.yml','.jsonl','.txt','.log','.sha256','.size','.csv','.tsv'}
    public=[];excluded=[]
    for row in manifest:
        src=files[row['member']]
        if src.suffix.lower() not in allow:
            excluded.append(row);continue
        # Bound Windows path lengths independently of historical directory depth.
        name=src.name
        if len(name)>72:name=name[:48]+'_'+hashlib.sha256(name.encode()).hexdigest()[:12]+src.suffix
        target=PUB/'evidence'/hashlib.sha256(row['member'].encode()).hexdigest()[:16]/name
        copy_exact(src,target)
        public.append(dict(original_member=row['member'],published_path=target.relative_to(PUB).as_posix(),bytes=row['bytes'],sha256=row['sha256']))
    for src,name in [(REPORT,'完整实验报告_zh_v1.md'),(PLAN,'正式实验计划_v2.md')]:
        copy_exact(src,PUB/'docs'/name)
    pubdeps=[]
    bymember={r['original_member']:r['published_path'] for r in public}
    for r in dependency:pubdeps.append(dict(r,published_path=bymember[r['archived_member']]))
    put(PUB/'dependency_source_mapping_v1.json',pubdeps)
    put(PUB/'public_binary_exclusions_v1.json',dict(files=excluded,checkpoint_never_staged=True,raw_NRRD_prediction_arrays_traces_and_transport_not_published=True,full_local_archive=ar,public_is_explicit_text_subset=True))
    put(PUB/'local_archive_receipt_v1.json',localreceipt)
    put(PUB/'checkpoint_backup_receipt_v1.json',ckreceipt)
    (PUB/'.gitattributes').write_text('* -text\n',encoding='ascii')
    (PUB/'README.md').write_text('''# Cranial-BCSP-FullMamba · BCSP-LGCS-P0

Frozen code/results archive, 2026-11-29. **Closed for insufficient reference adjudicability; no advance to the remaining cases or training.**

Two fixed Fold D training cases, six complete Native forwards, zero loss/backward/optimizer steps. D-row replay and recorded observation identity passed. H_bone proxy edges:8.2601%/18.8078%; reference-known edges:68.5498%/76.4144%, below the preregistered90% requirement. Topology unknown dominates. This does not establish harmful feature mixing, completion improvement, or a negative result for Mamba.

The main report is [完整实验报告](docs/完整实验报告_zh_v1.md); the confirmed protocol is [正式实验计划v2](docs/正式实验计划_v2.md).

Includes isolated source, artificial CPU validation, frozen request, installation failure/correction, formal audits, six-call records, two-case descriptive results and bounded unknown-cause review. Exact source paths are reversibly mapped in `public_manifest_v1.json`; inherited code is mapped in `dependency_source_mapping_v1.json`. Environment-specific historical paths and authorization records are evidence only; they authorize no rerun.

Evidence limits: baseline Q/P was not separately serialized; baseline equality relies on frozen runtime assertions. Observed1/2 are independently verified. Only128 fixed centers retain full prepool z; all-center max/tie statistics were retained locally. Resource peaks are sampled records. Reference subreason witnesses were not saved, and complete science gates were not executed. A13/B15, real direction-null analysis, training and extra model calls were not run.

No checkpoint, raw D/G volume, binary trace/array or transport archive is published. The complete archive and one inherited OASG donor checkpoint have separately verified local backups. No new LGCS checkpoint was trained. Public exclusion and backup receipts are included.
''',encoding='utf-8')
    put(PUB/'public_manifest_v1.json',dict(status='PUBLIC_TEXT_SUBSET_ALL_COPIES_HASH_VERIFIED',files=public,count=len(public),excluded_binary_files=len(excluded),local_archive=ar,source_members_reversible=True))
    # Verify no binary payload accidentally entered public tree and freeze publication contents.
    published=[]
    for p in sorted(PUB.rglob('*')):
        if p.is_file():
            assert p.suffix.lower() not in {'.pth','.pt','.npz','.npy','.nrrd','.gz','.so','.whl','.pyc'}
            published.append(dict(path=p.relative_to(PUB).as_posix(),bytes=p.stat().st_size,sha256=sha(p)))
    put(PUB/'publication_hash_index_v1.json',dict(files=published,includes_self=False))
    put(BACKUP/'public_snapshot_verification_receipt_v1.json',dict(status='PUBLIC_SNAPSHOT_PREPARED_AND_HASH_VERIFIED',root=str(PUB),files_including_index=len(published)+1,publication_hash_index=rec(PUB/'publication_hash_index_v1.json'),GitHub_push_completed=False))
    print(json.dumps(dict(status='LOCAL_ARCHIVE_CHECKPOINT_AND_PUBLIC_SNAPSHOT_VERIFIED',archive=ar,archive_members=len(manifest),checkpoint=rec(ck),public_files=len(published)+1,excluded_binary_files=len(excluded),server_operations=0)))

if __name__=='__main__':main()
