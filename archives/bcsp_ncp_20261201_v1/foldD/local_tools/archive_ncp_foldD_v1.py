"""Archive D-fold code and already local evidence without contacting the server."""
import hashlib
import json
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1'
NATIVE = BASE/'d_native525_preparation_v1'
BACKUP = Path('E:/ResearchBackups/AdaPoinTr/BCSP_NCP')
PRED = BACKUP/'2026-12-01_foldD_native_development_eval'
DEST = BACKUP/'2026-12-01_foldD_archive_v1'
ARMS = 'RSKT'


def digest(path):
    st = path.stat()
    with path.open('rb') as f:
        h = hashlib.file_digest(f, 'sha256').hexdigest()
    end = path.stat()
    if (st.st_size,st.st_mtime_ns,st.st_ino) != (end.st_size,end.st_mtime_ns,end.st_ino):
        raise ValueError(f'File changed: {path}')
    return dict(path=str(path),bytes=st.st_size,sha256=h)


def load(path):
    return json.loads(path.read_bytes())


def write(path, obj):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')


def main():
    q = load(next((NATIVE/'cpu_scoring_preparation_v1').glob('*execution_request_v1.json')))
    train = load(NATIVE/'NCP_D_four_arm_freeze_v1.json')['arms']
    assert set(train) == set(ARMS)
    selected = {}
    def include(p):
        p = p.resolve()
        assert p.is_file()
        selected[p.relative_to(ROOT).as_posix()] = p
    for folder in (NATIVE, *(BASE/a for a in ('r_d_preparation_v1','s_d_pair_preparation_v1',
                                            'k_d_pair_preparation_v1','t_d_pair_preparation_v1'))):
        for p in folder.rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc':
                include(p)
    for p in BASE.iterdir():
        if p.is_file():
            include(p)
    for name in ('audited_reference_index630_v1.json','formal_materialization_freeze_receipt_v1.json'):
        include(BASE/'reference550_materialization_preparation_v1/post_materialization_freeze_audit_v1'/name)
    for p in (ROOT/'local_tools').glob('*ncp*.py'):
        if any(s in p.name for s in ('d_native525','_rd','_sd_','_kd_','_td_','training','reference550','archive_ncp')):
            include(p)
    for k in ('scorer','metrics','diagnostic_core','protocol','protocol_time_boundary','bootstrap_indices','case_index'):
        rec = q[k]
        p = Path(rec['path'])
        assert digest(p) == rec
        include(p)
    for arm in ARMS:
        rec=train[arm]['audit']
        p=Path(rec['path'])
        assert digest(p)==rec
        assert load(p)['results']['outputs']['files']['ckpt-last.pth']['sha256']==train[arm]['checkpoint']['sha256']
    review = NATIVE/'cpu_scoring_preparation_v1/post_score_freeze_audit_v1/formal_post_score_freeze_receipt_v1.json'
    for r in load(review)['files']:
        assert digest(Path(r['path']))==r
    pred_audit=load(Path(q['prediction_freeze']['path']))
    for r in pred_audit['results']['archive']['download_files']:
        p=PRED/r['name']
        assert digest(p)==dict(path=str(p),bytes=r['bytes'],sha256=r['sha256'])
        selected['native_prediction/'+p.name]=p
    for n in ('formal_remote_post_prediction_freeze_audit_v1.json','local_download_verification_receipt_v1.json'):
        selected['native_prediction/'+n]=PRED/n
    assert digest(selected['native_prediction/formal_remote_post_prediction_freeze_audit_v1.json'])['sha256']==q['prediction_freeze']['sha256']
    assert digest(selected['native_prediction/local_download_verification_receipt_v1.json'])['sha256']==q['local_download_verification']['sha256']
    mother = Path('E:/ResearchBackups/AdaPoinTr/BCSP_OASG/2026-11-25_archive_v1/checkpoints/OASG_A_D_seed2026112102_epoch99_step3900.pth')
    mother_record=digest(mother)
    assert mother_record['sha256']==q['checkpoint_hashes']['N']
    members=[]
    DEST.mkdir()
    bundle=DEST/'NCP_FoldD_code_results_v1.tar.gz'
    with tarfile.open(bundle,'x:gz',compresslevel=4) as t:
        for n,p in sorted(selected.items()):
            r=digest(p)
            t.add(p,arcname=n,recursive=False)
            members.append(dict(name=n,bytes=r['bytes'],sha256=r['sha256']))
    with tarfile.open(bundle,'r:gz') as t:
        for member,expected in zip(t,members,strict=True):
            assert member.isfile() and (member.name,member.size)==(expected['name'],expected['bytes'])
            with t.extractfile(member) as f:
                assert hashlib.file_digest(f,'sha256').hexdigest()==expected['sha256']
    listing=DEST/'NCP_FoldD_code_results_members_v1.json'
    write(listing,members)
    write(DEST/'local_code_results_archive_receipt_v1.json',
          dict(status='NCP_FOLD_D_LOCAL_CODE_AND_EXISTING_RESULTS_VERIFIED',archive=digest(bundle),
               members=len(members),member_manifest=digest(listing),
               native_mother_already_local=mother_record,server_training_files_pending=True,
               expected_new_final_checkpoints={a:train[a]['checkpoint'] for a in ARMS}))
    print(json.dumps(dict(archive=digest(bundle),members=len(members),mother=mother_record)))


if __name__=='__main__':
    main()

