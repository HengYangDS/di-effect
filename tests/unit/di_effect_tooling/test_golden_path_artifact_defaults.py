"""Tests for di_effect_tooling.repo.golden_path_artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.golden_path_artifact_defaults import GOLDEN_PATH_ARTIFACTS_ROOT

# ============================================================================
# Tests
# ============================================================================


def test_golden_path_artifact_root_is_canonical():
    assert GOLDEN_PATH_ARTIFACTS_ROOT == 'var/artifacts/golden_path'
