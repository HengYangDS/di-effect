"""Tests for module-layout name-shape rules."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.module_layout.rules.surfaces.name_shape import (
    module_name_shape_violations,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _schema() -> dict:
    return {
        'name_shape': {
            'contexts': ['library'],
            'max_stem_length': 42,
            'max_token_count': 5,
            'level': 'error',
            'targeted_only': True,
        },
    }


def _module_path(name: str) -> Path:
    return Path('packages') / 'demo' / '{0}.py'.format(name)


# ============================================================================
# Tests
# ============================================================================


def test_module_name_shape_reports_suffix_heavy_library_module() -> None:
    issues, warnings = module_name_shape_violations(
        _module_path('quality_tool_inventory_markdown_source_rendering'),
        'library',
        _schema(),
        targeted=True,
    )

    assert warnings == []
    assert issues == [
        (
            'Module name "quality_tool_inventory_markdown_source_rendering" is suffix-heavy '
            '(6 tokens, 48 chars); use a subpackage namespace, owner slice, or role membrane '
            'instead of a flat suffix chain'
        )
    ]


def test_module_name_shape_ignores_non_configured_context() -> None:
    issues, warnings = module_name_shape_violations(
        _module_path('quality_tool_inventory_markdown_source_rendering'),
        'test',
        _schema(),
        targeted=True,
    )

    assert issues == []
    assert warnings == []


def test_module_name_shape_respects_targeted_only_policy() -> None:
    issues, warnings = module_name_shape_violations(
        _module_path('quality_tool_inventory_markdown_source_rendering'),
        'library',
        _schema(),
        targeted=False,
    )

    assert issues == []
    assert warnings == []


def test_module_name_shape_can_emit_warning_level() -> None:
    schema = _schema()
    schema['name_shape']['max_token_count'] = 4
    schema['name_shape']['level'] = 'warning'

    issues, warnings = module_name_shape_violations(
        _module_path('quality_tool_inventory_markdown_source'),
        'library',
        schema,
        targeted=True,
    )

    assert issues == []
    assert len(warnings) == 1
