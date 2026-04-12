"""Tests for scripts.maintenance.generate_openspec_routing_signals."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import generate_openspec_routing_signals as module
from tests._json import load_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_live_capability(tmp_path: Path) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / 'families.toml',
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                '',
                '[families.spec-governance]',
                'description = "Capabilities that govern OpenSpec lifecycle authority, topology, and validation."',
                '',
            ]
        ),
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
                'aliases = []',
                '',
                '[recommended_facets]',
                'lifecycle = ["validation"]',
                'surface = ["schema"]',
                'consumer = ["human"]',
                'authority = ["repo-local"]',
                '',
            ]
        ),
    )
    _write(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md',
        '# Spec\n\n## Purpose\n\nValidation capability.\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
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
                '- `quality`: change=legacy validation; via=openspec-validation',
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
                '- `openspec-validation`: facet:surface=schema',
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
    payload = load_json_mapping_file(json_path)
    rendered = markdown_path.read_text(encoding='utf-8')

    assert exit_code == 0
    assert payload['schema_version'] == 4
    assert payload['summary']['resolved_entries'] == 2
    assert payload['summary']['legacy_via_normalized_entries'] == 1
    assert payload['summary']['families_declared'] >= 1
    assert payload['summary']['entries_without_change'] == 1
    assert payload['summary']['unresolved_routes'] == 0
    assert 'OpenSpec Routing Signals' in rendered
    assert 'Legacy `via=` normalized entries: 1' in rendered
    assert '## Family Coverage' in rendered
    assert '## Topology Health' in rendered
    assert '## Metadata Gaps' in rendered
    assert '`openspec-validation`' in rendered
