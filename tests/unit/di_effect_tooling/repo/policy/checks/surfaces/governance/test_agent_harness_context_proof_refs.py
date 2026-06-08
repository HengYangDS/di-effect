"""Tests for agent harness context proof references."""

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
    ('field', 'expected_id', 'proof_refs', 'expected_suffix'),
    [
        ('completeness_tests', 'not-one-surface', [], 'must be a non-empty list'),
        (
            'completeness_tests',
            'not-one-surface',
            ['docs/missing.md'],
            'missing repository artifact: docs/missing.md',
        ),
        ('coverage_findings', 'coverage-wide-harness', [], 'must be a non-empty list'),
        (
            'coverage_findings',
            'coverage-wide-harness',
            ['docs/missing.md'],
            'missing repository artifact: docs/missing.md',
        ),
    ],
)
def test_collect_agent_harness_surface_map_issues_flags_context_proof_ref_issues(
    tmp_path: Path,
    field: str,
    expected_id: str,
    proof_refs: list[str],
    expected_suffix: str,
) -> None:
    payload = _valid_payload()
    rows = list(cast('list[dict[str, object]]', payload[field]))
    row = dict(rows[0])
    row['proof_refs'] = proof_refs
    rows[0] = row
    payload[field] = rows
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        f'{field}[{expected_id}].proof_refs {expected_suffix}'
    ) in issues
