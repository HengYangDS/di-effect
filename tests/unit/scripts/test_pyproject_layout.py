"""Tests for pyproject layout helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.packaging._pyproject_layout_support as _pyproject_layout_support

# ============================================================================
# Tests
# ============================================================================


def test_order_variants_prefers_baseline_first():
    deps = [
        "foo==1.0; python_version < '3.7'",
        "foo>=1.0; python_version >= '3.7'",
    ]

    assert _pyproject_layout_support._order_variants(deps) == [
        "foo==1.0; python_version < '3.7'",
        "foo>=1.0; python_version >= '3.7'",
    ]


def test_order_variants_keeps_original_when_mixed_markers():
    deps = [
        "foo==1.0; python_version < '3.7'",
        "foo==1.0; sys_platform == 'win32'",
    ]

    assert _pyproject_layout_support._order_variants(deps) == deps
