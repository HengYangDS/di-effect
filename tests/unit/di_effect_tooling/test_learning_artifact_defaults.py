"""Tests for di_effect_tooling.repo.learning_artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.learning_artifact_defaults import LEARNING_ARTIFACTS_ROOT
from di_effect_tooling.repo.learning_artifact_defaults import LEARNING_INGEST_EVENTS_JSONL
from di_effect_tooling.repo.learning_artifact_defaults import LEARNING_INGEST_REPORT_JSON
from di_effect_tooling.repo.learning_artifact_defaults import LEARNING_SNAPSHOTS_DIR

# ============================================================================
# Tests
# ============================================================================


def test_learning_artifact_root_is_canonical():
    assert LEARNING_ARTIFACTS_ROOT == 'var/artifacts/learning'


def test_learning_paths_use_learning_root():
    assert LEARNING_SNAPSHOTS_DIR.startswith(LEARNING_ARTIFACTS_ROOT + '/')
    assert LEARNING_INGEST_REPORT_JSON.startswith(LEARNING_ARTIFACTS_ROOT + '/')
    assert LEARNING_INGEST_EVENTS_JSONL.startswith(LEARNING_ARTIFACTS_ROOT + '/')
