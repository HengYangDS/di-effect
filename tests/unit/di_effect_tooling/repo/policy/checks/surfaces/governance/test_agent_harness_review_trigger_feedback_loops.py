"""Tests for agent harness review-trigger feedback-loop refs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import cast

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


def test_collect_agent_harness_surface_map_issues_requires_review_trigger_feedback_loop_refs(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    triggers = list(cast('list[dict[str, object]]', payload['review_triggers']))
    triggers[0] = {**triggers[0], 'feedback_loop_refs': []}
    payload['review_triggers'] = triggers
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'review_triggers[new-harness-surface].feedback_loop_refs must be a non-empty list'
    ) in issues


def test_collect_agent_harness_surface_map_issues_requires_declared_feedback_loop_refs(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    triggers = list(cast('list[dict[str, object]]', payload['review_triggers']))
    triggers[0] = {**triggers[0], 'feedback_loop_refs': ['missing-loop']}
    payload['review_triggers'] = triggers
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'review_triggers[new-harness-surface].feedback_loop_refs references '
        'unknown feedback loop: missing-loop'
    ) in issues
