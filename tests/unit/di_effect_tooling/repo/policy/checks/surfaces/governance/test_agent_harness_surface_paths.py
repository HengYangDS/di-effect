"""Focused tests for agent-harness surface canonical paths."""

# ============================================================================
# Imports
# ============================================================================

from copy import deepcopy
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


def test_collect_agent_harness_surface_map_issues_flags_missing_non_runtime_path(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    first = deepcopy(payload['surface_families'][0])
    first['canonical_paths'] = ['docs/missing.md']
    payload['surface_families'][0] = first
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: surface_families[tao].'
        'canonical_paths missing path: docs/missing.md'
    ) in issues
