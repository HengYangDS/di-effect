"""Tests for di_effect_tooling.repo.openspec_taxonomy."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_taxonomy as module

# ============================================================================
# Tests
# ============================================================================


def test_extract_capability_purpose_uses_shared_normalization() -> None:
    text = '# Spec\n\n## Purpose\n\n---\nAlpha line\n\nBeta line\n\n## Requirements\n\n'

    assert module.extract_capability_purpose(text) == 'Alpha line Beta line'
