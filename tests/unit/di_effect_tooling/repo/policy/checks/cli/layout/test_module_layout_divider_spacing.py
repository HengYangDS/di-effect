"""Tests for module-layout divider spacing rules."""

# ============================================================================
# Imports
# ============================================================================

import ast

from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_LINE
from di_effect_tooling.repo.module_layout.rules.sections.dividers.structure import (
    divider_spacing_violations,
)

# ============================================================================
# Tests
# ============================================================================


def test_divider_spacing_requires_two_blank_lines_next_to_top_level_def() -> None:
    valid = f'"""Demo."""\n\n{DIVIDER_LINE}\n# Public API\n{DIVIDER_LINE}\n\n\ndef run() -> None:\n    """Run."""'
    invalid = valid.replace(f'{DIVIDER_LINE}\n\n\ndef run()', f'{DIVIDER_LINE}\n\ndef run()')

    assert divider_spacing_violations(valid.splitlines(), ast.parse(valid)) == []
    assert divider_spacing_violations(invalid.splitlines(), ast.parse(invalid)) == [
        'Divider block must be followed by two blank lines when adjacent to a top-level def/class'
    ]


def test_divider_spacing_counts_decorators_as_definition_adjacency() -> None:
    text = f'"""Demo."""\n\n{DIVIDER_LINE}\n# CLI\n{DIVIDER_LINE}\n\n\n@app.command()\ndef run() -> None:\n    """Run."""'
    invalid = text.replace(
        f'{DIVIDER_LINE}\n\n\n@app.command()', f'{DIVIDER_LINE}\n\n@app.command()'
    )

    assert divider_spacing_violations(text.splitlines(), ast.parse(text)) == []
    assert divider_spacing_violations(invalid.splitlines(), ast.parse(invalid)) == [
        'Divider block must be followed by two blank lines when adjacent to a top-level def/class'
    ]


def test_divider_spacing_requires_two_blank_lines_after_definition_before_divider() -> None:
    text = f'"""Demo."""\n\n{DIVIDER_LINE}\n# Public API\n{DIVIDER_LINE}\n\n\ndef run() -> None:\n    """Run."""\n\n\n{DIVIDER_LINE}\n# Private Helpers\n{DIVIDER_LINE}\n\n_VALUE = 1'
    invalid = text.replace(
        f'    """Run."""\n\n\n{DIVIDER_LINE}', f'    """Run."""\n\n{DIVIDER_LINE}'
    )

    assert divider_spacing_violations(text.splitlines(), ast.parse(text)) == []
    assert divider_spacing_violations(invalid.splitlines(), ast.parse(invalid)) == [
        'Divider block must be preceded by two blank lines when adjacent to a top-level def/class'
    ]


def test_divider_spacing_uses_adjacent_definition_spacing_before_next_divider() -> None:
    text = f'"""Demo."""\n\n{DIVIDER_LINE}\n# Public API\n{DIVIDER_LINE}\n\n\ndef run() -> None:\n    """Run."""\n\n\nVALUE = 1\n\n{DIVIDER_LINE}\n# Private Helpers\n{DIVIDER_LINE}\n\n_VALUE = 1'

    assert divider_spacing_violations(text.splitlines(), ast.parse(text)) == []
