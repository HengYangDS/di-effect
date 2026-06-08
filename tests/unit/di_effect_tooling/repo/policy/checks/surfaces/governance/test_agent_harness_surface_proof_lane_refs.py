"""Focused tests for agent-harness surface proof lane refs."""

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


def test_collect_agent_harness_surface_map_issues_flags_missing_surface_proof_lane_refs(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    first = deepcopy(payload['surface_families'][0])
    first.pop('proof_lane_refs')
    payload['surface_families'][0] = first
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: surface_families[tao].'
        'proof_lane_refs must be a non-empty list'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_external_surface_proof_lane_refs(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    first = deepcopy(payload['surface_families'][0])
    first['proof_lane_refs'] = ['https://example.com/proof']
    payload['surface_families'][0] = first
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: surface_families[tao].'
        'proof_lane_refs must reference repository artifacts: https://example.com/proof'
    ) in issues
