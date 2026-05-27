"""Textual existing-skill residual evidence parsing.

Responsibility: classify concrete retained text residuals that already have skill owners.
Usage: called by skill opportunity evidence mining after bounded evidence text projection.
Boundary: text token classification only; no filesystem, contract, or skill creation decisions.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

# ============================================================================
# Types and Constants
# ============================================================================

QUALITY_GATE_OUTPUT_AGGREGATION_RESIDUAL_ISSUE = 'quality_gate_output_aggregation_residual_evidence'
GITLAB_PROJECT_SURFACE_RESIDUAL_ISSUE = 'gitlab_project_surface_residual_evidence'

_QUALITY_GATE_OUTPUT_TOOL_TOKENS = (
    'vale',
    'prose gate',
    'prose-gate',
    'prose diagnostic',
    'prose lint',
)
_QUALITY_GATE_OUTPUT_DUPLICATE_TOKENS = (
    'duplicate output',
    'repeated output',
    'appears twice',
    'appear twice',
    'emitted twice',
    'duplicate diagnostic',
    'repeated diagnostic',
    '重复输出',
    '重复诊断',
)
_GITLAB_PROJECT_SURFACE_TOKENS = (
    'wiki',
    'readme',
    'license',
    'ci/cd',
    'changelog',
    'contributing',
)
_GITLAB_PROJECT_ISSUE_TOKENS = (
    'missing',
    'unverified',
    'not shown',
    'visibility',
    '缺失',
    '未验证',
    '不可见',
)

# ============================================================================
# Public API
# ============================================================================


def text_existing_skill_residual_details(text: str) -> dict[str, str]:
    """Return existing-skill residual details found in retained text evidence."""
    details: dict[str, str] = {}
    quality_detail = _quality_gate_output_aggregation_detail(text)
    if quality_detail:
        details[QUALITY_GATE_OUTPUT_AGGREGATION_RESIDUAL_ISSUE] = quality_detail
    project_surface_detail = _gitlab_project_surface_detail(text)
    if project_surface_detail:
        details[GITLAB_PROJECT_SURFACE_RESIDUAL_ISSUE] = project_surface_detail
    return details


# ============================================================================
# Private Helpers
# ============================================================================


def _quality_gate_output_aggregation_detail(text: str) -> str:
    lowered = text.lower()
    if not any(token in lowered for token in _QUALITY_GATE_OUTPUT_TOOL_TOKENS):
        return ''
    matched = _first_matching_token(lowered, _QUALITY_GATE_OUTPUT_DUPLICATE_TOKENS)
    if not matched:
        return ''
    return f'matched=quality-gate-output:{matched}'


def _gitlab_project_surface_detail(text: str) -> str:
    lowered = text.lower()
    if 'gitlab' not in lowered:
        return ''
    surface = _first_matching_token(lowered, _GITLAB_PROJECT_SURFACE_TOKENS)
    issue = _first_matching_token(lowered, _GITLAB_PROJECT_ISSUE_TOKENS)
    if not surface or not issue:
        return ''
    return f'matched=gitlab-project-surface:{surface}:{issue}'


def _first_matching_token(text: str, tokens: Sequence[str]) -> str:
    for token in tokens:
        if token in text:
            return token
    return ''
