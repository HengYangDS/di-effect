"""Skill proof task projection.

Responsibility: project actionable skill proof findings into local task rows.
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
_RELATION_FINDING_CHECKS = frozenset(
    (
        'proof_relation_recommended',
        'proof_relation_uncovered',
    )
)
_COVERAGE_SEVERITY = {
    COVERAGE_RECOMMENDED: 25,
    COVERAGE_REQUIRED: 50,
}
_RELATION_SEVERITY = {
    'proof_relation_recommended': 20,
    'proof_relation_uncovered': 35,
}

# ============================================================================
# Public API
# ============================================================================


def build_skill_proof_task_projection(
    proof_report: Mapping[str, object],
    *,
    provider: str,
) -> dict[str, object]:
    """Build local task rows for actionable skill proof findings."""
    coverage_index = _coverage_index(proof_report)
    relation_index = _relation_index(proof_report)
    tasks = []
    for finding in mapping_sequence(proof_report.get('findings')):
        check = str(finding.get('check') or '')
        if check in _COVERAGE_FINDING_CHECKS:
            skill_name = str(finding.get('skill') or '')
            coverage_row = coverage_index.get(skill_name, {})
            coverage_status = _coverage_status(finding, coverage_row)
            tasks.append(
                {
                    'id': _task_id(finding, category='coverage'),
                    'title': _coverage_task_title(skill_name, coverage_status),
                    'provider': provider,
                    'state': _DEFAULT_TASK_STATE,
                    'source_finding': finding.get('id'),
                    'skill': skill_name,
                    'check': finding.get('check'),
                    'severity': _COVERAGE_SEVERITY.get(coverage_status, 25),
                    'evidence': finding.get('evidence'),
                    'category': 'skill_proof_coverage',
                    'coverage_status': coverage_status,
                    'required_reasons': string_sequence(coverage_row.get('required_reasons')),
                    'recommended_reasons': string_sequence(coverage_row.get('recommended_reasons')),
                }
            )
            continue
        if check in _RELATION_FINDING_CHECKS:
            tasks.append(_relation_task(finding, relation_index, provider=provider))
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


def _relation_index(
    proof_report: Mapping[str, object],
) -> dict[tuple[str, str, str], dict[str, object]]:
    return {
        _relation_key(row): row
        for row in mapping_sequence(proof_report.get('relation_coverage'))
        if row.get('relation') and row.get('source_skill') and row.get('target_skill')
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


def _relation_key(row: Mapping[str, object]) -> tuple[str, str, str]:
    return (
        str(row.get('relation') or ''),
        str(row.get('source_skill') or row.get('skill') or ''),
        str(row.get('target_skill') or ''),
    )


def _task_id(finding: Mapping[str, object], *, category: str) -> str:
    finding_mapping = mapping_or_empty(finding)
    source_id = str(finding_mapping.get('id') or 'unknown')
    return f'skill-proof-{category}:{source_id}'


def _coverage_task_title(skill_name: str, coverage_status: str) -> str:
    suffix = 'required' if coverage_status == COVERAGE_REQUIRED else 'recommended'
    return f'{skill_name}: add skill proof coverage ({suffix})'


def _relation_task(
    finding: Mapping[str, object],
    relation_index: Mapping[tuple[str, str, str], Mapping[str, object]],
    *,
    provider: str,
) -> dict[str, object]:
    skill_name = str(finding.get('skill') or '')
    relation = str(finding.get('relation') or '')
    target_skill = str(finding.get('target_skill') or '')
    relation_row = relation_index.get((relation, skill_name, target_skill), {})
    return {
        'id': _task_id(finding, category='relation'),
        'title': f'{skill_name}: add {relation} relation proof for {target_skill}',
        'provider': provider,
        'state': _DEFAULT_TASK_STATE,
        'source_finding': finding.get('id'),
        'skill': skill_name,
        'check': finding.get('check'),
        'severity': _RELATION_SEVERITY.get(str(finding.get('check') or ''), 20),
        'evidence': finding.get('evidence'),
        'category': 'skill_relation_proof_coverage',
        'relation': relation,
        'target_skill': target_skill,
        'relation_status': str(relation_row.get('status') or ''),
        'relation_priority': str(relation_row.get('proof_priority') or ''),
        'recommendation_reasons': string_sequence(relation_row.get('recommendation_reasons')),
        'proof_cases': string_sequence(relation_row.get('proof_cases')),
    }
