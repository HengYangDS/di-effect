"""Tests for di_effect_tooling.repo.package_init_boundary_analysis."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.package_init_boundary_analysis as module

# ============================================================================
# Tests
# ============================================================================


def test_boundary_only_package_init_text_accepts_docstring_only() -> None:
    assert (
        module.boundary_only_package_init_text(
            '"""Boundary-only package."""\n',
            package_root_name='pkg_demo',
        )
        is True
    )


def test_boundary_only_package_init_text_accepts_pytest_plugins_assignment() -> None:
    text = '\n'.join(
        [
            '"""Boundary-only package."""',
            '',
            '__all__ = []',
            '',
            'pytest_plugins = ["pkg_demo.fixtures"]',
            '',
        ]
    )

    assert module.boundary_only_package_init_text(text, package_root_name='pkg_demo') is True


def test_boundary_only_package_init_text_rejects_same_package_import() -> None:
    text = 'from pkg_demo.resources import resolver\n'

    assert module.boundary_only_package_init_text(text, package_root_name='pkg_demo') is False
    assert module.scan_package_init_text(text, package_root_name='pkg_demo') == [
        (1, module.SAME_PACKAGE_IMPORT_MESSAGE)
    ]


def test_is_package_init_boundary_exempt_matches_policy_patterns(monkeypatch) -> None:
    monkeypatch.setattr(
        module,
        'PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS',
        ('packages/*/src/pkg_demo/facade/__init__.py',),
    )

    assert (
        module.is_package_init_boundary_exempt('packages/pkg-demo/src/pkg_demo/facade/__init__.py')
        is True
    )
    assert (
        module.is_package_init_boundary_exempt('packages/pkg-demo/src/pkg_demo/other/__init__.py')
        is False
    )
