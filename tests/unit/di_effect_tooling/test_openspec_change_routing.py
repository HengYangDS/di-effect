"""Tests for di_effect_tooling.repo.openspec_change_routing."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

import di_effect_tooling.repo.openspec_change_routing as module
from di_effect_tooling.repo.openspec_proposal_metadata import MODIFIED_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_proposal_metadata import NEW_CAPABILITIES_SECTION

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_live_capability(tmp_path: Path, *, capability: str, purpose: str = 'demo') -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        '# Spec\n\n## Purpose\n\n{0}\n\n## Requirements\n\n'
        '### Requirement: Existing\n'
        'The system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n'.format(purpose),
    )


def _write_family_catalog(tmp_path: Path, *families: str) -> None:
    descriptions = {
        'agent-surfaces': (
            'Capabilities that govern neutral agent entrypoints, shared skills, and '
            'coordination surfaces.'
        ),
        'proof': 'Capabilities that govern proof thresholds, proof lanes, and retained evidence.',
        'spec-governance': (
            'Capabilities that govern OpenSpec lifecycle authority, topology, and validation.'
        ),
    }
    lines = ['[meta]', 'version = 1', '']
    for family in families:
        lines.extend(
            [
                '[families.{0}]'.format(family),
                'description = "{0}"'.format(descriptions[family]),
                '',
            ]
        )
    _write(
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
    aliases: Optional[List[str]] = None,
) -> None:
    aliases = aliases or []
    alias_text = ', '.join('"{0}"'.format(alias) for alias in aliases)
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'capability.toml',
        'family = "{0}"\n'
        'owner_object = "{1}"\n'
        'primary_invariant = "{2}"\n'
        'routing_question = "{3}"\n'
        'decision_axes = ["lifecycle", "surface", "consumer", "authority"]\n'
        'aliases = [{4}]\n\n'
        '[recommended_facets]\n'
        'lifecycle = ["validation"]\n'
        'surface = ["docs"]\n'
        'consumer = ["human"]\n'
        'authority = ["repo-local"]\n'.format(
            family,
            owner_object,
            primary_invariant,
            routing_question,
            alias_text,
        ),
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
    aliases: Optional[List[str]] = None,
) -> None:
    _write_live_capability(tmp_path, capability=capability, purpose=purpose)
    _write_profile(
        tmp_path,
        capability=capability,
        family=family,
        owner_object=owner_object,
        primary_invariant=primary_invariant,
        routing_question=routing_question,
        aliases=aliases,
    )


def _write_proposal(path: Path, modified_lines: List[str]) -> None:
    _write(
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


# ============================================================================
# Tests
# ============================================================================


def test_parse_proposal_capability_sections_returns_structured_entries() -> None:
    sections, seen_titles, errors = module.parse_proposal_capability_sections(
        '\n'.join(
            [
                '## Capabilities',
                '',
                '### {0}'.format(NEW_CAPABILITIES_SECTION),
                'None.',
                '',
                '### {0}'.format(MODIFIED_CAPABILITIES_SECTION),
                '- `openspec-validation`: change=demo proof; facet:surface=docs,schema; facet:lifecycle=validation',
                '',
            ]
        )
    )

    assert errors == ()
    assert seen_titles == (NEW_CAPABILITIES_SECTION, MODIFIED_CAPABILITIES_SECTION)
    entry = sections[MODIFIED_CAPABILITIES_SECTION][0]
    assert entry.capability == 'openspec-validation'
    assert entry.change == 'demo proof'
    assert entry.dynamic_facets == {
        'surface': ('docs', 'schema'),
        'lifecycle': ('validation',),
    }


def test_build_routing_signal_snapshot_counts_direct_and_legacy_routes(tmp_path: Path) -> None:
    _write_family_catalog(tmp_path, 'spec-governance', 'proof')
    _write_profiled_live_capability(
        tmp_path,
        capability='openspec-validation',
        family='spec-governance',
        owner_object='repo-openspec-validation-layer',
        primary_invariant='repo-local validation',
        routing_question='validation?',
    )
    _write_profiled_live_capability(
        tmp_path,
        capability='proof-baseline',
        family='proof',
        owner_object='baseline-proof-gates',
        primary_invariant='minimum proof thresholds',
        routing_question='baseline proof thresholds?',
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-active' / 'proposal.md',
        ['- `openspec-validation`: change=demo proof; facet:surface=schema'],
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo' / 'proposal.md',
        ['- `quality`: change=legacy proof; via=proof-baseline'],
    )

    snapshot = module.build_routing_signal_snapshot(tmp_path)

    assert snapshot['summary']['live_capabilities'] == 2
    assert snapshot['summary']['resolved_entries'] == 2
    assert snapshot['summary']['legacy_via_normalized_entries'] == 1
    assert snapshot['summary']['alias_normalized_entries'] == 0
    assert snapshot['summary']['entries_without_change'] == 0
    assert snapshot['summary']['unresolved_routes'] == 0
    assert snapshot['summary']['used_live_capabilities'] == 2
    signals = {item['capability']: item for item in snapshot['signals']}
    assert signals['openspec-validation']['active_count'] == 1
    assert signals['openspec-validation']['family'] == 'spec-governance'
    assert signals['openspec-validation']['decision_axes'] == [
        'lifecycle',
        'surface',
        'consumer',
        'authority',
    ]
    assert signals['proof-baseline']['archived_count'] == 1
    assert signals['proof-baseline']['legacy_via_normalized_count'] == 1


def test_build_routing_signal_snapshot_tracks_metadata_gaps_and_unresolved_routes(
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
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-gap' / 'proposal.md',
        ['- `openspec-validation`: facet:surface=schema'],
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo' / 'proposal.md',
        ['- `quality`: change=legacy proof; via=unknown-capability'],
    )

    snapshot = module.build_routing_signal_snapshot(tmp_path)

    assert snapshot['summary']['entries_without_change'] == 1
    assert snapshot['summary']['unresolved_routes'] == 1
    assert snapshot['history_gaps']['entries_without_change'] == [
        {
            'change_name': 'demo-gap',
            'state': 'active',
            'capability': 'openspec-validation',
            'normalized_capability': 'openspec-validation',
            'primary_invariant': None,
            'proposal_path': 'openspec/changes/demo-gap/proposal.md',
        }
    ]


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

    entries = module.read_change_routing_entries_for_folder(tmp_path, folder)

    assert len(entries) == 1
    assert entries[0].change_name == 'demo-active'
    assert entries[0].state == 'active'
    assert entries[0].proposal_path == 'openspec/changes/demo-active/proposal.md'
    assert entries[0].normalized_capability == 'openspec-validation'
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

    entries = module.read_change_routing_entries_for_change_folder(folder)

    assert len(entries) == 1
    assert entries[0].change_name == 'demo-active'
    assert entries[0].proposal_path == 'openspec/changes/demo-active/proposal.md'
    assert entries[0].normalized_capability == 'openspec-validation'


def test_build_routing_signal_snapshot_normalizes_declared_aliases(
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
        aliases=['legacy-validation'],
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-alias' / 'proposal.md',
        ['- `legacy-validation`: change=demo proof'],
    )

    snapshot = module.build_routing_signal_snapshot(tmp_path)

    assert snapshot['summary']['alias_normalized_entries'] == 1
    signal = snapshot['signals'][0]
    assert signal['capability'] == 'openspec-validation'
    assert signal['alias_normalized_count'] == 1


def test_build_routing_signal_snapshot_applies_historical_route_rules_and_facet_normalization(
    tmp_path: Path,
) -> None:
    _write_family_catalog(tmp_path, 'agent-surfaces')
    _write_profiled_live_capability(
        tmp_path,
        capability='agent-surface-contracts',
        family='agent-surfaces',
        owner_object='repo-agent-entrypoints',
        primary_invariant='backend-neutral repository agent surface contract',
        routing_question='agent entrypoints and shared skills?',
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo' / 'proposal.md',
        [
            '- `agentic`: change=legacy workflow; via=workflow-skills; '
            'facet:mode=local,container; facet:surface=cli,docker',
        ],
    )

    snapshot = module.build_routing_signal_snapshot(tmp_path)

    assert snapshot['summary']['resolved_entries'] == 1
    assert snapshot['summary']['historical_rule_normalized_entries'] == 1
    assert snapshot['summary']['historical_facet_normalized_entries'] == 1
    assert snapshot['summary']['invalid_facet_entries'] == 0
    signal = snapshot['signals'][0]
    assert signal['capability'] == 'agent-surface-contracts'
    assert signal['historical_rule_normalized_count'] == 1
    facet_axes = {row['axis']: row for row in snapshot['facet_coverage']['axes']}
    assert {row['value'] for row in facet_axes['execution']['used_values']} == {'host', 'container'}


def test_render_routing_signal_markdown_includes_coverage_and_facets(tmp_path: Path) -> None:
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
        ['- `openspec-validation`: change=demo proof; facet:surface=schema'],
    )

    snapshot = module.build_routing_signal_snapshot(tmp_path)
    rendered = module.render_routing_signal_markdown(snapshot)

    assert '# OpenSpec Routing Signals' in rendered
    assert (
        '| Capability | Family | Owner Object | Primary Invariant | Active | Archived | Total | Legacy-Via | Alias | Historical | Last Seen |'
        in rendered
    )
    assert '## Capability Routing Aids' in rendered
    assert '## Family Coverage' in rendered
    assert '## Facet Coverage' in rendered
    assert '## Topology Health' in rendered
    assert '## Facet Issues' in rendered
    assert '`surface`' in rendered
    assert '`openspec-validation`' in rendered
