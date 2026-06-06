"""Tests for agent harness surface-map schema version governance."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map as module
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces.governance.test_agent_harness import (
    _valid_payload,
)
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces.governance.test_agent_harness import (
    _write_valid_repo,
)

# ============================================================================
# Tests
# ============================================================================


def test_collect_agent_harness_surface_map_issues_flags_stale_schema_version(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['schema_version'] = module.MAP_SCHEMA_VERSION - 1
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: schema_version must be '
        f'{module.MAP_SCHEMA_VERSION}'
    ) in issues
