"""Skill behavior proof task projection.

Responsibility: project actionable behavior proof coverage findings into local task rows.
Usage: called by the skill-proof-sync CLI command after skill-proof has produced a report.
Boundary: pure JSON payload transformation; does not scan skills or mutate work providers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_tooling.repo.opportunity.skill_proof.coverage import COVERAGE_RECOMMENDED
from di_effect_tooling.repo.opportunity.skill_proof.coverage import COVERAGE_REQUIRED
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_TASK_STATE = 'planned'
_COVERAGE_FINDING_CHECKS = frozenset(
    (
        'proof_coverage_recommended',
        'proof_coverage_required',
    )
)
_COVERAGE_SEVERITY = {
    COVERAGE_RECOMMENDED: 25,
    COVERAGE_REQUIRED: 50,
}

# ============================================================================
# Public API
# ============================================================================


def build_skill_proof_task_projection(
    proof_report: Mapping[str, object],
    *,
    provider: str,
) -> dict[str, object]:
    """Build local task rows for actionable behavior proof coverage findings."""
    coverage_index = _coverage_index(proof_report)
    tasks = []
    for finding in mapping_sequence(proof_report.get('findings')):
        if finding.get('check') not in _COVERAGE_FINDING_CHECKS:
            continue
        skill_name = str(finding.get('skill') or '')
        coverage_row = coverage_index.get(skill_name, {})
        coverage_status = _coverage_status(finding, coverage_row)
        tasks.append(
            {
                'id': _task_id(finding),
                'title': _task_title(skill_name, coverage_status),
                'provider': provider,
                'state': _DEFAULT_TASK_STATE,
                'source_finding': finding.get('id'),
                'skill': skill_name,
                'check': finding.get('check'),
                'severity': _COVERAGE_SEVERITY.get(coverage_status, 25),
                'evidence': finding.get('evidence'),
                'category': 'skill_behavior_proof_coverage',
                'coverage_status': coverage_status,
                'required_reasons': string_sequence(coverage_row.get('required_reasons')),
                'recommended_reasons': string_sequence(coverage_row.get('recommended_reasons')),
            }
        )
    return {
        'version': 1,
        'provider': provider,
        'task_count': len(tasks),
        'tasks': tasks,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _coverage_index(proof_report: Mapping[str, object]) -> dict[str, dict[str, object]]:
    return {
        str(row.get('skill')): row
        for row in mapping_sequence(proof_report.get('coverage'))
        if row.get('skill')
    }


def _coverage_status(
    finding: Mapping[str, object],
    coverage_row: Mapping[str, object],
) -> str:
    status = str(coverage_row.get('status') or '')
    if status in {COVERAGE_RECOMMENDED, COVERAGE_REQUIRED}:
        return status
    check = str(finding.get('check') or '')
    if check == 'proof_coverage_required':
        return COVERAGE_REQUIRED
    return COVERAGE_RECOMMENDED


def _task_id(finding: Mapping[str, object]) -> str:
    finding_mapping = mapping_or_empty(finding)
    source_id = str(finding_mapping.get('id') or 'unknown')
    return f'skill-proof-coverage:{source_id}'


def _task_title(skill_name: str, coverage_status: str) -> str:
    suffix = 'required' if coverage_status == COVERAGE_REQUIRED else 'recommended'
    return f'{skill_name}: add skill behavior proof coverage ({suffix})'
