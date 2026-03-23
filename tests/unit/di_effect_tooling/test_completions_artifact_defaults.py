"""Tests for di_effect_tooling.repo.completions_artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.completions_artifact_defaults import COMPLETIONS_ARTIFACTS_ROOT

# ============================================================================
# Tests
# ============================================================================


def test_completions_artifact_root_is_canonical():
    assert COMPLETIONS_ARTIFACTS_ROOT == 'var/artifacts/completions'
