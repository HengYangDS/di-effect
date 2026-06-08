"""Tests for module-layout section rendering."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.module_layout.normalization.sections.rendering import render_sections

# ============================================================================
# Tests
# ============================================================================


def test_render_sections_keeps_multiline_decorator_attached_to_function() -> None:
    lines = render_sections(
        [],
        [
            (
                'Public API',
                [
                    '@app.command(',
                    "    name='run',",
                    ')',
                    '',
                    'def run() -> None:',
                    '    """Run the command."""',
                    '    return None',
                ],
            )
        ],
        [],
    )

    assert 'def run() -> None:' in lines
    assert lines[lines.index(')') + 1] == 'def run() -> None:'


def test_render_sections_keeps_multiline_decorator_attached_to_stacked_decorator() -> None:
    lines = render_sections(
        [],
        [
            (
                'Public API',
                [
                    '@pytest.mark.requires_env(',
                    "    'TOKEN',",
                    ')',
                    '',
                    '@pytest.mark.e2e',
                    'def test_example() -> None:',
                    '    """Run the example."""',
                    '    return None',
                ],
            )
        ],
        [],
    )

    assert lines[lines.index(')') + 1] == '@pytest.mark.e2e'
    assert lines[lines.index('@pytest.mark.e2e') + 1] == 'def test_example() -> None:'


def test_render_sections_leaves_plain_cli_state_spacing_to_formatter() -> None:
    lines = render_sections(
        [],
        [
            (
                'CLI',
                [
                    '@frozen',
                    'class _Defaults:',
                    '    """Default option values."""',
                    '',
                    '    enabled: bool = True',
                    '_DEFAULTS = _Defaults()',
                ],
            )
        ],
        [],
    )

    assert (
        lines[lines.index('    enabled: bool = True') + 1 : lines.index('_DEFAULTS = _Defaults()')]
        == []
    )


def test_render_sections_separates_cli_state_from_command_definition() -> None:
    lines = render_sections(
        [],
        [
            (
                'CLI',
                [
                    "app = typer.Typer(help='Demo.', add_completion=False)",
                    '',
                    '@app.command()',
                    'def run() -> int:',
                    '    """Run."""',
                    '    return 0',
                ],
            )
        ],
        [],
    )

    assert lines[
        lines.index("app = typer.Typer(help='Demo.', add_completion=False)") + 1 : lines.index(
            '@app.command()'
        )
    ] == [
        '',
        '',
    ]


def test_render_sections_uses_two_blank_lines_near_top_level_defs() -> None:
    lines = render_sections(
        ['"""Module."""'],
        [
            (
                'Public API',
                [
                    'def run() -> int:',
                    '    """Run."""',
                    '    return 1',
                ],
            ),
            (
                'Private Helpers',
                [
                    'def _helper() -> int:',
                    '    return 1',
                ],
            ),
        ],
        [],
    )

    public_header = lines.index('# Public API')
    public_divider = public_header + 1
    private_header = lines.index('# Private Helpers')
    assert lines[public_divider + 1 : lines.index('def run() -> int:')] == ['', '']
    assert lines[lines.index('    return 1') + 1 : private_header - 1] == ['', '']


def test_render_sections_uses_two_blank_lines_before_decorated_definition() -> None:
    lines = render_sections(
        [],
        [
            (
                'CLI',
                [
                    '@app.command()',
                    'def run() -> int:',
                    '    """Run."""',
                    '    return 0',
                ],
            )
        ],
        [],
    )

    header = lines.index('# CLI')
    divider = header + 1
    assert lines[divider + 1 : lines.index('@app.command()')] == ['', '']


def test_render_sections_does_not_inject_top_level_definition_gaps() -> None:
    lines = render_sections(
        [],
        [
            (
                'Public API',
                [
                    'VALUE = 1',
                    'def run() -> int:',
                    '    """Run."""',
                    '    return VALUE',
                ],
            )
        ],
        [],
    )

    assert lines[lines.index('VALUE = 1') + 1] == 'def run() -> int:'


def test_render_sections_uses_single_blank_after_definition_bindings_state() -> None:
    lines = render_sections(
        [],
        [
            (
                'Definition Bindings',
                [
                    'class _Protocol:',
                    '    """Protocol."""',
                    '    pass',
                    '',
                    'FACTORY = object()',
                ],
            ),
            (
                'Public API',
                [
                    'VALUE = 1',
                ],
            ),
        ],
        [],
    )

    public_header = lines.index('# Public API')
    assert lines[lines.index('FACTORY = object()') + 1 : public_header - 1] == ['']


def test_render_sections_preserves_existing_import_group_boundaries() -> None:
    lines = render_sections(
        [],
        [
            (
                'Imports',
                [
                    'from typing import TypeVar',
                    '',
                    'from typing_extensions import Protocol',
                    '',
                    'import di_effect_tooling.repo.module_layout.runtime as runtime',
                ],
            )
        ],
        [],
    )

    assert lines[
        lines.index('from typing import TypeVar') : lines.index(
            'import di_effect_tooling.repo.module_layout.runtime as runtime'
        )
        + 1
    ] == [
        'from typing import TypeVar',
        '',
        'from typing_extensions import Protocol',
        '',
        'import di_effect_tooling.repo.module_layout.runtime as runtime',
    ]


def test_render_sections_does_not_invent_import_group_boundaries() -> None:
    lines = render_sections(
        [],
        [
            (
                'Imports',
                [
                    'from typing import TypeVar',
                    'from typing_extensions import Protocol',
                ],
            )
        ],
        [],
    )

    assert lines[lines.index('from typing import TypeVar') + 1] == (
        'from typing_extensions import Protocol'
    )
