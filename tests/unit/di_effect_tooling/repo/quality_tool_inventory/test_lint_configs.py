"""Tests for quality-tool inventory lint config collection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.quality_tool_inventory.sources.lint_configs import (
    collect_lint_config_inventory,
)
from di_effect_tooling.runtime.shape import mapping_or_empty
from tests._toml import write_toml_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_collect_lint_config_inventory_summarizes_ruff_rule_posture(tmp_path: Path) -> None:
    write_toml_mapping_file(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'ruff': {
                    'target-version': 'py312',
                    'line-length': 100,
                    'lint': {
                        'preview': True,
                        'explicit-preview-rules': True,
                        'select': ['F', 'E'],
                        'extend-select': ['RUF100', 'TC001'],
                        'ignore': ['E501'],
                        'per-file-ignores': {'tests/**/*.py': ['S101', 'D']},
                        'flake8-quotes': {'inline-quotes': 'single'},
                    },
                    'format': {
                        'quote-style': 'single',
                        'indent-style': 'space',
                        'line-ending': 'lf',
                        'docstring-code-format': True,
                        'docstring-code-line-length': 'dynamic',
                    },
                }
            }
        },
    )
    write_toml_mapping_file(
        tmp_path / '.config/lint/python/ruff-strict.toml',
        {'extend': '../../../pyproject.toml', 'lint': {'extend-select': ['ANN', 'PTH']}},
        ensure_parent=True,
    )

    payload = collect_lint_config_inventory(tmp_path)
    ruff = mapping_or_empty(payload.get('ruff'))

    assert payload['file_count'] == 1
    assert ruff['target_version'] == 'py312'
    assert ruff['preview'] is True
    assert ruff['explicit_preview_rules'] is True
    assert ruff['blocking_selector_count'] == 4
    assert ruff['strict_extend_select_count'] == 2
    assert ruff['ignore_count'] == 1
    assert ruff['quote_formatter_aligned'] is True
    assert ruff['per_file_ignore_count'] == 1
    assert ruff['per_file_ignore_rule_total'] == 2
    assert ruff['selector_sets'] == [
        {'name': 'select', 'count': 2, 'selectors': ['F', 'E']},
        {'name': 'extend-select', 'count': 2, 'selectors': ['RUF100', 'TC001']},
        {'name': 'strict-extend-select', 'count': 2, 'selectors': ['ANN', 'PTH']},
        {'name': 'ignore', 'count': 1, 'selectors': ['E501']},
    ]
    assert ruff['per_file_ignores'] == [
        {'path': 'tests/**/*.py', 'rule_count': 2, 'rules': ['S101', 'D']}
    ]
