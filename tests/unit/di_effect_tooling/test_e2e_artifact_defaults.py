"""Tests for di_effect_tooling.repo.e2e_artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.e2e_artifact_defaults import E2E_AIRFLOW_ARTIFACTS_DIR
from di_effect_tooling.repo.e2e_artifact_defaults import E2E_ARTIFACTS_ROOT

# ============================================================================
# Tests
# ============================================================================


def test_e2e_artifact_root_is_canonical():
    assert E2E_ARTIFACTS_ROOT == 'var/artifacts/e2e'


def test_airflow_e2e_path_uses_e2e_root():
    assert E2E_AIRFLOW_ARTIFACTS_DIR.startswith(E2E_ARTIFACTS_ROOT + '/')
