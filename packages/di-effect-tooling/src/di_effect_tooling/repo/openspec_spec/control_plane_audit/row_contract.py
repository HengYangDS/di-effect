"""OpenSpec SDD control-plane audit row contract builders.

Responsibility: build audit row dictionaries with the canonical required field contract.
Usage: import from the audit inventory module and focused row contract tests.
Boundary: row shape construction only; inventory selection and observation counts stay separate.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_spec.control_plane_audit.residual as residual
from di_effect_tooling.repo.openspec_spec.control_plane_audit.status import COVERAGE_COVERED
from di_effect_tooling.repo.openspec_spec.control_plane_audit.status import COVERAGE_GAP
from di_effect_tooling.repo.openspec_spec.control_plane_audit.status import COVERAGE_REVIEW
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import TRACE_KIND_COMMAND
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import TRACE_KIND_PATH

# ============================================================================
# Types and Constants
# ============================================================================

MUTATION_AUTHORITY = 'explicit OpenSpec change lifecycle'
REQUIRED_BASE_ROW_KEYS = frozenset(
    (
        'id',
        'boundary_class',
        'title',
        'role',
        'owner_capability',
        'boundary_rationale',
        'lifecycle_stage',
        'facet_dimensions',
        'audit_mutation_allowed',
        'mutation_authority',
    )
)
REQUIRED_AUDIT_ROW_KEYS = frozenset(
    (
        *REQUIRED_BASE_ROW_KEYS,
        'trace_kind',
        'coverage_status',
        'status_reason',
    )
)

# ============================================================================
# Public API
# ============================================================================


def path_audit_row(
    row_id: str,
    boundary_class: str,
    title: str,
    role: str,
    path: str,
    *,
    owner_capability: str,
    observed_count: int,
    required_count: int = 1,
    covered_reason: str = '',
    generator_command: str = '',
) -> dict[str, object]:
    """Build a path-traced audit row."""
    row = base_audit_row(
        row_id,
        boundary_class,
        title,
        role,
        owner_capability=owner_capability,
    )
    coverage_status = (
        COVERAGE_GAP if required_count > 0 and observed_count < required_count else COVERAGE_COVERED
    )
    status_reason = (
        f'observed {observed_count}; required at least {required_count}'
        if coverage_status == COVERAGE_GAP
        else covered_reason or f'observed {observed_count}'
    )
    row.update(
        {
            'path': path,
            'trace_kind': TRACE_KIND_PATH,
            'observed_count': observed_count,
            'required_count': required_count,
            'coverage_status': coverage_status,
            'status_reason': status_reason,
        }
    )
    if generator_command:
        row['generator_command'] = generator_command
    return row


def projection_audit_row(
    row_id: str,
    boundary_class: str,
    title: str,
    role: str,
    *,
    command: str,
    report_json: str,
    report_markdown: str | None,
    owner_capability: str,
) -> dict[str, object]:
    """Build a derived-projection audit row."""
    row = base_audit_row(
        row_id,
        boundary_class,
        title,
        role,
        owner_capability=owner_capability,
    )
    related_paths = [report_json]
    if report_markdown:
        related_paths.append(report_markdown)
    row.update(
        {
            'command': command,
            'trace_kind': TRACE_KIND_COMMAND,
            'related_paths': related_paths,
            'coverage_status': COVERAGE_COVERED,
            'review_classification': 'projection',
            'status_reason': 'projection command identity is registered',
        }
    )
    return row


def command_audit_row(
    row_id: str,
    boundary_class: str,
    title: str,
    role: str,
    command: str,
    *,
    owner_capability: str,
) -> dict[str, object]:
    """Build a command-traced audit row."""
    row = base_audit_row(
        row_id,
        boundary_class,
        title,
        role,
        owner_capability=owner_capability,
    )
    row.update(
        {
            'command': command,
            'trace_kind': TRACE_KIND_COMMAND,
            'coverage_status': COVERAGE_COVERED,
            'review_classification': 'gate',
            'status_reason': 'validation gate command identity is registered',
        }
    )
    return row


def residual_audit_row(
    row_id: str,
    boundary_class: str,
    title: str,
    role: str,
    *,
    evidence_command: str,
    related_path: str,
    residual_disposition: str,
    resolution_channel: str,
    closure_action: str,
) -> dict[str, object]:
    """Build a residual review signal audit row."""
    row = base_audit_row(
        row_id,
        boundary_class,
        title,
        role,
        owner_capability='openspec-validation',
    )
    row.update(
        {
            'command': evidence_command,
            'trace_kind': TRACE_KIND_COMMAND,
            'related_paths': [related_path],
            'coverage_status': COVERAGE_REVIEW,
            'review_classification': residual.RESIDUAL_REVIEW_CLASSIFICATION,
            'residual_disposition': residual_disposition,
            'resolution_channel': resolution_channel,
            'closure_action': closure_action,
            'status_reason': 'residual evidence requires explicit review before mutation',
        }
    )
    return row


def base_audit_row(
    row_id: str,
    boundary_class: str,
    title: str,
    role: str,
    *,
    owner_capability: str,
    boundary_rationale: str = '',
) -> dict[str, object]:
    """Build required base fields for every audit row."""
    return {
        'id': row_id,
        'boundary_class': boundary_class,
        'title': title,
        'role': role,
        'owner_capability': owner_capability,
        'boundary_rationale': boundary_rationale,
        'lifecycle_stage': '',
        'facet_dimensions': [],
        'audit_mutation_allowed': False,
        'mutation_authority': MUTATION_AUTHORITY,
    }
