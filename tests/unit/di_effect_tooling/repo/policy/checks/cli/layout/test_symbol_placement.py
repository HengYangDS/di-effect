"""Tests for module-layout symbol section placement."""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List

import di_effect_tooling.repo.policy.checks.cli.layout.module_layout as check_module_layout
from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_LINE
from di_effect_tooling.repo.module_layout.rules.sections.symbol_placement import (
    private_symbol_section_violations,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _schema() -> dict:
    """Load the canonical module-layout schema."""
    return check_module_layout.runtime_load_schema(check_module_layout.SCHEMA_PATH)


def _section_source(section: str) -> List[str]:
    return [
        DIVIDER_LINE,
        f'# {section}',
        DIVIDER_LINE,
        '',
        'class _PrivateFacade:',
        '    pass',
        '',
    ]


# ============================================================================
# Tests
# ============================================================================


def test_public_api_section_rejects_private_class_symbols() -> None:
    lines = _section_source('Public API')
    tree = ast.parse('\n'.join(lines))

    assert private_symbol_section_violations(
        tree,
        lines,
        'library',
        _schema(),
        targeted=True,
    ) == ['Private symbol "_PrivateFacade" must not live in the Public API section']


def test_private_helper_section_allows_private_class_symbols() -> None:
    lines = _section_source('Private Helpers')
    tree = ast.parse('\n'.join(lines))

    assert private_symbol_section_violations(tree, lines, 'library', _schema(), targeted=True) == []
