"""Temporal job naming helpers.

Responsibility: normalize job names and resolve workflow names from canonical naming facts.
Usage: imported by temporal worker modules and schedule builders.
Boundary: naming only; no trigger, contract, or runtime-fact logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

from .registry import JOB_RECONCILE_WORKFLOW_NAMES

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_WORKFLOW_TEMPLATE = 'di-effect.{job_name}'
_MANAGED_WORKFLOW_SUFFIX = 'workflow'
_RECONCILE_WORKFLOW_SUFFIX = 'reconcile'

# ============================================================================
# Public API
# ============================================================================


def normalize_job_name(raw: object) -> str:
    """Normalize one canonical Temporal job token."""
    return str(raw or '').strip().lower()


def normalize_job_names(values: Iterable[object]) -> list[str]:
    """Normalize and de-duplicate job tokens in a stable order."""
    rows: list[str] = []
    for value in values:
        normalized = normalize_job_name(value)
        if normalized and normalized not in rows:
            rows.append(normalized)
    return rows


def build_managed_workflow_id(identifier: object) -> str:
    """Build the canonical long-lived workflow id from one stable identifier."""
    return _build_workflow_id(identifier=identifier, suffix=_MANAGED_WORKFLOW_SUFFIX)


def build_reconcile_workflow_id(identifier: object) -> str:
    """Build the canonical reconcile-control workflow id from one stable identifier."""
    return _build_workflow_id(identifier=identifier, suffix=_RECONCILE_WORKFLOW_SUFFIX)


def resolve_reconcile_workflow_name(*, job_name: str) -> str:
    """Resolve the optional reconcile workflow name for one managed job."""
    normalized_job = normalize_job_name(job_name)
    return str(JOB_RECONCILE_WORKFLOW_NAMES.get(normalized_job, '') or '').strip()


def resolve_schedule_workflow_name(*, template: str, job_name: str) -> str:
    """Resolve workflow name from the canonical job-name template."""
    normalized_job = normalize_job_name(job_name)
    resolved_template = str(template or '').strip() or DEFAULT_WORKFLOW_TEMPLATE
    if '{job_name}' in resolved_template:
        return str(
            resolved_template.format(
                job_name=normalized_job,
            )
        )
    return resolved_template


# ============================================================================
# Private Helpers
# ============================================================================


def _build_workflow_id(*, identifier: object, suffix: str) -> str:
    """Build one canonical workflow id by suffixing a stable identifier."""
    normalized_identifier = str(identifier or '').strip().strip('-')
    normalized_suffix = str(suffix or '').strip().strip('-')
    if not normalized_identifier:
        return normalized_suffix
    if not normalized_suffix:
        return normalized_identifier
    return f'{normalized_identifier}-{normalized_suffix}'
