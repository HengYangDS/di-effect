"""Tests for di_effect_tooling.repo.artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.artifact_defaults import CANONICAL_COMPLETION_SHELLS
from di_effect_tooling.repo.artifact_defaults import COMPLETIONS_ARTIFACTS_ROOT

# ============================================================================
# Tests
# ============================================================================


def test_completions_artifact_root_is_canonical() -> None:
    assert COMPLETIONS_ARTIFACTS_ROOT == 'var/artifacts/completions'


def test_canonical_completion_shells_are_host_stable() -> None:
    assert CANONICAL_COMPLETION_SHELLS == ('bash',)
