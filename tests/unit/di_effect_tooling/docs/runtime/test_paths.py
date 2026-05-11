"""Focused tests for ``di_effect_tooling.docs.runtime.paths`` path normalization."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.docs.runtime.paths import is_ssot_doc_path

# ============================================================================
# Tests
# ============================================================================


def test_is_ssot_doc_path_accepts_dot_slash_scope() -> None:
    assert is_ssot_doc_path('./docs/guides/reference/spec-workflow.md') is True


def test_is_ssot_doc_path_preserves_dot_prefixed_docs_dirname() -> None:
    assert (
        is_ssot_doc_path('./.docs/guides/reference/spec-workflow.md', docs_dirname='.docs') is True
    )
    assert is_ssot_doc_path('docs/guides/reference/spec-workflow.md', docs_dirname='.docs') is False
