"""Tests for di_effect_tooling.repo.openspec_change_routing."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo import openspec_change_routing as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_live_capability(
    tmp_path: Path,
    *,
    capability: str,
    subcapabilities: tuple[str, ...],
    aliases_by_canonical: dict[str, tuple[str, ...]] | None = None,
) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        '# Spec\n\n## Purpose\nLive capability.\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )
    alias_map = aliases_by_canonical or {}
    uses_alias_column = any(alias_map.values())
    if uses_alias_column:
        header = '| Sub-capability | Owns when... | Hand off when... | Historical Aliases |'
        divider = '| --- | --- | --- | --- |'
        rows = '\n'.join(
            '| `{0}` | x | y | {1} |'.format(
                name,
                ', '.join('`{0}`'.format(alias) for alias in alias_map.get(name, ())) or '-',
            )
            for name in subcapabilities
        )
    else:
        header = '| Sub-capability | Owns when... | Hand off when... |'
        divider = '| --- | --- | --- |'
        rows = '\n'.join('| `{0}` | x | y |'.format(name) for name in subcapabilities)
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'design.md',
        '# Boundary\n\n'
        '## Role\nx\n\n'
        '## Primary Invariant\nx\n\n'
        '## Routing Question\nx\n\n'
        '## Sub-capability Registry\n\n'
        '{0}\n'
        '{1}\n'
        '{2}\n\n'
        '## Excludes\nx\n\n'
        '## Promotion Guidance\nx\n\n'
        '## Merge Guidance\nx\n'.format(header, divider, rows),
    )


def _write_proposal(path: Path, modified_lines: list[str]) -> None:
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
                '- `quality`: primary invariant=demo proof; via=proof-baseline; change=demo',
                '',
            ]
        )
    )

    assert errors == ()
    assert seen_titles == ('New Capabilities', 'Modified Capabilities')
    entry = sections['Modified Capabilities'][0]
    assert entry.capability == 'quality'
    assert entry.primary_invariant == 'demo proof'
    assert entry.via == 'proof-baseline'
    assert entry.reason is None


def test_build_routing_signal_snapshot_counts_resolved_and_unresolved_routes(tmp_path: Path) -> None:
    _write_live_capability(
        tmp_path,
        capability='governance',
        subcapabilities=('taxonomy-governance', 'change-lifecycle'),
    )
    _write_live_capability(
        tmp_path,
        capability='quality',
        subcapabilities=('proof-baseline',),
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-active' / 'proposal.md',
        [
            '- `quality`: primary invariant=demo proof; via=proof-baseline; change=demo',
        ],
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo' / 'proposal.md',
        [
            '- `governance`: primary invariant=demo taxonomy; via=taxonomy-governance; change=demo',
            '- `quality`: primary invariant=demo proof; via=unknown-route; change=demo',
        ],
    )

    snapshot = module.build_routing_signal_snapshot(tmp_path)

    assert snapshot['summary']['live_capabilities'] == 2
    assert snapshot['summary']['resolved_entries'] == 2
    assert snapshot['summary']['alias_normalized_entries'] == 0
    assert snapshot['summary']['entries_without_via'] == 0
    assert snapshot['summary']['unresolved_routes'] == 1
    assert snapshot['summary']['used_live_subcapabilities'] == 2
    assert snapshot['history_gaps']['live_subcapabilities_without_history'] == ['change-lifecycle']
    signals = {item['subcapability']: item for item in snapshot['signals']}
    assert signals['proof-baseline']['active_count'] == 1
    assert signals['taxonomy-governance']['archived_count'] == 1
    assert signals['taxonomy-governance']['alias_normalized_count'] == 0
    assert signals['change-lifecycle']['total_count'] == 0
    assert snapshot['unresolved_routes'][0]['via'] == 'unknown-route'


def test_build_routing_signal_snapshot_normalizes_archived_aliases_and_tracks_missing_via(
    tmp_path: Path,
) -> None:
    _write_live_capability(
        tmp_path,
        capability='quality',
        subcapabilities=('openspec-validation', 'proof-baseline'),
        aliases_by_canonical={
            'openspec-validation': ('workflow-validation',),
        },
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo' / 'proposal.md',
        [
            '- `quality`: primary invariant=demo validation; via=workflow-validation; change=demo',
        ],
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-metadata-gap' / 'proposal.md',
        [
            '- `quality`: primary invariant=demo proof; change=demo',
        ],
    )

    snapshot = module.build_routing_signal_snapshot(tmp_path)

    assert snapshot['summary']['resolved_entries'] == 1
    assert snapshot['summary']['alias_normalized_entries'] == 1
    assert snapshot['summary']['entries_without_via'] == 1
    assert snapshot['summary']['unresolved_routes'] == 0
    signals = {item['subcapability']: item for item in snapshot['signals']}
    assert signals['openspec-validation']['archived_count'] == 1
    assert signals['openspec-validation']['alias_normalized_count'] == 1
    assert signals['proof-baseline']['total_count'] == 0
    assert snapshot['history_gaps']['entries_without_via'] == [
        {
            'change_name': 'demo-metadata-gap',
            'state': 'active',
            'capability': 'quality',
            'primary_invariant': 'demo proof',
            'proposal_path': 'openspec/changes/demo-metadata-gap/proposal.md',
        }
    ]


def test_render_routing_signal_markdown_includes_coverage_and_unresolved_sections(tmp_path: Path) -> None:
    _write_live_capability(
        tmp_path,
        capability='quality',
        subcapabilities=('proof-baseline',),
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-active' / 'proposal.md',
        [
            '- `quality`: primary invariant=demo proof; via=proof-baseline; change=demo',
        ],
    )

    snapshot = module.build_routing_signal_snapshot(tmp_path)
    rendered = module.render_routing_signal_markdown(snapshot)

    assert '# OpenSpec Routing Signals' in rendered
    assert (
        '| Capability | Sub-capability | Active | Archived | Total | Alias-Normalized |'
        ' Last Seen |'
    ) in rendered
    assert '`proof-baseline`' in rendered
    assert '## Pre-routing Metadata Gaps' in rendered
    assert '## Unresolved Routes' in rendered
