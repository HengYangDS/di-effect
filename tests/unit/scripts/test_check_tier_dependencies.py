"""Tests for tier dependency checks."""

# ============================================================================
# Imports
# ============================================================================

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
