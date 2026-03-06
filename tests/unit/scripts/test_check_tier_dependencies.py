"""Tests for tier dependency checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from scripts.checks import check_tier_dependencies

# ============================================================================
# Tests
# ============================================================================


def test_core_forbidden_dependencies_detects_attrs():
    project = {
        'dependencies': [
            'attrs>=22.0',
            'di-effect-compat>=0.3.0',
        ],
        'optional-dependencies': {},
    }

    assert check_tier_dependencies._core_forbidden_dependencies(project) == ['attrs']


def test_core_forbidden_dependencies_allows_compat_only():
    project = {
        'dependencies': [
            'di-effect-compat>=0.3.0',
            'pyrsistent>=0.18.0',
        ],
        'optional-dependencies': {
            'docs': ['sphinx>=7.2'],
        },
    }

    assert check_tier_dependencies._core_forbidden_dependencies(project) == []


def test_plan_path_uses_policy_candidates(tmp_path: Path, monkeypatch):
    candidate = tmp_path / 'docs' / 'custom' / 'plan.md'
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text('| package | dependencies |\n| --- | --- |\n', encoding='utf-8')
    monkeypatch.setattr(
        check_tier_dependencies,
        'TIER_DEPENDENCIES_PLAN_CANDIDATES',
        ('docs/custom/plan.md',),
    )

    assert check_tier_dependencies._plan_path(tmp_path) == candidate  # noqa: SLF001


def test_plan_path_raises_when_candidates_missing(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        check_tier_dependencies,
        'TIER_DEPENDENCIES_PLAN_CANDIDATES',
        ('docs/missing-a.md', 'docs/missing-b.md'),
    )

    with pytest.raises(FileNotFoundError) as exc:
        check_tier_dependencies._plan_path(tmp_path)  # noqa: SLF001
    assert 'docs/missing-a.md' in str(exc.value)
