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
    text = f'"""Cyclopts CLI module."""\n\n{DIVIDER_LINE}\n# Imports\n{DIVIDER_LINE}\n\nfrom di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main\n\n{DIVIDER_LINE}\n# CLI\n{DIVIDER_LINE}\n\napp = object()\n\n{DIVIDER_LINE}\n# Main\n{DIVIDER_LINE}\n\nmain = cyclopts_app_main(app)'
    lines = text.splitlines()
    tree = ast.parse(text)

    assert main_section_violations(tree, lines, 'package_cli') == []
