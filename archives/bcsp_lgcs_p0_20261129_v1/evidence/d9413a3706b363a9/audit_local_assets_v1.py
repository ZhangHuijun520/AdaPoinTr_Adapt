"""P0a: local bytes, metadata and AST only. No project imports or numeric replay."""
from pathlib import Path
import ast
import hashlib
import json
import shutil
import zipfile

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
GEO = ROOT / 'outputs/cranial_bcsp_geov1_20261024'
def load(p):
    return json.loads(p.read_bytes())
def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            h.update(b)
    return h.hexdigest()
def record(p, expected=None):
    r = dict(path=str(p.resolve()), bytes=p.stat().st_size, sha256=sha(p))
    if expected is not None:
        assert r['sha256'] == expected, str(p)
    return r
def save(name, obj):
    with (OUT / name).open('x', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)

plan = ROOT / 'outputs/BCSP-LGCS-P0_薄层表面邻域与实际聚合支持保真度审查_正式实验计划_2026-11-29_v2.md'
qpath = ROOT / 'outputs/bcsp_oasg_20261124_v1/seed2_training_v1/OASG_seed2_A_D_training_execution_request_v1.json'
q = load(qpath)
mapping_path = ROOT / 'outputs/p1pub/archives/bcsp_ejtc_20261128_v1/dependency_source_mapping_v1.json'
lookup = {x['remote_path']: ROOT / x['archived_path'] for x in load(mapping_path)}
lookup[q['implementation']['oasg_entry']['path']] = ROOT / 'outputs/bcsp_oasg_20261124_v1/seed2_training_v1/bcsp_oasg_entry_seed2_v1.py'
bindings = []
for key, x in q['implementation'].items():
    p = lookup[x['path']]
    r = record(p, x['sha256'])
    assert r['bytes'] == x['bytes']
    bindings.append(dict(key=key, remote_path=x['path'], **r))
cfgpath = lookup[q['static_config']['path']]
cfg = load(cfgpath)
cfg_record = record(cfgpath, q['static_config']['sha256'])
assert cfg['model']['center_num'] == [512, 256]
assert cfg['model']['encoder_type'] == 'graph'
model = ROOT / 'outputs/bcsp_publish_20261104_v2/models/AdaPoinTr.py'
model_record = record(model, '1f3eb07ad0c3e2f78756682dcb273d745939dc7efda5563c6528915d6d89a1d4')
text = model.read_text(encoding='utf-8')
tree = ast.parse(text)
classes = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}
snippets = {}
for owner, methods in {'DGCNN_Grouper': ['__init__','get_graph_feature','fps_downsample','forward'], 'PCTransformer': ['encode_rim_proxy_tokens'], 'AdaPoinTr': ['forward','get_loss']}.items():
    for n in classes[owner].body:
        if isinstance(n, ast.FunctionDef) and n.name in methods:
            snippets[owner + '.' + n.name] = dict(line=n.lineno, end_line=n.end_lineno, source=ast.get_source_segment(text,n))
save('static_source_extracts_v1.json', dict(model=model_record, snippets=snippets))

meta_path = ROOT / 'outputs/bcsp_sbc_20261128_v2/p0a_readonly_v1/donor_weight_metadata_v1.json'
meta = load(meta_path)
donor = record(Path(meta['path']), meta['sha256'])
assert donor['bytes'] == meta['bytes'] == 478859115
assert meta['run_identity'] == dict(variant='A',fold='D',seed=2026112102)
audit_path = ROOT / 'outputs/bcsp_oasg_20261124_v1/seed2_training_v1/seed2_A_D_formal_post_training_pair_freeze_receipt_v1.json'
audit = load(audit_path)
assert audit['completion']['checkpoint_sha256'] == donor['sha256']
assert audit['model_construction']['total_parameters'] == 39907012

foldpath = GEO / 'consolidated_binding_v1/fold_binding.json'
manifestpath = GEO / 'real_data_qc_v1/manifest_8192.jsonl'
fold_record = record(foldpath,q['fold']['sha256'])
manifest_record = record(manifestpath,q['point_manifest']['sha256'])
fold = load(foldpath)['folds']['D']
assert len(fold['train_sources']) == 63 and len(fold['train_case_ids']) == 315
rows = {x['case_id']:x for x in map(json.loads,manifestpath.read_bytes().splitlines())}
prefix = 'LGCS-P0-v1|2026112901|'
ranked = sorted(fold['train_sources'],key=lambda sid:(hashlib.sha256((prefix+sid).encode('utf-8')).hexdigest(),sid))
types = ['bilateral','frontoorbital','parietotemporal','random_1','random_2']
selected=[]
for group, sources in [('A',ranked[:15]),('B',ranked[15:30])]:
    for i,sid in enumerate(sources):
        typ=types[i%5]
        cid='train__'+sid.split(':',1)[1]+'__'+typ
        assert cid in fold['train_case_ids'] and cid not in fold['dev_case_ids']
        selected.append(dict(group=group,index=i,source_id=sid,case_id=cid,defect_type=typ,selection_sha256=hashlib.sha256((prefix+sid).encode()).hexdigest()))
# Freeze selection before any selected-case payload metadata read. No outcome metrics read.
save('selected_A15_B15_v1.json',dict(hash_prefix=prefix,selection_seed=2026112901,fold=fold_record,groups=selected,excluded_sources=ranked[30:],B_geometry_not_read=True))
assets=[]
for x in selected:
    r=rows[x['case_id']]
    assert r['source_id']==x['source_id']
    p=GEO/'real_data_qc_v1'/r['point_path']
    pr=record(p,r['sha256'])
    with zipfile.ZipFile(p) as z:
        members=z.namelist()
        assert set(members)=={'partial.npy','implant.npy'}
        # NPY header only; do not load coordinates/targets or calculate geometry.
        with z.open('partial.npy') as f:
            magic=f.read(8)
            n=int.from_bytes(f.read(2 if magic[6]==1 else 4),'little')
            header=ast.literal_eval(f.read(n).decode('latin1').strip())
        assert header['shape']==(8192,3) and header['descr']=='<f4'
    raw={}
    for role in ('defective','implant','complete'):
        rp=Path(r['raw'][role]['path'])
        raw[role]=dict(path=str(rp),exists=rp.is_file(),bytes=rp.stat().st_size if rp.is_file() else None,frozen_sha256=r['raw'][role]['sha256'],current_payload_hash_recomputed=False)
        if role=='defective' and rp.is_file():
            with rp.open('rb') as f:
                lines=[]
                for _ in range(100):
                    line=f.readline(2048)
                    if line in (b'\n',b'\r\n',b''): break
                    lines.append(line.decode('ascii','replace').rstrip())
            raw[role]['nrrd_header']=lines
    assets.append(dict(**x,point=pr,point_container_members=members,partial_header=header,normalization=r['normalization'],raw=raw,D_row_face_ids_saved=False,D_replay_verified=False))
save('selected_case_asset_inventory_v1.json',dict(cases=assets,numerical_arrays_loaded=False,geometry_computed=False,raw_payloads_read=False))

order_path = ROOT / 'outputs/bcsp_ejtc_20261127_v2/d1_j_d_preparation_v1/post_training_freeze_audit_v1/evidence/order_plan.json'
order_record = record(order_path,q['order']['sha256'])
sampler = GEO/'real_data_qc_v1.py'
sampler_record=record(sampler)
reader = ROOT/'outputs/cranial_geometry_diagnostic_20261023/analyze_raw_pairs_v1.py'
reader_record=record(reader)
st = sampler.read_text(encoding='utf-8')
assert 'sample(sd,A,o,0,16384)' in st
assert 'partial=normalized[:n],implant=target' in st
assert 'ids=rng.choice(len(w),n,p=w/w.sum())' in st
assert 'uv=rng.random((n,2))-.5' in st
calls=[dict(call=i,centers=m,donors=n,k=16,edge_input_channels=c,prepool_channels=o,prepool_shape=[1,o,m,16],prepool_fp32_bytes=o*m*16*4,spatial_pool_axis=-1) for i,m,n,c,o in [(1,8192,8192,16,32),(2,512,8192,64,64),(3,512,512,128,64),(4,256,512,128,128)]]
save('callsite_inventory_v1.json',dict(source=model_record,configuration=cfg_record,calls=calls,main_call=1,main_reason='First physical XYZ KNN followed by actual feature aggregation, before FPS and global SSM.',first_features='Conv1d3->8; concat(neighbor-center, center) ->16; Conv2d16->32 -> GroupNorm(4,32) -> LeakyReLU(.2) -> max_K',norm_coupling='GroupNorm statistics span each channel group and all centers/neighbor slots within a sample. Nonwinner is not equivalent to no influence.',row_trace='Call1 centers and donor indices refer to original input rows; later calls need actual FPS indices composed back to input rows.',capture_required=['actual knn_point output and call ordinal','actual FPS indices; do not recover by coordinate nearest neighbor','max prepool z, tie mask, top1/top2/margins','coordinate and feature row identity'],static_only=True,runtime_identity_verified=False))
receipt=dict(status='P0A_LOCAL_STATIC_ASSETS_VERIFIED_RUNTIME_AND_D_ROW_REPLAY_PENDING',date='2026-11-29',scope='LOCAL_READ_ONLY_BYTES_METADATA_AST',plan=record(plan),donor=donor,checkpoint_metadata_reused=record(meta_path),training_freeze_receipt=record(audit_path),checkpoint_deserialized_this_run=False,model_parameters_from_frozen_audit=39907012,seed=2026112102,head_seed=2026112402,model=model_record,static_config=cfg_record,source_bindings=bindings,fold=fold_record,point_manifest=manifest_record,training_order=order_record,sampler=sampler_record,raw_reader=reader_record,train_cases=315,train_sources=63,selected_cases=30,selected_point_hashes_verified=30,selected_raw_paths_present=sum(all(y['exists'] for y in x['raw'].values()) for x in assets),first_prepool_fp32_MiB=16,project_disk_free_bytes=shutil.disk_usage(ROOT).free,backup_disk_free_bytes=shutil.disk_usage('E:/ResearchBackups').free,loss='Frozen original reconstruction is CD_L1(coarse,G)+CD_L1(dense,G); denoise0, fine_coverage1, fine_local0. No loss executed.',unresolved=['D input-row face provenance was not saved in partial/implant NPZ; replay original 16384 sample and take8192 prefix, frozen center/scale, require bytewise FP32 equality before trusting face IDs. No replay in this task.','Raw mask payload SHA256 not recomputed; only metadata/header presence checked.','Runtime original KNN ties/FPS identities and real hook equivalence remain unverified.','Full graph memory, CPU time, trace output and CUDA costs are estimates only.','Synthetic geometry/reference tests and actual reference classification not executed.'],limits=dict(server_connections=0,model_constructions=0,forward=0,loss=0,backward=0,optimizer_step=0,geometry_replays=0,tests=0,execution_request_created=False),scientific_gate_passed=False,P0A_READY=False)
save('P0a_local_readonly_receipt_v1.json',receipt)
save('evidence_hash_index_v1.json',dict(files=[record(p) for p in sorted(OUT.iterdir()) if p.is_file()]))
print(json.dumps(dict(status=receipt['status'],source_bindings=len(bindings),selected_cases=len(assets),raw_paths_present_cases=receipt['selected_raw_paths_present'],model_calls=0,server_connections=0)))
