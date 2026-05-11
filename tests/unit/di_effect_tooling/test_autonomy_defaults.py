"""Tests for di_effect_tooling.repo.autonomy.artifacts."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.autonomy.artifacts.acceptance import (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_ARCHIVE_DIR,
)
from di_effect_tooling.repo.autonomy.artifacts.acceptance import (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_DIR,
)
from di_effect_tooling.repo.autonomy.artifacts.acceptance import (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_INDEX_JSONL,
)
from di_effect_tooling.repo.autonomy.artifacts.acceptance import (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_LATEST_JSON,
)
from di_effect_tooling.repo.autonomy.artifacts.base import AUTONOMY_ARTIFACTS_ROOT
from di_effect_tooling.repo.autonomy.artifacts.paths import AUTONOMY_RUNTIME_REPORT_JSON
from di_effect_tooling.repo.autonomy.artifacts.temporal import AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON

# ============================================================================
# Tests
# ============================================================================


def test_autonomy_artifact_root_is_canonical() -> None:
    assert AUTONOMY_ARTIFACTS_ROOT == 'var/artifacts/autonomy'


def test_autonomy_report_paths_use_root_prefix() -> None:
    assert AUTONOMY_RUNTIME_REPORT_JSON.startswith(AUTONOMY_ARTIFACTS_ROOT + '/')
    assert AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON.startswith(AUTONOMY_ARTIFACTS_ROOT + '/')


def test_problem_triggered_acceptance_paths_are_consistent() -> None:
    assert AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_DIR.startswith(AUTONOMY_ARTIFACTS_ROOT + '/')
    assert AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_LATEST_JSON.startswith(
        AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_DIR + '/'
    )
    assert AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_ARCHIVE_DIR.startswith(
        AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_DIR + '/'
    )
    assert AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_INDEX_JSONL.startswith(
        AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_DIR + '/'
    )
