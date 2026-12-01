"""Conservative additional peak above the current occupied baseline; no deletion."""
GiB=1024**3
COMPONENTS=dict(restored_inputs=1*GiB,formal_references=1*GiB,four_current_fold_training_roots=8*GiB,current_fold_Native=2*GiB,transfer_temporaries=2*GiB,audit_working_files=GiB//2,controls_and_manifests=GiB//4,operational_free_floor=4*GiB)
PEAK=sum(COMPONENTS.values())
def gate(server_free,local_free,previous_fold_remaining_bytes=0,transfer_or_audit_incomplete=False):
    if server_free<PEAK:raise ValueError('staged full-fold peak does not fit')
    if local_free<32*GiB+4*GiB:raise ValueError('local verified archive capacity')
    if previous_fold_remaining_bytes or transfer_or_audit_incomplete:raise ValueError('fold handoff blocked; exact verified archive and separate cleanup required')
    return dict(server_required_free=PEAK,local_required_free=36*GiB,operational_floor=4*GiB)
