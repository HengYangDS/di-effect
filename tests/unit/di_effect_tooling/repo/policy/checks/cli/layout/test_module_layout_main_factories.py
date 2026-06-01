"""Tests for module-layout canonical main factories."""

# ============================================================================
# Imports
# ============================================================================

import ast

from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_LINE
from di_effect_tooling.repo.module_layout.rules.execution.entrypoints.main import (
    main_section_violations,
)

# ============================================================================
# Tests
# ============================================================================


def test_main_section_accepts_canonical_cyclopts_main_declaration() -> None:
    text = '\n'.join(
        [
            '"""Cyclopts CLI module."""',
            '',
            DIVIDER_LINE,
            '# Imports',
            DIVIDER_LINE,
            '',
            'from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main',
            '',
            DIVIDER_LINE,
            '# CLI',
            DIVIDER_LINE,
            '',
            'app = object()',
            '',
            DIVIDER_LINE,
            '# Main',
            DIVIDER_LINE,
            '',
            'main = cyclopts_app_main(app)',
        ]
    )
    lines = text.splitlines()
    tree = ast.parse(text)

    assert main_section_violations(tree, lines, 'package_cli') == []
