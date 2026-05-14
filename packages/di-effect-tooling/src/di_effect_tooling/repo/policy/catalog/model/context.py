"""Policy catalog assembly context model.

Responsibility: define the typed data exchanged between policy step builders and catalog slices.
Usage: import from policy catalog builders and slices that assemble executable step rows.
Boundary: structural contracts only; no command construction, scope discovery, or execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from typing_extensions import TypedDict

# ============================================================================
# Types and Constants
# ============================================================================

PolicyStep = Dict[str, object]
PolicyCommand = List[str]

# ============================================================================
# Public API
# ============================================================================


class PolicyStepContext(TypedDict, total=False):
    """Typed policy-step context shared by the builder and catalog slices."""

    root: Path
    include_cli_checks: bool
    doc_checks_enabled: bool
    py36_step: Optional[PolicyStep]
    cli_targets: List[str]
    governed_python_command: PolicyCommand
    python_blank_lines_command: PolicyCommand
    module_layout_command: PolicyCommand
    githook_layout_command: PolicyCommand
    package_init_boundaries_command: PolicyCommand
    visibility_command: PolicyCommand
    private_symbol_access_command: PolicyCommand
    module_layout_env: Optional[Dict[str, str]]
    mermaid_command: PolicyCommand
    target_files: Optional[List[str]]
    markdown_targets_for_checks: List[str]
    markdown_targets_file: Optional[str]
    docs_targets_file: Optional[str]
    docs_root_value: str
    doc_naming_targets: List[str]
    doc_path_guidance_command: PolicyCommand
    command_module_surfaces_command: PolicyCommand
    doc_registry_sync_command: PolicyCommand
    ssot_scan_targets: List[str]
    ssot_scan_targets_file: Optional[str]
    adr_targets: List[str]
    adr_targets_file: Optional[str]
    dec_targets: List[str]
    dec_targets_file: Optional[str]
    cli_smoke_command: PolicyCommand
    cli_completions_command: PolicyCommand
    portability_imports_command: PolicyCommand
    package_import_contracts_command: PolicyCommand
    module_dependency_contracts_command: PolicyCommand
    execution_surface_private_access_command: PolicyCommand
    resource_uris_command: PolicyCommand
    bom_command: PolicyCommand
    audit_process_lifecycle_command: PolicyCommand
    audit_process_lifecycle_enabled: bool
    guidelines_links_command: PolicyCommand
    guidelines_links_enabled: bool
    residue_boundary_command: PolicyCommand
    format_selection_changed_command: PolicyCommand
    format_selection_full_command: PolicyCommand
    package_metadata_policy_command: PolicyCommand
    deptry_command: PolicyCommand
    json_rendering_command: PolicyCommand
    changed_scope_guidance_command: PolicyCommand
    command_literals_command: PolicyCommand
    tool_stack_drift_command: PolicyCommand
    cross_platform_portability_command: PolicyCommand
    section_governance_command: PolicyCommand
    planning_archive_candidate_queue_dry_run_command: PolicyCommand
    planning_archive_candidate_queue_dry_run_enabled: bool
    non_semantic_naming_command: PolicyCommand
    semantic_identifier_review_command: PolicyCommand
    doc_redirect_mapping_duplication_command: PolicyCommand
    non_semantic_naming_enabled: bool
    active_scope_retired_terms_enabled: bool
    work_tracking_control_plane_lock_command: PolicyCommand
    work_tracking_provider_contract_command: PolicyCommand
    work_tracking_task_closeout_audit_command: PolicyCommand
