"""Tests for agent harness review trigger proof references."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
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
    ('mutate', 'expected_suffix'),
    [
        (
            lambda row: row.__setitem__('owner_surface', 'missing-surface'),
            'owner_surface must reference a declared surface family',
        ),
        (
            lambda row: row.__setitem__('proof_refs', []),
            'proof_refs must be a non-empty list',
        ),
        (
            lambda row: row.__setitem__('proof_refs', ['docs/missing.md']),
            'proof_refs missing repository artifact: docs/missing.md',
        ),
    ],
)
def test_collect_agent_harness_surface_map_issues_flags_review_trigger_routing_proof(
    tmp_path: Path,
    mutate: Callable[[dict[str, object]], None],
    expected_suffix: str,
) -> None:
    payload = _valid_payload()
    rows = list(cast('list[dict[str, object]]', payload['review_triggers']))
    row = dict(rows[0])
    mutate(row)
    rows[0] = row
    payload['review_triggers'] = rows
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        f'review_triggers[new-harness-surface].{expected_suffix}'
    ) in issues
