"""Tests for agent harness worktree hygiene review triggers."""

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


def test_collect_agent_harness_surface_map_issues_flags_missing_worktree_hygiene_trigger(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['review_triggers'] = [
        item
        for item in payload['review_triggers']
        if item['id'] != 'dirty-handoff-worktree-residue'
    ]
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: review_triggers missing ids: '
        "['dirty-handoff-worktree-residue']"
    ) in issues
