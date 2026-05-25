"""Skill opportunity task projection.

Responsibility: project actionable skill opportunity rows into local task rows.
Usage: called by the skill-sync CLI command after skill-scan has produced a report.
Boundary: pure JSON payload transformation; does not scan skills or mutate work providers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_TASK_STATE = 'planned'
_SKILL_PORTFOLIO_OWNER = 'di-effect-skill-portfolio-governance'
_PORTFOLIO_OWNED_OPPORTUNITY_CATEGORIES = frozenset(
    (
        'evidence_contract_gap',
        'evidence_meta_skill',
        'evidence_new_skill',
        'portfolio_contract',
    )
)
_SKILL_OPPORTUNITY_ACTIONS = {
    'evidence_contract_gap': (
        'Review activation-contract coverage for the evidenced path before changing skill scope.'
    ),
    'evidence_existing_skill': (
        'Patch the existing skill, proof, or owned mechanism named by the evidence before creating '
        'a new skill.'
    ),
    'evidence_meta_skill': (
        'Evaluate the existing skill portfolio proof, scanner, and evolution loop before creating, '
        'splitting, or renaming skills.'
    ),
    'evidence_new_skill': (
        'Collect a second concrete source and decide whether to update an existing skill or create '
        'a new one.'
    ),
    'portfolio_contract': 'Repair the canonical skill activation contract or its proof evidence.',
}

# ============================================================================
# Public API
# ============================================================================


def build_skill_task_projection(
    opportunity_report: Mapping[str, object],
    *,
    provider: str,
) -> dict[str, object]:
    """Build local task rows for actionable skill opportunities."""
    tasks = []
    for row in mapping_sequence(opportunity_report.get('opportunities')):
        category = str(row.get('category') or '')
        owner_skill = _skill_opportunity_owner(row)
        task: dict[str, object] = {
            'id': 'skill-opportunity:{}'.format(row.get('id')),
            'title': _skill_opportunity_task_title(row, owner_skill=owner_skill),
            'provider': provider,
            'state': _DEFAULT_TASK_STATE,
            'source_opportunity': row.get('id'),
            'severity': row.get('severity'),
            'evidence': row.get('evidence'),
            'category': row.get('category'),
            'source_count': row.get('source_count'),
            'owner_skill': owner_skill,
            'recommended_action': _skill_opportunity_action(category),
        }
        sources = string_sequence(row.get('sources'))
        if sources:
            task['sources'] = sources
        meta_skill_kind = row.get('meta_skill_kind')
        if isinstance(meta_skill_kind, str) and meta_skill_kind:
            task['meta_skill_kind'] = meta_skill_kind
        source_details = mapping_or_empty(row.get('source_details'))
        if source_details:
            task['source_details'] = source_details
        tasks.append(task)
    return {
        'version': 1,
        'provider': provider,
        'task_count': len(tasks),
        'tasks': tasks,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _skill_opportunity_owner(row: Mapping[str, object]) -> str:
    category = str(row.get('category') or '')
    skill = str(row.get('skill') or '')
    if category in _PORTFOLIO_OWNED_OPPORTUNITY_CATEGORIES or skill.startswith('candidate:'):
        return _SKILL_PORTFOLIO_OWNER
    return skill


def _skill_opportunity_task_title(row: Mapping[str, object], *, owner_skill: str) -> str:
    category = str(row.get('category') or '')
    if category == 'evidence_meta_skill':
        meta_skill_kind = str(row.get('meta_skill_kind') or 'unknown')
        return f'{owner_skill}: evaluate meta-skill evidence ({meta_skill_kind})'
    if category == 'evidence_new_skill':
        return f'{owner_skill}: review new-skill candidate {row.get("skill")}'
    if category == 'evidence_contract_gap':
        return f'{owner_skill}: review activation coverage gap'
    if category == 'evidence_existing_skill':
        return f'{owner_skill}: resolve retained existing-skill evidence'
    if category == 'portfolio_contract':
        return f'{owner_skill}: repair activation contract finding'
    return '{}: {}'.format(row.get('skill'), row.get('issue'))


def _skill_opportunity_action(category: str) -> str:
    return _SKILL_OPPORTUNITY_ACTIONS.get(
        category,
        'Patch the referenced skill surface and rerun skill opportunity and proof checks.',
    )
