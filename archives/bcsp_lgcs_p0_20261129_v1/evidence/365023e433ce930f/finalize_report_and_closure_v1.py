"""Local report provenance/QA and explicitly authorized scientific closure record."""
from pathlib import Path
import hashlib
import json
import re

B=Path(__file__).resolve().parent
ROOT=B.parents[1]
D=B/'pilot_first2_preparation_v1'
E=B/'closure_v1'
load=lambda p:json.loads(p.read_bytes())
def record(p):
    b=p.read_bytes()
    return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def put(name,obj):
    with (E/name).open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False)

def main():
    E.mkdir(exist_ok=True)
    assert not list(E.iterdir()),'closure directory must contain no existing evidence'
    report=ROOT/'outputs/Cranial_BCSP_FullMamba_BCSP_LGCS_P0_完整实验报告_zh_2026-11-29_v1.md'
    text=report.read_text(encoding='utf-8')
    plan=ROOT/'outputs/BCSP-LGCS-P0_薄层表面邻域与实际聚合支持保真度审查_正式实验计划_2026-11-29_v2.md'
    sources=[plan,
        B/'p0a_local_readonly_v1/P0a_local_readonly_receipt_v1.json',
        B/'p0a_local_readonly_v1/selected_A15_B15_v1.json',
        B/'implementation_freeze_v1/P3_implementation_review_receipt_v1.json',
        B/'cpu_validation_v5/CPU_contract_receipt_v1.json',
        D/'cpu_entry_validation_v4/CPU_short_entry_receipt_v1.json',
        D/'final_freeze_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json',
        D/'transport_iu955s_v1/LGCS_P0_first2_native6_iu955s_install_mapping_v1.json',
        D/'authorized_installation_v1/installation_failure_receipt_v1.json',
        D/'authorized_installation_v2/installation_receipt_v1.json',
        D/'post_installation_freeze_audit_v1/formal_post_installation_freeze_receipt_v1.json',
        D/'native6_execution_attempt_v1/execution_call_receipt_v1.json',
        D/'post_diagnostic_freeze_audit_v1/formal_post_diagnostic_freeze_receipt_v1.json',
        D/'post_diagnostic_freeze_audit_v1/two_case_descriptive_review_v1.json',
        D/'post_diagnostic_freeze_audit_v1/pilot_readiness_decision_v1.json',
        D/'existing_unknown_reference_review_v1/two_case_unknowns_existing_array_summary_v1.json',
        D/'existing_unknown_reference_review_v1/review_closure_receipt_v1.json',
        B/'implementation_freeze_v1/source_snapshot/lgcs_reference_v1.py',
        D/'final_freeze_v1/lgcs_pilot2_entry_v1.py']
    # Revalidate the prior independent-review delivery index; no original changed.
    prior=load(D/'post_diagnostic_freeze_audit_v1/delivery_hash_index_v1.json')
    for r in prior['files']:
        assert record(Path(r['path']))==r
    unknown_prior=load(D/'existing_unknown_reference_review_v1/delivery_hash_index_v1.json')
    for r in unknown_prior['files']:
        assert record(Path(r['path']))==r
    audit=load(sources[12]);stats=load(sources[13]);unknown=load(sources[15]);q=load(sources[6])
    assert audit['complete_forward_started']==audit['complete_forward_completed']==6
    assert audit['checkpoint_tensor_map_entries_independently_compared']==416
    assert audit['state_before_after_matches_frozen_donor'] and audit['RNG_before_after_equal']
    assert audit['loss']==audit['backward']==audit['optimizer_step']==0
    assert len(stats['cases'])==len(unknown['cases'])==2
    assert q['counts']==dict(complete_forward=6,loss=0,backward=0,optimizer_step=0)
    table_values=[]
    for r,u in zip(stats['cases'],unknown['cases']):
        assert r['case_id']==u['case_id']
        for key in ('H_edge_pct','known_edge_pct','PCA_active_pct','DeltaH_C_minus_L_pp','DeltaH_unknown_lower_pp','DeltaH_unknown_upper_pp','actual_max_H_tie_split_channel_fraction_pct','reference_seconds'):
            formatted=f"{r[key]:.4f}";assert formatted in text.replace('−','-'),(key,formatted)
            table_values.append(dict(case_id=r['case_id'],key=key,value=r[key],display=formatted))
        for key in ('H_bone_edges','unknown_edges','centers_with_H','graph_faces','PCA_active_centers'):
            assert f"{r[key]:,}" in text,(key,r[key])
        for key in ('topology','normal','different_component'):
            formatted=f"{u['unknown_share_pct'][key]:.4f}";assert formatted in text
        assert r['known_edge_pct']<90
    assert 'CLOSED_P0_REFERENCE_INSUFFICIENT_NO_ADVANCE' in text and 'P0A_READY=false' in text
    assert 'baseline Q/P未单独' in text and '不等于' in text
    assert '\ufffd' not in text
    assert text.count('```')%2==0 and '```mermaid' in text
    assert all(p.is_file() for p in sources)
    assert 'A13' in text and 'B15' in text and '没有' in text
    numerical=dict(status='REPORTED_NUMBERS_MATCH_FROZEN_RECEIPTS',table_values=table_values,full_two_case_metrics=stats['cases'],unknown_review_metrics=unknown['cases'],no_new_model_or_geometry_computation=True)
    put('report_numerical_evidence_v1.json',numerical)
    closure=dict(schema='bcsp-lgcs-p0-formal-closure-v1',status='CLOSED_P0_REFERENCE_INSUFFICIENT_NO_ADVANCE',date_Asia_Shanghai='2026-11-29',explicit_user_closure_instruction='好的，下一步正式收束LGCS-P0，并撰写详细完整实验报告。',report=record(report),request_sha256=record(sources[6])['sha256'],prior_readiness_status='PILOT_REFERENCE_ADJUDICABILITY_HOLD',prior_records_preserved=True,reason='Two fixed pilot cases below preregistered90% reference adjudicability; topology unknown dominates and subreason witnesses were not saved. Evidence insufficient to justify further collection/training.',actual_cases=2,actual_complete_forward=6,loss=0,backward=0,optimizer_step=0,new_checkpoint_created=False,full_plan_case_ceiling=30,full_plan_forward_ceiling=34,remaining_A13_executed=False,B15_executed=False,science_hypothesis_falsified=False,P0A_READY=False,LGCS_DESIGN_READY=False,engineering_and_saved_identity_audit='PASS_WITH_DOCUMENTED_EVIDENCE_LIMITS',all_science_gates_completed=False,reference_recording_gap_acknowledged=True,automatic_retry=False,automatic_remaining_collection=False,automatic_training=False,automatic_deadline_extension=False,original_deadline='2026-11-30T23:59:00+08:00',future_reopening_requires='Independent reference feasibility and a separately approved protocol; preserve this failed-admissibility result.',server_operations_during_reporting=0)
    put('LGCS_P0_formal_closure_record_v1.json',closure)
    put('report_provenance_and_QA_v1.json',dict(status='REPORT_SOURCE_NUMERIC_SCOPE_AND_COMPLETENESS_QA_PASS',report=record(report),source_documents=[record(p) for p in sources],numeric_fields_checked=len(table_values),original_evidence_hash_indexes_reverified=True,scientific_scope='Two pilot training cases,6 Native forwards, zero update; incomplete A15/B15; evidence-insufficiency closure',limitations_explicit=['baseline not separately serialized','only128-center full z','sampled resource maxima not true continuous peaks','missing reference witnesses','no full science gates','no new checkpoint','no Mamba failure or clinical claim'],UTF8_no_replacement_character=True,markdown_code_fences_balanced=True,server_operations=0,new_forward=0))
    put('closure_hash_index_v1.json',dict(files=[record(p) for p in sorted(E.iterdir()) if p.is_file()]+[record(report)],includes_self=False))
    print(json.dumps(dict(status=closure['status'],report_bytes=report.stat().st_size,source_documents=len(sources),numeric_fields_checked=len(table_values),new_forward=0,server_operations=0)))

if __name__=='__main__':main()
