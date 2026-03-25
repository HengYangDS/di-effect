"""Tests for scripts.checks.check_package_build_targets."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_package_build_targets as check

# ============================================================================
# Helpers
# ============================================================================


def _valid_targets():
    return {
        'tool': {
            'hatch': {
                'build': {
                    'targets': {
                        'wheel': {
                            'include': ['/src/di_effect_pkg_a'],
                            'sources': ['src'],
                            'force-include': {
                                '../../LICENSE': 'LICENSE',
                                '../../NOTICE': 'NOTICE',
                            },
                        },
                        'sdist': {
                            'force-include': {
                                '../../LICENSE': 'LICENSE',
                                '../../NOTICE': 'NOTICE',
                            },
                        },
                    }
                }
            }
        }
    }


# ============================================================================
# Tests
# ============================================================================


def test_validate_targets_accepts_force_include():
    errors = []
    check._validate_targets(  # noqa: SLF001
        _valid_targets(),
        project_name='di-effect-pkg-a',
        rel_path='packages/pkg-a/pyproject.toml',
        errors=errors,
    )
    assert errors == []


def test_validate_targets_flags_missing_sdist_force_include():
    data = _valid_targets()
    data['tool']['hatch']['build']['targets']['sdist'] = {}
    errors = []
    check._validate_targets(  # noqa: SLF001
        data,
        project_name='di-effect-pkg-a',
        rel_path='packages/pkg-a/pyproject.toml',
        errors=errors,
    )
    assert any('sdist.force-include' in error for error in errors)
