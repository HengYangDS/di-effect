"""Tests for OpenSpec routing entry owner."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

import di_effect_tooling.repo.openspec_change.routing.entries.capability_resolution as capability_resolution_module
from di_effect_tooling.repo.openspec_change.model.proposal_contract.model import (
    ProposalCapabilityEntry,
)
from di_effect_tooling.repo.openspec_change.routing.entries.model import _RouteResolution
from di_effect_tooling.repo.openspec_change.routing.entries.reading import (
    read_change_routing_entries,
)
from di_effect_tooling.repo.openspec_change.routing.entries.reading import (
    read_change_routing_entries_for_change_folder,
)
from di_effect_tooling.repo.openspec_change.routing.entries.reading import (
    read_change_routing_entries_for_folder,
)
from di_effect_tooling.repo.openspec_change.surface.changed import ACTIVE_CHANGE_STATE
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _write_live_capability(tmp_path: Path, *, capability: str, purpose: str = 'demo') -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        f'# Spec\n\n## Purpose\n\n{purpose}\n\n## Requirements\n\n'
        '### Requirement: Existing\n'
        'The system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )


def _write_family_catalog(tmp_path: Path, *families: str) -> None:
    descriptions = {
        'spec-governance': (
            'Capabilities that govern OpenSpec lifecycle authority, topology, and validation.'
        ),
    }
    lines = ['[meta]', 'version = 1', '']
    for family in families:
        lines.extend(
            [
                f'[families.{family}]',
                f'description = "{descriptions[family]}"',
                '',
            ]
        )
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'families.toml',
        '\n'.join(lines).rstrip() + '\n',
    )


def _write_profile(
    tmp_path: Path,
    *,
    capability: str,
    family: str,
    owner_object: str,
    primary_invariant: str,
    routing_question: str,
) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / capability / 'capability.toml',
        f'family = "{family}"\n'
        f'owner_object = "{owner_object}"\n'
        f'primary_invariant = "{primary_invariant}"\n'
        f'routing_question = "{routing_question}"\n'
        'decision_axes = ["lifecycle", "surface", "consumer", "authority"]\n\n'
        '[recommended_facets]\n'
        'lifecycle = ["validation"]\n'
        'surface = ["docs"]\n'
        'consumer = ["human"]\n'
        'authority = ["repo-local"]\n',
    )


def _write_profiled_live_capability(
    tmp_path: Path,
    *,
    capability: str,
    family: str,
    owner_object: str,
    primary_invariant: str,
    routing_question: str,
    purpose: str = 'demo',
) -> None:
    _write_live_capability(tmp_path, capability=capability, purpose=purpose)
    _write_profile(
        tmp_path,
        capability=capability,
        family=family,
        owner_object=owner_object,
        primary_invariant=primary_invariant,
        routing_question=routing_question,
    )


def _write_proposal(path: Path, modified_lines: List[str]) -> None:
    write_text_fixture(
        path,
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
                *modified_lines,
                '',
                '## Impact',
                '',
                'Demo.',
                '',
            ]
        ),
    )


def _entry(*, capability: str) -> ProposalCapabilityEntry:
    return ProposalCapabilityEntry(
        section='Modified Capabilities',
        capability=capability,
        metadata='',
        primary_invariant=None,
        change='demo change',
        reason=None,
        subject=None,
        reuse=None,
        dynamic_facets={},
    )


# ============================================================================
# Tests
# ============================================================================


def test_read_change_routing_entries_for_folder_returns_one_change_scope(tmp_path: Path) -> None:
    _write_family_catalog(tmp_path, 'spec-governance')
    _write_profiled_live_capability(
        tmp_path,
        capability='openspec-validation',
        family='spec-governance',
        owner_object='repo-openspec-validation-layer',
        primary_invariant='repo-local validation',
        routing_question='validation?',
    )
    folder = tmp_path / 'openspec' / 'changes' / 'demo-active'
    _write_proposal(
        folder / 'proposal.md',
        ['- `openspec-validation`: change=demo proof; facet:surface=schema'],
    )

    entries = read_change_routing_entries_for_folder(tmp_path, folder)

    assert len(entries) == 1
    assert entries[0].change_name == 'demo-active'
    assert entries[0].state == 'active'
    assert entries[0].proposal_path == 'openspec/changes/demo-active/proposal.md'
    assert entries[0].normalized_capability == 'openspec-validation'
    assert entries[0].route_resolution == 'direct'
    assert entries[0].dynamic_facets == {'surface': ('schema',)}


def test_read_change_routing_entries_for_change_folder_infers_repo_root(tmp_path: Path) -> None:
    _write_family_catalog(tmp_path, 'spec-governance')
    _write_profiled_live_capability(
        tmp_path,
        capability='openspec-validation',
        family='spec-governance',
        owner_object='repo-openspec-validation-layer',
        primary_invariant='repo-local validation',
        routing_question='validation?',
    )
    folder = tmp_path / 'openspec' / 'changes' / 'demo-active'
    _write_proposal(
        folder / 'proposal.md',
        ['- `openspec-validation`: change=demo proof; facet:surface=schema'],
    )

    entries = read_change_routing_entries_for_change_folder(folder)

    assert len(entries) == 1
    assert entries[0].change_name == 'demo-active'
    assert entries[0].proposal_path == 'openspec/changes/demo-active/proposal.md'
    assert entries[0].normalized_capability == 'openspec-validation'


def test_read_change_routing_entries_reads_active_and_archived_changes(tmp_path: Path) -> None:
    _write_family_catalog(tmp_path, 'spec-governance')
    _write_profiled_live_capability(
        tmp_path,
        capability='openspec-validation',
        family='spec-governance',
        owner_object='repo-openspec-validation-layer',
        primary_invariant='repo-local validation',
        routing_question='validation?',
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-active' / 'proposal.md',
        ['- `openspec-validation`: change=active proof'],
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-04-20-demo-archived' / 'proposal.md',
        ['- `openspec-validation`: change=archived proof'],
    )

    entries = read_change_routing_entries(tmp_path)

    assert [(entry.change_name, entry.state) for entry in entries] == [
        ('demo-active', 'active'),
        ('2026-04-20-demo-archived', 'archived'),
    ]


def test_normalize_capability_resolves_direct_only() -> None:
    direct = capability_resolution_module.normalize_capability(
        _entry(capability='openspec-validation'),
        live_capabilities={'openspec-validation'},
    )
    unknown = capability_resolution_module.normalize_capability(
        _entry(capability='retired-validation'),
        live_capabilities={'openspec-validation'},
    )

    assert direct == _RouteResolution(
        normalized_capability='openspec-validation',
        route_resolution='direct',
    )
    assert unknown == _RouteResolution(
        normalized_capability=None,
        route_resolution='unknown',
    )


def test_read_change_routing_entries_keeps_noncanonical_capability_unresolved(
    tmp_path: Path,
) -> None:
    _write_family_catalog(tmp_path, 'spec-governance')
    _write_profiled_live_capability(
        tmp_path,
        capability='openspec-validation',
        family='spec-governance',
        owner_object='repo-openspec-validation-layer',
        primary_invariant='repo-local validation',
        routing_question='validation?',
    )
    folder = tmp_path / 'openspec' / 'changes' / 'demo-active'
    _write_proposal(
        folder / 'proposal.md',
        ['- `retired-validation`: change=demo proof'],
    )

    entries = read_change_routing_entries_for_folder(tmp_path, folder, state=ACTIVE_CHANGE_STATE)

    assert len(entries) == 1
    assert entries[0].normalized_capability is None
    assert entries[0].route_resolution == 'unknown'
