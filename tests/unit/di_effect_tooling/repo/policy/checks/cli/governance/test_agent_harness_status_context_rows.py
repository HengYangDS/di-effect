"""Tests for agent harness status context-row rendering."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.repo.policy.checks.cli.governance.agent_harness.status_report as status_module

# ============================================================================
# Tests
# ============================================================================


def test_agent_harness_status_cli_renders_context_proof_rows(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 8,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'closed',
            'authority': {},
            'summary': {
                'surface_family_count': 12,
                'conversation_constraint_count': 1,
                'completeness_test_count': 1,
                'coverage_finding_count': 1,
                'maintenance_question_count': 0,
                'unresolved_maintenance_question_count': 0,
                'decided_maintenance_question_count': 0,
                'deferred_maintenance_question_count': 0,
                'review_trigger_count': 0,
                'feedback_loop_count': 0,
                'external_mechanism_facet_count': 0,
                'residue_counts': {'closed': 1},
                'validation_issue_count': 0,
            },
            'surface_families': (),
            'external_mechanism_coverage': (),
            'conversation_constraints': (
                {
                    'id': 'named-harness-analogues',
                    'constraint': (
                        'Include OpenSpec, Spec Kit, Superpowers, and MCP as harness evidence.'
                    ),
                    'covered_by': ('external_reference_models', 'external_mechanism_coverage'),
                    'proof_refs': ('docs/studies/dossiers/agent-harness-surface-map.md',),
                },
            ),
            'completeness_tests': (
                {
                    'id': 'not-one-surface',
                    'question': 'Is the harness only one runner surface?',
                    'expected_answer': (
                        'No. Harness spans authority, runtime, proof, and projection.'
                    ),
                    'proof_refs': ('docs/studies/dossiers/agent-harness-surface-map.md',),
                },
            ),
            'coverage_findings': (
                {
                    'id': 'coverage-wide-harness',
                    'finding': 'Harness coverage spans the Tao chain.',
                    'status': 'accepted',
                    'proof_refs': ('openspec/specs/agent-surface-contracts/spec.md',),
                },
            ),
            'maintenance_questions': (),
            'review_triggers': (),
            'feedback_loops': (),
            'residue_status': (),
            'open_residue': (),
            'validation_issues': (),
        },
    )

    exit_code = status_module.run(SimpleNamespace(json_output=False))

    output = capsys.readouterr().out
    assert exit_code == 0
    assert re.search(r'^  Conversation constraints\s+: 1$', output, flags=re.MULTILINE)
    assert re.search(r'^  Completeness tests\s+: 1$', output, flags=re.MULTILINE)
    assert re.search(r'^  Coverage findings\s+: 1$', output, flags=re.MULTILINE)
    assert 'Conversation constraints' in output
    assert (
        'named-harness-analogues: Include OpenSpec, Spec Kit, Superpowers, and MCP as '
        'harness evidence. [external_reference_models, external_mechanism_coverage] | '
        'proof refs: docs/studies/dossiers/agent-harness-surface-map.md'
    ) in output
    assert 'Completeness tests' in output
    assert (
        'not-one-surface: Is the harness only one runner surface? -> '
        'No. Harness spans authority, runtime, proof, and projection. | '
        'proof refs: docs/studies/dossiers/agent-harness-surface-map.md'
    ) in output
    assert 'Coverage findings' in output
    assert (
        'coverage-wide-harness [accepted]: Harness coverage spans the Tao chain. | '
        'proof refs: openspec/specs/agent-surface-contracts/spec.md'
    ) in output
