"""Focused tests for agent-harness external-reference mechanism mapping."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from pathlib import Path

import pytest

from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.external_references import (
    collect_external_reference_issues,
)
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _payload_with_external_reference() -> dict[str, object]:
    return {
        'last_updated': '2026-06-05',
        'surface_families': [{'id': 'openspec'}],
        'external_reference_models': [
            _external_reference('openspec-upstream'),
            _external_reference('github-spec-kit'),
            _external_reference('superpowers'),
            _external_reference('mcp'),
        ],
    }


def _external_reference(row_id: str) -> dict[str, object]:
    return {
        'id': row_id,
        'name': row_id,
        'reference_url': f'https://example.com/{row_id}',
        'observed_date': '2026-06-05',
        'observed_pattern': row_id,
        'repo_decision': 'Use as reference evidence, not repository authority.',
        'mechanism_facets': ['spec-change-lifecycle'],
        'repo_projection_refs': ['surface_families'],
    }


# ============================================================================
# Tests
# ============================================================================


def test_collect_external_reference_issues_accepts_mechanism_mapping(tmp_path: Path) -> None:
    payload = _payload_with_external_reference()
    issues: list[str] = []

    collect_external_reference_issues(
        tmp_path,
        payload,
        issues,
        map_rel_path=Path('docs/_meta/agent_harness_surface_map.json'),
    )

    assert issues == []


@pytest.mark.parametrize(
    ('mutation', 'expected_issue'),
    [
        (
            lambda row: row.__setitem__('mechanism_facets', []),
            'external_reference_models[openspec-upstream].mechanism_facets must be non-empty',
        ),
        (
            lambda row: row.__setitem__('mechanism_facets', ['phase-gates']),
            'external_reference_models[openspec-upstream].mechanism_facets must use bounded '
            'facet ids',
        ),
        (
            lambda row: row.__setitem__('repo_projection_refs', []),
            'external_reference_models[openspec-upstream].repo_projection_refs must be non-empty',
        ),
        (
            lambda row: row.__setitem__('repo_projection_refs', ['missing_map_field']),
            'external_reference_models[openspec-upstream].repo_projection_refs references unknown '
            'map field: missing_map_field',
        ),
        (
            lambda row: row.__setitem__('repo_projection_refs', ['docs/harness-proof.md']),
            '',
        ),
        (
            lambda row: row.__setitem__(
                'repo_projection_refs', ['docs/harness-proof.md#local-projection']
            ),
            '',
        ),
        (
            lambda row: row.__setitem__(
                'repo_projection_refs', ['docs/harness-proof.md#missing-projection']
            ),
            'external_reference_models[openspec-upstream].repo_projection_refs anchor '
            '#missing-projection does not exist: docs/harness-proof.md#missing-projection',
        ),
        (
            lambda row: row.__setitem__('repo_projection_refs', ['docs/harness-proof.txt#proof']),
            'external_reference_models[openspec-upstream].repo_projection_refs anchor target must '
            'be Markdown: docs/harness-proof.txt#proof',
        ),
    ],
)
def test_collect_external_reference_issues_flags_invalid_mechanism_mapping(
    tmp_path: Path,
    mutation: Callable[[dict[str, object]], object],
    expected_issue: str,
) -> None:
    write_text_fixture(
        tmp_path / 'docs' / 'harness-proof.md',
        '# Proof\n\n## Local Projection\n',
    )
    write_text_fixture(tmp_path / 'docs' / 'harness-proof.txt', 'Proof\n')
    payload = _payload_with_external_reference()
    refs = list(payload['external_reference_models'])
    ref = dict(refs[0])
    mutation(ref)
    refs[0] = ref
    payload['external_reference_models'] = refs
    issues: list[str] = []

    collect_external_reference_issues(
        tmp_path,
        payload,
        issues,
        map_rel_path=Path('docs/_meta/agent_harness_surface_map.json'),
    )

    if expected_issue:
        assert f'docs/_meta/agent_harness_surface_map.json: {expected_issue}' in issues
    else:
        assert issues == []
