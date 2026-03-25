"""Tests for scripts.maintenance.generate_openspec_routing_signals."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import generate_openspec_routing_signals as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_live_capability(tmp_path: Path) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / 'quality' / 'spec.md',
        '# Spec\n\n## Purpose\nLive capability.\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )
    _write(
        tmp_path / 'openspec' / 'specs' / 'quality' / 'design.md',
        '# Boundary\n\n'
        '## Role\nx\n\n'
        '## Primary Invariant\nx\n\n'
        '## Routing Question\nx\n\n'
        '## Sub-capability Registry\n\n'
        '| Sub-capability | Owns when... | Hand off when... | Historical Aliases |\n'
        '| --- | --- | --- | --- |\n'
        '| `openspec-validation` | x | y | `workflow-validation` |\n'
        '| `proof-baseline` | x | y | - |\n\n'
        '## Excludes\nx\n\n'
        '## Promotion Guidance\nx\n\n'
        '## Merge Guidance\nx\n',
    )


def _write_proposals(tmp_path: Path) -> None:
    _write(
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo' / 'proposal.md',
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
                '- `quality`: primary invariant=demo validation; via=workflow-validation; change=demo',
                '',
                '## Impact',
                '',
                'Demo.',
                '',
            ]
        ),
    )
    _write(
        tmp_path / 'openspec' / 'changes' / 'demo-metadata-gap' / 'proposal.md',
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
                '- `quality`: primary invariant=demo proof; change=demo',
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


def test_run_writes_json_and_markdown_reports(tmp_path, monkeypatch):
    _write_live_capability(tmp_path)
    _write_proposals(tmp_path)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        output_json='var/artifacts/openspec/routing_signals.test.json',
        output_markdown='var/artifacts/openspec/routing_signals.test.md',
    )

    exit_code = module._run(args)  # noqa: SLF001

    json_path = tmp_path / Path(args.output_json)
    markdown_path = tmp_path / Path(args.output_markdown)
    payload = json.loads(json_path.read_text(encoding='utf-8'))
    rendered = markdown_path.read_text(encoding='utf-8')

    assert exit_code == 0
    assert payload['schema_version'] == 2
    assert payload['summary']['resolved_entries'] == 1
    assert payload['summary']['alias_normalized_entries'] == 1
    assert payload['summary']['entries_without_via'] == 1
    assert payload['summary']['unresolved_routes'] == 0
    assert 'OpenSpec Routing Signals' in rendered
    assert 'Alias-normalized entries: 1' in rendered
    assert '## Pre-routing Metadata Gaps' in rendered
    assert '`openspec-validation`' in rendered
