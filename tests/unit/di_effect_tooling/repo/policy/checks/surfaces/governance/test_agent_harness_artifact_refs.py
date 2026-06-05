"""Focused tests for agent-harness artifact reference fragment validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map as module
from tests._factories import write_text_fixture
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces.governance.test_agent_harness import (
    _decided_maintenance_question,
)
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces.governance.test_agent_harness import (
    _valid_payload,
)
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces.governance.test_agent_harness import (
    _write_valid_repo,
)

# ============================================================================
# Tests
# ============================================================================


def test_collect_agent_harness_surface_map_issues_flags_stale_conversation_anchor(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    constraints = list(payload['conversation_constraints'])
    constraint = dict(constraints[0])
    constraint['covered_by'] = ['docs/harness-proof.md#missing-section']
    constraints[0] = constraint
    payload['conversation_constraints'] = constraints
    _write_valid_repo(tmp_path, payload)
    write_text_fixture(tmp_path / 'docs' / 'harness-proof.md', '# Proof\n\n## Local Section\n')

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'conversation_constraints[best-practice-research].covered_by anchor '
        '#missing-section does not exist: docs/harness-proof.md#missing-section'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_maintenance_stale_proof_anchor(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    questions = list(payload['maintenance_questions'])
    question = _decided_maintenance_question('strong-claim-chronicle-evidence')
    question['proof_refs'] = ['openspec/specs/agent-surface-contracts/spec.md#missing-requirement']
    questions[1] = question
    payload['maintenance_questions'] = questions
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'maintenance_questions[strong-claim-chronicle-evidence].proof_refs anchor '
        '#missing-requirement does not exist: '
        'openspec/specs/agent-surface-contracts/spec.md#missing-requirement'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_feedback_loop_stale_proof_anchor(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    loop = dict(payload['feedback_loops'][0])
    loop['proof_refs'] = ['openspec/specs/agent-surface-contracts/spec.md#missing-loop']
    payload['feedback_loops'] = [loop]
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'feedback_loops[test-first-feedback-loop].proof_refs anchor #missing-loop does not exist: '
        'openspec/specs/agent-surface-contracts/spec.md#missing-loop'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_residue_stale_proof_anchor(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    residue = dict(payload['residue_status'][1])
    residue['proof_refs'] = ['openspec/specs/agent-surface-contracts/spec.md#missing-residue']
    payload['residue_status'][1] = residue
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'residue_status[agent-harness-surface-map].proof_refs anchor '
        '#missing-residue does not exist: '
        'openspec/specs/agent-surface-contracts/spec.md#missing-residue'
    ) in issues
