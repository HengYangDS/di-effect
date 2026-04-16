"""Tests for scripts.maintenance.generate_governance_reflection_report."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from scripts.maintenance import generate_governance_reflection_report as module
from tests._json import load_json_mapping_file
from tests._json import render_jsonl_documents_text
from tests._json import write_json_document_file

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _routing_entry(
    *,
    change_name: str = 'demo-change',
    section: str = 'Modified Capabilities',
    capability: str = 'quality',
    normalized_capability: Optional[str] = 'quality',
    subject: str = 'proof-runtime',
    reuse: str = 'extend',
    primary_invariant: Optional[str] = None,
    change: Optional[str] = 'demo requirement update',
    reason: Optional[str] = None,
) -> module.ChangeRoutingEntry:
    return module.ChangeRoutingEntry(
        change_name=change_name,
        state='active',
        section=section,
        capability=capability,
        normalized_capability=normalized_capability,
        subject=subject,
        reuse=reuse,
        primary_invariant=primary_invariant,
        change=change,
        reason=reason,
        via=None,
        dynamic_facets={},
        facet_issues=(),
        proposal_path='openspec/changes/{0}/proposal.md'.format(change_name),
        route_resolution='direct',
        route_resolution_reason='matched live capability directly.',
        route_resolution_candidates=(),
        historical_facet_normalized=False,
        legacy_via_normalized=False,
        alias_normalized=False,
        historical_rule_normalized=False,
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_reflection_payload_aggregates_chronicle_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'read_change_routing_entries',
        lambda _root: (
            _routing_entry(),
            _routing_entry(
                change_name='new-surface',
                section='New Capabilities',
                capability='output-governance',
                normalized_capability=None,
                subject='governance-reflection',
                reuse='new',
                primary_invariant='governance reflection owner',
                change=None,
                reason='no existing owner projects this surface',
            ),
        ),
    )
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    inscription_ledger_path = tmp_path / 'system' / 'inscription_ledger.toml'
    rows = [
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'plan',
            'recorded_at_utc': '2026-04-08T01:00:00Z',
            'stage': 'commit',
            'pivot_ids': ['repo.capability'],
            'principle_ids': ['proof-first-quality'],
            'proof_set_ids': ['type-fast'],
            'claim_ids': ['capability-landscape'],
            'inscription_refs': ['packages/demo.py'],
        },
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'run',
            'recorded_at_utc': '2026-04-08T01:01:00Z',
            'stage': 'commit',
            'reason': 'proof_command_failed',
            'returned_to_deep': True,
            'subject_ids': ['repo.capability'],
            'pivot_ids': ['repo.capability'],
            'principle_ids': ['proof-first-quality'],
            'proof_set_ids': ['type-fast'],
            'claim_ids': ['capability-landscape'],
            'inscription_refs': ['packages/demo.py'],
            'source': 'hook_pre_commit',
        },
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'proof',
            'recorded_at_utc': '2026-04-08T01:02:00Z',
            'stage': 'commit',
            'proof_set_ids': ['type-fast'],
            'pivot_ids': ['repo.capability'],
        },
    ]

    payload = module._build_reflection_payload(  # noqa: SLF001
        rows,
        chronicle_path=chronicle_path,
        inscription_ledger_path=inscription_ledger_path,
        inscription_ledger_payload={
            'truth': {
                'canonical_source': 'var/system/chronicle.jsonl',
            }
        },
    )

    assert payload['summary']['entry_count'] == 3
    assert payload['summary']['plan_count'] == 1
    assert payload['summary']['run_count'] == 1
    assert payload['summary']['proof_count'] == 1
    assert payload['summary']['returned_to_deep_count'] == 1
    assert payload['summary']['unique_transition_count'] == 1
    assert payload['summary']['unique_subject_count'] == 1
    assert payload['summary']['unique_inscription_count'] == 1
    assert payload['summary']['active_change_entry_count'] == 2
    assert payload['summary']['active_change_subject_count'] == 2
    assert payload['summary']['active_change_governance_finding_count'] == 0
    assert payload['source']['anchor_matches_chronicle'] is True
    assert payload['entry_kinds'][0]['entry_kind'] == 'plan'
    assert payload['escape_reasons'][0]['reason'] == 'proof_command_failed'
    assert payload['transition_ids'][0]['id'] == 'transition.commit.repo.capability'
    assert payload['subject_ids'][0]['id'] == 'repo.capability'
    assert payload['active_change_governance']['subjects'][0] == {
        'subject': 'governance-reflection',
        'count': 1,
        'change_names': ['new-surface'],
        'owners': ['output-governance'],
        'reuse_decisions': ['new'],
        'sections': ['New Capabilities'],
        'capabilities': ['output-governance'],
        'proposal_paths': ['openspec/changes/new-surface/proposal.md'],
    }
    assert payload['inscriptions'][0] == {
        'ref': 'packages/demo.py',
        'count': 2,
        'planned_count': 1,
        'run_count': 1,
        'transition_ids': ['transition.commit.repo.capability'],
        'subject_ids': ['repo.capability'],
        'pivot_ids': ['repo.capability'],
        'claim_ids': ['capability-landscape'],
        'stages': ['commit'],
        'latest_recorded_at_utc': '2026-04-08T01:01:00Z',
    }


def test_run_writes_json_and_markdown_reports(tmp_path, monkeypatch):
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    inscription_ledger_path = tmp_path / 'system' / 'inscription_ledger.toml'
    _write(
        chronicle_path,
        render_jsonl_documents_text(
            [
                {
                    'type': 'kernel.chronicle',
                    'entry_kind': 'plan',
                    'recorded_at_utc': '2026-04-08T02:00:00Z',
                    'stage': 'commit',
                    'subject_ids': ['repo.kernel'],
                    'pivot_ids': ['repo.kernel'],
                    'principle_ids': ['projection-invariant'],
                    'proof_set_ids': ['kernel-bootstrap-validate'],
                    'claim_ids': ['kernel-governance'],
                    'inscription_refs': ['system/pivots.toml'],
                },
                {
                    'type': 'kernel.chronicle',
                    'entry_kind': 'run',
                    'recorded_at_utc': '2026-04-08T02:01:00Z',
                    'stage': 'commit',
                    'subject_ids': ['repo.kernel'],
                    'pivot_ids': ['repo.kernel'],
                    'principle_ids': ['projection-invariant'],
                    'proof_set_ids': ['kernel-bootstrap-validate'],
                    'claim_ids': ['kernel-governance'],
                    'inscription_refs': ['system/pivots.toml'],
                    'returned_to_deep': False,
                    'source': 'manual_cli',
                },
            ]
        ),
    )
    _write(
        inscription_ledger_path,
        '\n'.join(
            [
                '[truth]',
                'canonical_source = "var/system/chronicle.jsonl"',
            ]
        )
        + '\n',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'read_change_routing_entries',
        lambda _root: (
            _routing_entry(
                change_name='fast-proof-a',
                capability='proof-lane-execution',
                normalized_capability='proof-lane-execution',
                subject='fast-proof-runtime',
                reuse='extend',
            ),
            _routing_entry(
                change_name='fast-proof-b',
                capability='proof-baseline',
                normalized_capability='proof-baseline',
                subject='fast-proof-runtime',
                reuse='extract',
            ),
        ),
    )
    monkeypatch.setattr(
        module,
        'load_governance_kernel_profile',
        lambda _root: {'compiler': {'chronicle_jsonl': 'var/system/chronicle.jsonl'}},
    )
    args = SimpleNamespace(
        chronicle_path=None,
        inscription_ledger=Path('system/inscription_ledger.toml'),
        output_json=Path('var/reports/governance/governance_reflection.test.json'),
        output_markdown=Path('var/reports/governance/governance_reflection.test.md'),
        check=False,
    )

    exit_code = module._run(args)  # noqa: SLF001

    json_path = tmp_path / args.output_json
    markdown_path = tmp_path / args.output_markdown
    payload = load_json_mapping_file(json_path)
    rendered = markdown_path.read_text(encoding='utf-8')

    assert exit_code == 0
    assert payload['schema_version'] == 2
    assert payload['summary']['entry_count'] == 2
    assert payload['summary']['unique_transition_count'] == 1
    assert payload['summary']['unique_subject_count'] == 1
    assert payload['summary']['unique_inscription_count'] == 1
    assert payload['summary']['active_change_entry_count'] == 2
    assert payload['summary']['active_change_subject_count'] == 1
    assert payload['summary']['active_change_governance_finding_count'] == 1
    assert payload['source']['anchor_matches_chronicle'] is True
    assert (
        payload['active_change_governance']['governance_findings'][0]['code']
        == 'subject_reused_across_active_changes'
    )
    assert '# Governance Reflection Report' in rendered
    assert '## Top Transitions' in rendered
    assert '## Top Subjects' in rendered
    assert '## Active Change Subjects' in rendered
    assert '## Active Reuse Decisions' in rendered
    assert '## Active Change Governance Findings' in rendered
    assert '## Proposed Inscriptions' in rendered
    assert 'subject_reused_across_active_changes' in rendered
    assert 'fast-proof-runtime' in rendered
    assert 'transition.commit.repo.kernel' in rendered
    assert 'system/pivots.toml' in rendered


def test_run_check_reports_stale_artifacts(tmp_path, monkeypatch):
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    _write(
        chronicle_path,
        render_jsonl_documents_text(
            [
                {
                    'type': 'kernel.chronicle',
                    'entry_kind': 'plan',
                    'recorded_at_utc': '2026-04-08T03:00:00Z',
                    'stage': 'commit',
                    'subject_ids': ['repo.docs'],
                    'pivot_ids': ['repo.docs'],
                    'principle_ids': ['semantic-fidelity'],
                    'proof_set_ids': ['doc-fast'],
                    'claim_ids': ['docos-governance'],
                    'inscription_refs': ['docs/guide.md'],
                }
            ]
        ),
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'read_change_routing_entries', lambda _root: ())
    monkeypatch.setattr(
        module,
        'load_governance_kernel_profile',
        lambda _root: {'compiler': {'chronicle_jsonl': 'var/system/chronicle.jsonl'}},
    )
    output_json = tmp_path / 'var' / 'reports' / 'governance' / 'reflection.json'
    output_markdown = tmp_path / 'var' / 'reports' / 'governance' / 'reflection.md'
    write_json_document_file(output_json, {}, indent=None, ensure_parent=True)
    _write(output_markdown, '# stale\n')
    args = SimpleNamespace(
        chronicle_path=None,
        inscription_ledger=Path('system/inscription_ledger.toml'),
        output_json=output_json.relative_to(tmp_path),
        output_markdown=output_markdown.relative_to(tmp_path),
        check=True,
    )

    exit_code = module._run(args)  # noqa: SLF001

    assert exit_code == 1
