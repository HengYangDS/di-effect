"""Focused tests for agent-harness review trigger applicability."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.trigger_applicability as module
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces.governance.test_agent_harness import (
    _valid_payload,
)
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces.governance.test_agent_harness import (
    _write_authority_files,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _write_valid_map(root: Path) -> None:
    _write_authority_files(root)
    payload = _valid_payload()
    for family in payload['surface_families']:
        if family['id'] == 'skills':
            family['canonical_paths'] = ['skills/*/SKILL.md']
    write_json_mapping(
        root / module.MAP_REL_PATH,
        payload,
        ensure_parent=True,
        sort_keys=False,
    )


# ============================================================================
# Tests
# ============================================================================


def test_trigger_applicability_flags_harness_surface_without_handling(tmp_path: Path) -> None:
    _write_valid_map(tmp_path)

    issues = module.collect_agent_harness_trigger_applicability_issues(
        tmp_path,
        changed_paths=['skills/demo/SKILL.md'],
    )

    assert issues == (
        'docs/_meta/agent_harness_surface_map.json: changed harness surface '
        'skills/demo/SKILL.md matches surface_families[skills] but no review trigger handling '
        'evidence changed; update the harness map, archive an OpenSpec rationale, or record an '
        'explicit harness exclusion',
    )


def test_trigger_applicability_accepts_map_handling_evidence(tmp_path: Path) -> None:
    _write_valid_map(tmp_path)

    issues = module.collect_agent_harness_trigger_applicability_issues(
        tmp_path,
        changed_paths=[
            'skills/demo/SKILL.md',
            'docs/_meta/agent_harness_surface_map.json',
        ],
    )

    assert issues == ()


def test_trigger_applicability_accepts_archived_openspec_evidence(tmp_path: Path) -> None:
    _write_valid_map(tmp_path)

    issues = module.collect_agent_harness_trigger_applicability_issues(
        tmp_path,
        changed_paths=[
            'skills/demo/SKILL.md',
            'openspec/changes/archive/2026-06-08-harness-demo/proposal.md',
        ],
    )

    assert issues == ()
