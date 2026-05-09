"""Tests for registry completeness governance helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.docs.governance.registry.completeness import check_registry_completeness
from di_effect_tooling.repo.docs.governance.registry.completeness import (
    visible_registry_completeness_issues,
)
from tests._toml import write_toml_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_check_registry_completeness_passes_for_complete_entries(tmp_path: Path) -> None:
    registry_path = tmp_path / 'registry.toml'
    write_toml_mapping_file(
        registry_path,
        {
            'documents': [
                {
                    'path': 'a.md',
                    'knowledge_class': 'reference',
                    'authority': 'canonical',
                    'render': 'sphinx',
                    'portal': True,
                }
            ]
        },
    )

    assert check_registry_completeness(registry_path) == []


def test_check_registry_completeness_detects_missing_fields(tmp_path: Path) -> None:
    registry_path = tmp_path / 'registry.toml'
    write_toml_mapping_file(
        registry_path,
        {
            'documents': [
                {
                    'path': 'a.md',
                    'knowledge_class': 'reference',
                }
            ]
        },
    )

    violations = check_registry_completeness(registry_path)

    assert len(violations) == 1
    assert 'authority' in violations[0]
    assert 'render' in violations[0]
    assert 'portal' in violations[0]


def test_check_registry_completeness_accepts_retired_entries_key(tmp_path: Path) -> None:
    registry_path = tmp_path / 'registry.toml'
    write_toml_mapping_file(
        registry_path,
        {
            'entries': [{'path': 'b.md'}],
        },
    )

    violations = check_registry_completeness(registry_path)

    assert len(violations) == 1
    assert 'knowledge_class' in violations[0]


def test_visible_registry_completeness_issues_truncates_long_lists() -> None:
    issues = [f'issue-{index}' for index in range(25)]

    visible = visible_registry_completeness_issues(issues, limit=3)

    assert visible == ['issue-0', 'issue-1', 'issue-2', '... and 22 more']
