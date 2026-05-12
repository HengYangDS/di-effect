"""Divider-structure rules for module-layout governance.

Responsibility: validate divider pairing and blank-line spacing around section blocks.
Usage: import from the module-layout checker and focused divider-rule tests.
Boundary: divider block structure only; requirement and section-content checks stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List

from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_BLANK_ADJACENT
from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_LINE
from di_effect_tooling.repo.module_layout.rules.sections.dividers.spacing_policy import (
    DefinitionSpan,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.spacing_policy import (
    expected_blank_after_divider,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.spacing_policy import (
    expected_blank_before_divider,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.spacing_policy import (
    top_level_definition_spans,
)
from di_effect_tooling.repo.module_layout.rules.sections.parsing import count_blank_after
from di_effect_tooling.repo.module_layout.rules.sections.parsing import count_blank_before
from di_effect_tooling.repo.module_layout.rules.sections.parsing import skip_blank_lines

# ============================================================================
# Public API
# ============================================================================


def divider_pair_violations(lines: List[str]) -> List[str]:
    """Return divider-pair violations."""
    issues: List[str] = []
    idx = 0
    while idx < len(lines):
        if lines[idx].rstrip() != DIVIDER_LINE:
            idx += 1
            continue
        header_idx = idx + 1
        while header_idx < len(lines) and lines[header_idx].strip() == '':
            header_idx += 1
        if header_idx >= len(lines) or not lines[header_idx].startswith('# '):
            issues.append('Section divider must be followed by a section header')
            idx = header_idx
            continue
        trailer_idx = header_idx + 1
        while trailer_idx < len(lines) and lines[trailer_idx].strip() == '':
            trailer_idx += 1
        if trailer_idx >= len(lines) or lines[trailer_idx].rstrip() != DIVIDER_LINE:
            issues.append('Section header must be closed by a divider line')
            idx = trailer_idx
            continue
        idx = trailer_idx + 1
    return issues


def divider_spacing_violations(lines: List[str], tree: ast.Module) -> List[str]:
    """Return divider-spacing violations."""
    issues: List[str] = []
    definition_spans = top_level_definition_spans(tree, len(lines))
    idx = 0
    while idx < len(lines):
        if lines[idx].rstrip() != DIVIDER_LINE:
            idx += 1
            continue

        header_idx = idx + 1
        if header_idx < len(lines) and lines[header_idx].strip() == '':
            issues.append('Blank line between divider and section header is not allowed')
            header_idx = skip_blank_lines(lines, header_idx)
        if header_idx >= len(lines) or not lines[header_idx].startswith('# '):
            idx = header_idx
            continue

        trailer_idx = header_idx + 1
        if trailer_idx < len(lines) and lines[trailer_idx].strip() == '':
            issues.append('Blank line between section header and divider is not allowed')
            trailer_idx = skip_blank_lines(lines, trailer_idx)
        if trailer_idx >= len(lines) or lines[trailer_idx].rstrip() != DIVIDER_LINE:
            idx = trailer_idx
            continue

        issues.extend(_divider_spacing_before(lines, idx, definition_spans))
        issues.extend(_divider_spacing_after(lines, trailer_idx, definition_spans))
        idx = trailer_idx + 1
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _divider_spacing_message(position: str, expected: int) -> str:
    if expected == DIVIDER_BLANK_ADJACENT:
        return (
            f'Divider block must be {position} by two blank lines when adjacent to '
            'a top-level def/class'
        )
    return f'Divider block must be {position} by a single blank line'


def _divider_spacing_before(
    lines: List[str],
    idx: int,
    definition_spans: List[DefinitionSpan],
) -> List[str]:
    issues: List[str] = []
    blank_before, before_idx = count_blank_before(lines, idx)
    if before_idx < 0:
        return issues
    expected = expected_blank_before_divider(before_idx, definition_spans)
    if blank_before != expected:
        issues.append(_divider_spacing_message('preceded', expected))
    return issues


def _divider_spacing_after(
    lines: List[str],
    trailer_idx: int,
    definition_spans: List[DefinitionSpan],
) -> List[str]:
    issues: List[str] = []
    blank_after, after_idx = count_blank_after(lines, trailer_idx)
    if after_idx >= len(lines):
        return issues
    expected = expected_blank_after_divider(after_idx, definition_spans)
    if blank_after != expected:
        issues.append(_divider_spacing_message('followed', expected))
    return issues
