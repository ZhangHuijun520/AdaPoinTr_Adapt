"""Bounded read-only review of two saved cases and source. No graph/PCA replay.

Only existing edge-coordinate arithmetic and reason-code joins; no new labels.
No raw D/G payload, model construction, server operation or B-case data.
"""
from pathlib import Path
import ast
import hashlib
import json
import re
import numpy as np
import torch

D=Path(__file__).resolve().parent
B=D.parent
A=D/'post_diagnostic_freeze_audit_v1'
E=D/'existing_unknown_reference_review_v1'
load=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p))
def put(name,obj):
    with (E/name).open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False)
def describe(v):
    v=np.asarray(v)
    return dict(n=len(v),min=float(v.min()),median=float(np.median(v)),p95=float(np.quantile(v,.95)),max=float(v.max())) if len(v) else dict(n=0)

def main():
    E.mkdir(exist_ok=False)
    audit=load(A/'formal_post_diagnostic_freeze_receipt_v1.json')
    assert audit['status']=='FORMAL_READONLY_POST_DIAGNOSTIC_FREEZE_AUDIT_PASS_WITH_DOCUMENTED_EVIDENCE_LIMITS'
    downloaded={Path(r['path']).name:r for r in load(A/'download_verification_receipt_v1.json')['files']}
    q=load(D/'final_freeze_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json')
    assert [x['case_id'] for x in q['cases']]==['train__031__bilateral','train__025__frontoorbital']
    reference=B/'implementation_freeze_v1/source_snapshot/lgcs_reference_v1.py'
    entry=D/'final_freeze_v1/lgcs_pilot2_entry_v1.py'
    contract=load(B/'implementation_freeze_v1/observation_contract_v1.json')
    assert sha(reference)==q['bindings']['reference']['sha256'] and sha(entry)==q['bindings']['worker']['sha256']
    source=reference.read_text(encoding='utf-8');tree=ast.parse(source)
    functions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    extracts={name:dict(line=n.lineno,end_line=n.end_lineno,source=ast.get_source_segment(source,n)) for name,n in functions.items() if name in ('build_graph','reference_normal','classify','bounded_paths')}
    et=ast.parse(entry.read_bytes());ep=next(n for n in et.body if isinstance(n,ast.FunctionDef) and n.name=='reference_pass')
    extracts['entry.reference_pass']=dict(line=ep.lineno,end_line=ep.end_lineno,source=ast.get_source_segment(entry.read_text(encoding='utf-8'),ep))
    put('frozen_source_branch_inventory_v1.json',dict(reference=rec(reference),entry=rec(entry),extracts=extracts,contract_reference=contract['reference'],code_not_imported_or_executed=True))
    metadata=load(B/'p0a_local_readonly_v1/selected_case_asset_inventory_v1.json')['cases']
    metadata={r['case_id']:r for r in metadata if r['case_id'] in [x['case_id'] for x in q['cases']]}
    results=[];inputs=[rec(reference),rec(entry)]
    for row in q['cases']:
        cid=row['case_id'];paths={name:A/'evidence/output'/(cid+suffix) for name,suffix in [('reference','_reference.npz'),('rows','_D_rows.npz'),('trace','_observed1_trace.pt')]}
        for p in paths.values():
            r=downloaded[p.name];assert p.stat().st_size==r['bytes'] and sha(p)==r['sha256'];inputs.append(rec(p))
        with np.load(paths['reference'],allow_pickle=False) as z:
            saved_fields=z.files;codes=z['label_codes'];names=z['reason_names'];J=z['J_D']
        labels=names[codes];edge=labels!='SELF_OR_DUPLICATE';topology=labels=='UNKNOWN_TOPOLOGY';normal=labels=='UNKNOWN_NORMAL';component=labels=='DIFF_COMPONENT'
        unknown=topology|normal|component
        assert not any(str(n).startswith('UNKNOWN') and n not in ('UNKNOWN_TOPOLOGY','UNKNOWN_NORMAL') for n in names)
        with np.load(paths['rows'],allow_pickle=False) as z:keys=z['face_key'];face_ids=z['face_index']
        trace=torch.load(paths['trace'],map_location='cpu',weights_only=True)
        call=trace['calls'][0];centers=call['center_input_rows'].numpy();donors=call['donor_input_rows'].numpy()
        partial=trace['native']['input_xyz'][0].numpy().astype(np.float64)
        world=partial*row['scale']+np.asarray(row['center'])
        # Arithmetic on already-saved actual edges only, not KNN/graph reconstruction.
        distances=np.linalg.norm(world[donors]-world[centers,None,:],axis=-1)
        thresholds=np.maximum(3*distances,distances+5)
        assert np.all((distances[unknown]>=1)&(distances[unknown]<=15))
        shape_line=next(x for x in metadata[cid]['raw']['defective']['nrrd_header'] if x.startswith('sizes:'))
        shape=np.array(list(map(int,shape_line.split(':',1)[1].split())))
        axis=keys[:,3];sign=keys[:,4];indices=keys[np.arange(len(keys)),axis]
        sampled_FOV=(sign<0)&(indices==0)|(sign>0)&(indices==shape[axis]-1)
        direct_FOV=sampled_FOV[centers,None]|sampled_FOV[donors]
        same_face=face_ids[centers,None]==face_ids[donors]
        source_J=J[face_ids[centers]];donor_J=J[face_ids[donors]]
        counts={str(n):int((labels==n).sum()) for n in names}
        N=int(edge.sum());U=int(unknown.sum());known=N-U
        # Upper bound if a cause were ALL resolved known, without actually relabeling.
        ceiling_no_topology=100*(N-int(topology.sum()))/N
        results.append(dict(case_id=cid,edges=N,known=known,unknown=U,known_pct=100*known/N,reason_counts=counts,unknown_share_pct=dict(topology=100*int(topology.sum())/U,normal=100*int(normal.sum())/U,different_component=100*int(component.sum())/U),centers_with_topology_unknown=int(np.any(topology,axis=1).sum()),centers_all15_topology_unknown=int((topology.sum(1)==15).sum()),topology_unknown_edges_per_center=describe(topology.sum(1)),sampled_face_rows_on_FOV=int(sampled_FOV.sum()),direct_FOV_edge_count=int((direct_FOV&edge).sum()),direct_FOV_topology_unknown_count=int((direct_FOV&topology).sum()),topology_unknown_without_direct_FOV=int((topology&~direct_FOV).sum()),same_face_nonself_edges=int((same_face&edge).sum()),same_face_topology_unknown_edges=int((same_face&topology).sum()),topology_unknown_edge_distance_mm=describe(distances[topology]),topology_unknown_graph_search_radius_mm=describe(thresholds[topology]),known_edge_distance_mm=describe(distances[edge&~unknown]),UNKNOWN_NORMAL_has_E_E_endpoints=bool(np.all((~source_J[:,None]&~donor_J)[normal])),unknown_normal_source_J_count=int((normal&source_J[:,None]).sum()),unknown_normal_donor_J_count=int((normal&donor_J).sum()),bound_if_all_non_topology_unknowns_resolved_known_pct=ceiling_no_topology,minimum_topology_unknowns_needing_resolution_even_if_other_unknowns_all_resolved=int(np.ceil(.9*N-known-(normal|component).sum())),reference_saved_fields=saved_fields,reference_subreasons_saved=False,new_graph_searches=0,new_labels=0))
        del trace
    put('two_case_unknowns_existing_array_summary_v1.json',dict(status='BOUNDED_EXISTING_TWO_CASE_REVIEW_COMPLETE',cases=results,server_operations=0,raw_mask_payloads_read=0,model_calls=0,new_neighbor_search=0,new_graph_build_or_search=0,new_normal_or_kernel_computation=0,labels_changed=False,threshold_changed=False,B_cases_read=False))
    put('evidence_hash_index_v1.json',dict(inputs=inputs,outputs=[rec(p) for p in sorted(E.iterdir()) if p.is_file()],includes_self=False))
    print(json.dumps(results))

if __name__=='__main__':main()
