"""Tests for di_effect_tooling.repo.openspec_change.routing.surface."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_change.routing.surface as module
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _entry(
    *,
    section: str = 'Modified Capabilities',
    capability: str = 'quality',
    normalized_capability: str | None = 'quality',
    route_resolution: str = 'direct',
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
        dynamic_facets={},
        facet_issues=(),
        proposal_path='openspec/changes/demo-change/proposal.md',
        route_resolution=route_resolution,
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_change_routing_surface_collects_governance_and_diagnostic_findings() -> None:
    surface = module.build_change_routing_surface(
        (
            _entry(
                capability='retired-validation',
                normalized_capability=None,
                route_resolution='unknown',
            ),
        )
    )

    assert len(surface.entries) == 1
    assert [finding.code for finding in surface.governance_findings] == [
        'unknown_capability_marked_modified',
    ]
    assert [finding.code for finding in surface.findings] == ['unknown_route']


def test_read_change_routing_surface_for_change_folder_infers_repo_root(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md',
        '# Spec\n\n## Purpose\n\nValidation.\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'capability.toml',
        'family = "spec-governance"\nowner_object = "repo-openspec-validation-layer"\nprimary_invariant = "repo-local validation"\nrouting_question = "validation?"\ndecision_axes = ["lifecycle", "surface", "consumer", "authority"]\n\n[recommended_facets]\nlifecycle = ["validation"]\nsurface = ["docs"]\nconsumer = ["human"]\nauthority = ["repo-local"]\n',
    )
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'families.toml',
        '[meta]\nversion = 1\n\n'
        '[families.spec-governance]\n'
        'description = "Capabilities that govern OpenSpec lifecycle authority."\n',
    )
    folder = tmp_path / 'openspec' / 'changes' / 'direct-change'
    write_text_fixture(
        folder / 'proposal.md',
        '# Proposal: Demo Change\n\n## Why\n\nDemo.\n\n## What Changes\n\nDemo.\n\n## Capabilities\n\n### New Capabilities\nNone.\n\n### Modified Capabilities\n- `openspec-validation`: subject=proof-runtime; reuse=extend; change=demo requirement update\n\n## Impact\n\nDemo.\n',
    )

    surface = module.read_change_routing_surface_for_change_folder(folder)

    assert [entry.normalized_capability for entry in surface.entries] == ['openspec-validation']
    assert surface.governance_findings == ()
    assert surface.findings == ()
