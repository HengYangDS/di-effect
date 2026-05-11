"""Temporal job naming helpers.

Responsibility: normalize job names and resolve workflow names from canonical naming facts.
Usage: imported by temporal worker modules and schedule builders.
Boundary: naming only; no trigger, contract, or runtime-fact logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import List

from .registry import JOB_RECONCILE_WORKFLOW_NAMES
from .registry import JOB_WORKFLOW_NAMES

# ============================================================================
# Types and Constants
# ============================================================================

JOB_NAME_ALIASES = {
    'single_agent_cycle': 'single-agent-cycle',
    'single_agent_cycle_once': 'single-agent-cycle-once',
    'opportunity_discovery': 'opportunity-discovery',
    'learning_tune': 'learning-tune',
    'learning_ingest': 'learning-ingest',
    'learning_memory_maintenance': 'learning-memory-maintenance',
}
DEFAULT_WORKFLOW_TEMPLATE = 'di-effect.{job_name}'
_MANAGED_WORKFLOW_SUFFIX = 'workflow'
_RECONCILE_WORKFLOW_SUFFIX = 'reconcile'

# ============================================================================
# Public API
# ============================================================================


def normalize_job_name(raw: object) -> str:
    """Normalize one temporal job token to canonical kebab-case."""
    raw_token = str(raw or '').strip().lower()
    if not raw_token:
        return ''
    token = raw_token.replace('_', '-')
    aliased = JOB_NAME_ALIASES.get(raw_token, JOB_NAME_ALIASES.get(token, token))
    return str(aliased).strip().lower().replace('_', '-')


def normalize_job_names(values: Iterable[object]) -> List[str]:
    """Normalize and de-duplicate job tokens in a stable order."""
    rows: List[str] = []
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
    """Resolve workflow name with backward-compatible template handling."""
    normalized_job = normalize_job_name(job_name)
    resolved_template = str(template or '').strip() or DEFAULT_WORKFLOW_TEMPLATE
    if resolved_template == 'di-effect.command':
        return str(JOB_WORKFLOW_NAMES.get(normalized_job, resolved_template))
    if '{job_name}' in resolved_template or '{job}' in resolved_template:
        return str(
            resolved_template.format(
                job_name=normalized_job,
                job=normalized_job.replace('-', '_'),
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
