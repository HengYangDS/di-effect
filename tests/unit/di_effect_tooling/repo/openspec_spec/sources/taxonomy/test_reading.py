"""Tests for taxonomy reading owner."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_spec.sources.taxonomy.reading as reading_module

# ============================================================================
# Tests
# ============================================================================


def test_extract_capability_purpose_uses_shared_normalization() -> None:
    text = '# Spec\n\n## Purpose\n\n---\nAlpha line\n\nBeta line\n\n## Requirements\n\n'

    assert reading_module.extract_capability_purpose(text) == 'Alpha line Beta line'
