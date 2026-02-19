"""Tests for module layout divider rules."""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List

from scripts.checks import check_module_layout

# ============================================================================
# Helpers
# ============================================================================


def _issues_for_spacing(code: str) -> List[str]:
    """Internal helper for issues for spacing."""
    tree = ast.parse(code)
    lines = code.splitlines()
    return check_module_layout._divider_spacing_violations(lines, tree)


# ============================================================================
# Tests
# ============================================================================


def test_divider_spacing_requires_two_blanks_before_public_def():
    divider = check_module_layout.DIVIDER_LINE
    code = '\n'.join(
        [
            '"""Doc."""',
            '',
            divider,
            '# Imports',
            divider,
            '',
            'import os',
            '',
            divider,
            '# Public API',
            divider,
            '',
            '',
            'def foo():',
            '    return 1',
        ]
    )
    assert _issues_for_spacing(code) == []


def test_divider_spacing_flags_single_blank_before_public_def():
    divider = check_module_layout.DIVIDER_LINE
    code = '\n'.join(
        [
            '"""Doc."""',
            '',
            divider,
            '# Imports',
            divider,
            '',
            'import os',
            '',
            divider,
            '# Public API',
            divider,
            '',
            'def foo():',
            '    return 1',
        ]
    )
    issues = _issues_for_spacing(code)
    assert any('two blank lines' in issue for issue in issues)


def test_divider_spacing_allows_single_blank_before_assignment():
    divider = check_module_layout.DIVIDER_LINE
    code = '\n'.join(
        [
            '"""Doc."""',
            '',
            divider,
            '# Imports',
            divider,
            '',
            'import os',
            '',
            divider,
            '# Types and Constants',
            divider,
            '',
            'VALUE = 1',
        ]
    )
    assert _issues_for_spacing(code) == []


def test_section_repeat_is_flagged():
    divider = check_module_layout.DIVIDER_LINE
    code = '\n'.join(
        [
            '"""Doc."""',
            '',
            divider,
            '# Public API',
            divider,
            '',
            '',
            'def foo():',
            '    return 1',
            '',
            divider,
            '# Public API',
            divider,
            '',
            '',
            'def bar():',
            '    return 2',
        ]
    )
    issues = check_module_layout._section_repeat_violations(code.splitlines())
    assert any('must not repeat' in issue for issue in issues)
