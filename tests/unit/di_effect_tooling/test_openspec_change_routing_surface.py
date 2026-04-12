"""Tests for di_effect_tooling.repo.openspec_change.routing_surface."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

import di_effect_tooling.repo.openspec_change.routing_surface as module
from di_effect_tooling.repo.openspec_change.routing import ChangeRoutingEntry

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _entry(
    *,
    section: str = 'Modified Capabilities',
    capability: str = 'quality',
    normalized_capability: Optional[str] = 'quality',
    route_resolution: str = 'direct',
    alias_normalized: bool = False,
) -> ChangeRoutingEntry:
    return ChangeRoutingEntry(
        change_name='demo-change',
        state='active',
        section=section,
        capability=capability,
        normalized_capability=normalized_capability,
        subject='proof-runtime',
        reuse='extend',
        primary_invariant='demo invariant',
        change='demo change',
        reason=None,
        via=None,
        dynamic_facets={},
        facet_issues=(),
        proposal_path='openspec/changes/demo-change/proposal.md',
        route_resolution=route_resolution,
        route_resolution_reason=None,
        route_resolution_candidates=(),
        historical_facet_normalized=False,
        legacy_via_normalized=False,
        alias_normalized=alias_normalized,
        historical_rule_normalized=False,
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_change_routing_surface_collects_governance_and_diagnostic_findings() -> None:
    surface = module.build_change_routing_surface(
        (
            _entry(
                capability='legacy-validation',
                normalized_capability='openspec-validation',
                route_resolution='alias',
                alias_normalized=True,
            ),
        )
    )

    assert len(surface.entries) == 1
    assert [finding.code for finding in surface.governance_findings] == [
        'modified_capability_uses_alias',
    ]
    assert [finding.code for finding in surface.findings] == ['alias_normalized']


def test_read_change_routing_surface_for_change_folder_infers_repo_root(tmp_path: Path) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md',
        '# Spec\n\n## Purpose\n\nValidation.\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )
    _write(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'capability.toml',
        '\n'.join(
            [
                'family = "spec-governance"',
                'owner_object = "repo-openspec-validation-layer"',
                'primary_invariant = "repo-local validation"',
                'routing_question = "validation?"',
                'decision_axes = ["lifecycle", "surface", "consumer", "authority"]',
                'aliases = ["legacy-validation"]',
                '',
                '[recommended_facets]',
                'lifecycle = ["validation"]',
                'surface = ["docs"]',
                'consumer = ["human"]',
                'authority = ["repo-local"]',
                '',
            ]
        ),
    )
    folder = tmp_path / 'openspec' / 'changes' / 'alias-change'
    _write(
        folder / 'proposal.md',
        '\n'.join(
            [
                '# Proposal: Demo Change',
                '',
                '## Why',
                '',
                'Demo.',
                '',
                '## What Changes',
                '',
                'Demo.',
                '',
                '## Capabilities',
                '',
                '### New Capabilities',
                'None.',
                '',
                '### Modified Capabilities',
                '- `legacy-validation`: primary invariant=demo proof behavior; change=demo requirement update',
                '',
                '## Impact',
                '',
                'Demo.',
                '',
            ]
        ),
    )

    surface = module.read_change_routing_surface_for_change_folder(folder)

    assert [entry.normalized_capability for entry in surface.entries] == ['openspec-validation']
    assert [finding.code for finding in surface.governance_findings] == [
        'modified_capability_uses_alias',
    ]
    assert [finding.code for finding in surface.findings] == ['alias_normalized']
