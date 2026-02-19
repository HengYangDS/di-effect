"""Tests for optional dependency handle layout rules."""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List

from scripts.checks import check_module_layout

# ============================================================================
# Helpers
# ============================================================================


def _issues_for(code: str) -> List[str]:
    """Internal helper for issues for."""
    tree = ast.parse(code)
    return check_module_layout._optional_handle_violations(tree, 'library')


# ============================================================================
# Tests
# ============================================================================


def test_optional_handles_require_private_names():
    code = "X = optional('foo')\n"
    assert _issues_for(code)


def test_private_optional_handles_pass():
    code = "_X = optional('foo')\n"
    assert _issues_for(code) == []


def test_non_optional_assignments_pass():
    code = 'X = 1\n'
    assert _issues_for(code) == []
