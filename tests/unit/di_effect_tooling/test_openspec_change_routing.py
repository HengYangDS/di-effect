"""Tests for di_effect_tooling.repo.openspec_change_routing."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_tooling.repo import openspec_change_routing as module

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
                '### New Capabilities',
                'None.',
                '',
                '### Modified Capabilities',
                '- `openspec-validation`: change=demo proof; facet:surface=docs,schema; facet:lifecycle=validation',
                '',
            ]
        )
    )

    assert errors == ()
    assert seen_titles == ('New Capabilities', 'Modified Capabilities')
    entry = sections['Modified Capabilities'][0]
    assert entry.capability == 'openspec-validation'
    assert entry.change == 'demo proof'
    assert entry.dynamic_facets == {
        'surface': ('docs', 'schema'),
        'lifecycle': ('validation',),
    }


def test_build_routing_signal_snapshot_counts_direct_and_legacy_routes(tmp_path: Path) -> None:
    _write_live_capability(tmp_path, capability='openspec-validation')
    _write_live_capability(tmp_path, capability='proof-baseline')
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
    _write_live_capability(tmp_path, capability='openspec-validation')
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


def test_build_routing_signal_snapshot_normalizes_declared_aliases(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _write_live_capability(tmp_path, capability='openspec-validation')
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-alias' / 'proposal.md',
        ['- `legacy-validation`: change=demo proof'],
    )
    monkeypatch.setattr(
        module,
        'capability_alias_map',
        lambda registry: {'legacy-validation': 'openspec-validation'},
    )
    monkeypatch.setattr(module, 'load_openspec_capability_registry', dict)
    monkeypatch.setattr(module, 'load_capability_families', dict)

    snapshot = module.build_routing_signal_snapshot(tmp_path)

    assert snapshot['summary']['alias_normalized_entries'] == 1
    signal = snapshot['signals'][0]
    assert signal['capability'] == 'openspec-validation'
    assert signal['alias_normalized_count'] == 1


def test_build_routing_signal_snapshot_applies_historical_route_rules_and_facet_normalization(
    tmp_path: Path,
) -> None:
    _write_live_capability(tmp_path, capability='agent-surface-contracts')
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
    _write_live_capability(tmp_path, capability='openspec-validation')
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-active' / 'proposal.md',
        ['- `openspec-validation`: change=demo proof; facet:surface=schema'],
    )

    snapshot = module.build_routing_signal_snapshot(tmp_path)
    rendered = module.render_routing_signal_markdown(snapshot)

    assert '# OpenSpec Routing Signals' in rendered
    assert (
        '| Capability | Family | Owner Object | Active | Archived | Total | Legacy-Via | Alias | Historical | Last Seen |'
        in rendered
    )
    assert '## Capability Routing Aids' in rendered
    assert '## Family Coverage' in rendered
    assert '## Facet Coverage' in rendered
    assert '## Topology Health' in rendered
    assert '## Facet Issues' in rendered
    assert '`surface`' in rendered
    assert '`openspec-validation`' in rendered
