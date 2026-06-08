"""Tests for agent harness conversation proof references."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import cast

import pytest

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


@pytest.mark.parametrize(
    ('proof_refs', 'expected_suffix'),
    [
        ([], 'must be a non-empty list'),
        (['docs/missing.md'], 'missing repository artifact: docs/missing.md'),
    ],
)
def test_collect_agent_harness_surface_map_issues_flags_conversation_proof_ref_issues(
    tmp_path: Path,
    proof_refs: list[str],
    expected_suffix: str,
) -> None:
    payload = _valid_payload()
    rows = list(cast('list[dict[str, object]]', payload['conversation_constraints']))
    row = dict(rows[0])
    row['proof_refs'] = proof_refs
    rows[0] = row
    payload['conversation_constraints'] = rows
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        f'conversation_constraints[best-practice-research].proof_refs {expected_suffix}'
    ) in issues
