"""Tests for the agent harness governance CLI declarations."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.repo.policy.checks.cli.governance.agent_harness.status_report as status_module
import di_effect_tooling.repo.policy.checks.cli.governance.agent_harness.surface_map as surface_module
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map import (
    CHECK_HINT,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map import (
    CHECK_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map import (
    collect_agent_harness_surface_map_issues,
)

# ============================================================================
# Tests
# ============================================================================


def test_agent_harness_cli_declares_root_issue_check_contract() -> None:
    assert isinstance(surface_module.main, RootIssueCheck)
    assert surface_module.main.title == CHECK_TITLE
    assert surface_module.main.hint == CHECK_HINT
    assert surface_module.main.collect_issues is collect_agent_harness_surface_map_issues


def test_agent_harness_status_cli_emits_json_report(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'open_residue',
            'authority': {},
            'summary': {
                'surface_family_count': 1,
                'residue_counts': {'open': 1},
                'validation_issue_count': 0,
            },
            'surface_families': (),
            'residue_status': (),
            'open_residue': (),
            'validation_issues': (),
        },
    )

    exit_code = status_module.run(SimpleNamespace(json_output=True))

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload['status'] == 'open_residue'
    assert payload['schema_version'] == 7
    assert payload['source_map_ref'] == 'docs/_meta/agent_harness_surface_map.json'


def test_agent_harness_status_cli_fails_invalid_report(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'invalid',
            'authority': {},
            'summary': {
                'surface_family_count': 0,
                'residue_counts': {},
                'validation_issue_count': 1,
            },
            'surface_families': (),
            'residue_status': (),
            'open_residue': (),
            'validation_issues': ('missing map',),
        },
    )

    exit_code = status_module.run(SimpleNamespace(json_output=False))

    output = capsys.readouterr().out
    assert exit_code == 1
    assert 'Agent Harness Status' in output
    assert re.search(r'^  Status\s+: invalid$', output, flags=re.MULTILINE)
    assert 'missing map' in output


def test_agent_harness_status_cli_renders_feedback_loop_count(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'closed',
            'authority': {},
            'summary': {
                'surface_family_count': 12,
                'maintenance_question_count': 3,
                'unresolved_maintenance_question_count': 3,
                'decided_maintenance_question_count': 1,
                'review_trigger_count': 3,
                'feedback_loop_count': 1,
                'residue_counts': {'closed': 7},
                'validation_issue_count': 0,
            },
            'surface_families': (),
            'maintenance_questions': (),
            'review_triggers': (),
            'feedback_loops': (
                {
                    'id': 'test-first-feedback-loop',
                    'failure_signal': 'Focused tests fail before implementation.',
                },
            ),
            'residue_status': (),
            'open_residue': (),
            'validation_issues': (),
        },
    )

    exit_code = status_module.run(SimpleNamespace(json_output=False))

    output = capsys.readouterr().out
    assert exit_code == 0
    assert re.search(r'^  Unresolved questions\s+: 3$', output, flags=re.MULTILINE)
    assert re.search(r'^  Decided questions\s+: 1$', output, flags=re.MULTILINE)
    assert re.search(r'^  Deferred questions\s+: 0$', output, flags=re.MULTILINE)
    assert re.search(r'^  Feedback loops\s+: 1$', output, flags=re.MULTILINE)


def test_agent_harness_status_cli_renders_external_mechanism_facet_count(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'closed',
            'authority': {},
            'summary': {
                'surface_family_count': 12,
                'maintenance_question_count': 3,
                'unresolved_maintenance_question_count': 0,
                'decided_maintenance_question_count': 2,
                'deferred_maintenance_question_count': 1,
                'review_trigger_count': 3,
                'feedback_loop_count': 1,
                'external_mechanism_facet_count': 5,
                'residue_counts': {'closed': 7},
                'validation_issue_count': 0,
            },
            'surface_families': (),
            'external_mechanism_coverage': (),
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
    assert re.search(r'^  External mechanism facets\s+: 5$', output, flags=re.MULTILINE)


def test_agent_harness_status_cli_renders_actionable_harness_rows(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'closed',
            'authority': {},
            'summary': {
                'surface_family_count': 12,
                'maintenance_question_count': 3,
                'unresolved_maintenance_question_count': 0,
                'decided_maintenance_question_count': 2,
                'deferred_maintenance_question_count': 1,
                'review_trigger_count': 1,
                'feedback_loop_count': 1,
                'external_mechanism_facet_count': 1,
                'residue_counts': {'closed': 8},
                'validation_issue_count': 0,
            },
            'surface_families': (),
            'external_mechanism_coverage': (
                {
                    'facet': 'spec-change-lifecycle',
                    'external_reference_ids': ('github-spec-kit', 'openspec-upstream'),
                    'repo_projection_refs': ('feedback_loops', 'surface_families'),
                },
            ),
            'maintenance_questions': (),
            'review_triggers': (
                {
                    'id': 'harness-improvement-claim',
                    'trigger': 'A task claims to improve agent harness behavior.',
                    'required_action': 'Touch mapped surface families or record exclusions.',
                },
            ),
            'feedback_loops': (
                {
                    'id': 'test-first-feedback-loop',
                    'failure_signal': 'A focused test fails before implementation.',
                    'implementation_response': 'Change only enough production code to pass.',
                },
            ),
            'residue_status': (),
            'open_residue': (),
            'validation_issues': (),
        },
    )

    exit_code = status_module.run(SimpleNamespace(json_output=False))

    output = capsys.readouterr().out
    assert exit_code == 0
    assert 'External mechanism coverage' in output
    assert (
        'spec-change-lifecycle [github-spec-kit, openspec-upstream]: '
        'feedback_loops, surface_families'
    ) in output
    assert 'Review trigger actions' in output
    assert (
        'harness-improvement-claim: A task claims to improve agent harness behavior. -> '
        'Touch mapped surface families or record exclusions.'
    ) in output
    assert 'Feedback loop signals' in output
    assert (
        'test-first-feedback-loop: A focused test fails before implementation. -> '
        'Change only enough production code to pass.'
    ) in output


def test_agent_harness_status_cli_renders_surface_boundary_rows(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'closed',
            'authority': {},
            'summary': {
                'surface_family_count': 1,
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
            'surface_families': (
                {
                    'id': 'tao',
                    'tao_layer': 'tao',
                    'axis': 'normative',
                    'role': 'Judgment and evidence interpretation source.',
                    'canonical_paths': ('system/tao.md',),
                    'must_not_own': ('routing registry', 'projection surface'),
                    'gap': 'Harness analysis must explicitly start from Tao.',
                },
            ),
            'external_mechanism_coverage': (),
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
    assert 'Surface boundaries' in output
    assert (
        'tao [tao/normative]: Judgment and evidence interpretation source. | '
        'gap=Harness analysis must explicitly start from Tao. | '
        'must not own: routing registry, projection surface'
    ) in output


def test_agent_harness_status_cli_renders_external_reference_models(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'closed',
            'authority': {},
            'summary': {
                'surface_family_count': 0,
                'external_reference_count': 2,
                'maintenance_question_count': 0,
                'unresolved_maintenance_question_count': 0,
                'decided_maintenance_question_count': 0,
                'deferred_maintenance_question_count': 0,
                'review_trigger_count': 0,
                'feedback_loop_count': 0,
                'external_mechanism_facet_count': 2,
                'residue_counts': {'closed': 1},
                'validation_issue_count': 0,
            },
            'surface_families': (),
            'external_reference_models': (
                {
                    'id': 'github-spec-kit',
                    'name': 'GitHub Spec Kit',
                    'observed_date': '2026-06-05',
                    'observed_pattern': 'Spec-driven implementation workflow.',
                    'repo_decision': 'Use as external evidence only.',
                    'mechanism_facets': ('spec-change-lifecycle', 'implementation-execution'),
                    'repo_projection_refs': ('surface_families', 'proof_lanes'),
                },
                {
                    'id': 'superpowers',
                    'name': 'Superpowers',
                    'observed_date': '2026-06-05',
                    'observed_pattern': 'Method, skill, and review-loop packaging.',
                    'repo_decision': 'Absorb bounded patterns without importing authority.',
                    'mechanism_facets': ('skills-methods',),
                    'repo_projection_refs': ('skills/README.md',),
                },
            ),
            'external_mechanism_coverage': (),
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
    assert 'External reference models' in output
    assert (
        'github-spec-kit (GitHub Spec Kit) @ 2026-06-05: '
        'Spec-driven implementation workflow. -> Use as external evidence only. | '
        'facets: spec-change-lifecycle, implementation-execution | '
        'refs: surface_families, proof_lanes'
    ) in output
    assert (
        'superpowers (Superpowers) @ 2026-06-05: '
        'Method, skill, and review-loop packaging. -> '
        'Absorb bounded patterns without importing authority. | '
        'facets: skills-methods | refs: skills/README.md'
    ) in output


def test_agent_harness_status_cli_renders_residue_ledger_rows(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'open_residue',
            'authority': {},
            'summary': {
                'surface_family_count': 0,
                'external_reference_count': 0,
                'maintenance_question_count': 0,
                'unresolved_maintenance_question_count': 0,
                'decided_maintenance_question_count': 0,
                'deferred_maintenance_question_count': 0,
                'review_trigger_count': 0,
                'feedback_loop_count': 0,
                'external_mechanism_facet_count': 0,
                'residue_counts': {'accepted': 1, 'closed': 1, 'open': 1, 'rejected': 1},
                'validation_issue_count': 0,
            },
            'surface_families': (),
            'external_reference_models': (),
            'external_mechanism_coverage': (),
            'maintenance_questions': (),
            'review_triggers': (),
            'feedback_loops': (),
            'residue_status': (
                {
                    'id': 'wide-harness-coverage-principle',
                    'status': 'accepted',
                    'owner_surface': 'machine-manifests',
                    'source_finding_ids': ('coverage-wide-harness',),
                    'summary': 'Harness coverage stays wider than one tool.',
                    'proof_refs': ('docs/_meta/agent_harness_surface_map.json',),
                },
                {
                    'id': 'agent-harness-doctor',
                    'status': 'closed',
                    'owner_surface': 'proof-lanes',
                    'source_finding_ids': ('next-harness-doctor',),
                    'summary': 'Doctor validates the map.',
                    'proof_refs': (
                        'tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py',
                    ),
                },
                {
                    'id': 'generated-map-source',
                    'status': 'open',
                    'owner_surface': 'machine-manifests',
                    'source_finding_ids': (),
                    'summary': 'Generated map source is deferred.',
                    'next_action': 'Revisit when a second governed source exists.',
                },
                {
                    'id': 'external-authority-import',
                    'status': 'rejected',
                    'owner_surface': 'openspec',
                    'source_finding_ids': ('coverage-wide-harness',),
                    'summary': 'External project authority is not imported.',
                    'rationale': 'External references remain evidence.',
                },
            ),
            'open_residue': (
                {
                    'id': 'generated-map-source',
                    'status': 'open',
                    'owner_surface': 'machine-manifests',
                    'source_finding_ids': (),
                    'summary': 'Generated map source is deferred.',
                    'next_action': 'Revisit when a second governed source exists.',
                },
            ),
            'validation_issues': (),
        },
    )

    exit_code = status_module.run(SimpleNamespace(json_output=False))

    output = capsys.readouterr().out
    assert exit_code == 0
    assert 'Residue ledger' in output
    assert (
        'wide-harness-coverage-principle [accepted/machine-manifests]: '
        'Harness coverage stays wider than one tool. | findings: coverage-wide-harness | '
        'proof refs: docs/_meta/agent_harness_surface_map.json'
    ) in output
    assert (
        'agent-harness-doctor [closed/proof-lanes]: Doctor validates the map. | '
        'findings: next-harness-doctor | proof refs: '
        'tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py'
    ) in output
    assert (
        'generated-map-source [open/machine-manifests]: Generated map source is deferred. | '
        'findings: none | next action: Revisit when a second governed source exists.'
    ) in output
    assert (
        'external-authority-import [rejected/openspec]: External project authority is not imported. | '
        'findings: coverage-wide-harness | rationale: External references remain evidence.'
    ) in output


def test_agent_harness_status_cli_renders_authority_refs(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'closed',
            'authority': {
                'source_text': 'system/tao.md',
                'normative_authority_ref': 'openspec/specs/agent-surface-contracts/spec.md',
                'analysis_dossier': 'docs/studies/dossiers/agent-harness-surface-map.md',
            },
            'summary': {
                'surface_family_count': 0,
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
    assert 'Authority refs' in output
    assert 'source_text: system/tao.md' in output
    assert 'normative_authority_ref: openspec/specs/agent-surface-contracts/spec.md' in output
    assert 'analysis_dossier: docs/studies/dossiers/agent-harness-surface-map.md' in output


def test_agent_harness_status_cli_renders_tao_chain(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'closed',
            'authority': {},
            'tao_chain': (
                'tao',
                'subject',
                'contract',
                'ir',
                'transition',
                'inscription',
                'chronicle',
                'evolve',
            ),
            'summary': {
                'surface_family_count': 0,
                'external_reference_count': 0,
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
            'external_reference_models': (),
            'external_mechanism_coverage': (),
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
    assert 'Tao chain' in output
    assert (
        'tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve'
        in output
    )


def test_agent_harness_status_cli_renders_harness_thesis(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'closed',
            'authority': {},
            'thesis': (
                'An agent harness is the composed operating membrane. '
                'It is not a new lifecycle authority.'
            ),
            'map_last_updated': '2026-06-05',
            'summary': {
                'surface_family_count': 0,
                'external_reference_count': 0,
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
            'external_reference_models': (),
            'external_mechanism_coverage': (),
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
    assert 'Harness thesis' in output
    assert (
        'updated=2026-06-05 | An agent harness is the composed operating membrane. '
        'It is not a new lifecycle authority.'
    ) in output


def test_agent_harness_status_cli_renders_maintenance_posture_rows(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(status_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        status_module,
        'build_agent_harness_status_report',
        lambda _root: {
            'schema_version': 7,
            'source_map_ref': 'docs/_meta/agent_harness_surface_map.json',
            'status': 'closed',
            'authority': {},
            'summary': {
                'surface_family_count': 0,
                'maintenance_question_count': 2,
                'unresolved_maintenance_question_count': 0,
                'decided_maintenance_question_count': 1,
                'deferred_maintenance_question_count': 1,
                'review_trigger_count': 0,
                'feedback_loop_count': 0,
                'external_mechanism_facet_count': 0,
                'residue_counts': {'closed': 1},
                'validation_issue_count': 0,
            },
            'surface_families': (),
            'external_mechanism_coverage': (),
            'maintenance_questions': (
                {
                    'id': 'strong-claim-chronicle-evidence',
                    'question': 'How should strong completion claims be proven?',
                    'status': 'decided',
                    'owner_surface': 'completion-claims',
                    'opened_date': '2026-06-05',
                    'review_cadence': 'on-trigger',
                    'decision_surface': 'OpenSpec',
                    'rationale': 'Chronicle evidence is required.',
                    'decision_date': '2026-06-05',
                    'proof_refs': (
                        'system/tao.md',
                        'openspec/specs/agent-surface-contracts/spec.md',
                    ),
                },
                {
                    'id': 'generated-map-source',
                    'question': 'Should the map gain a generated source?',
                    'status': 'deferred',
                    'owner_surface': 'machine-manifests',
                    'opened_date': '2026-06-05',
                    'review_cadence': 'on-trigger',
                    'decision_surface': 'OpenSpec',
                    'rationale': 'One source remains sufficient.',
                    'revisit_trigger': 'Revisit when a second governed source exists.',
                    'proof_refs': ('docs/_meta/agent_harness_surface_map.json',),
                },
            ),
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
    assert 'Maintenance posture' in output
    assert (
        'strong-claim-chronicle-evidence [decided/completion-claims]: '
        'How should strong completion claims be proven? -> OpenSpec | opened=2026-06-05 | '
        'cadence=on-trigger | rationale=Chronicle evidence is required. | '
        'decision_date=2026-06-05 | proof refs: system/tao.md, '
        'openspec/specs/agent-surface-contracts/spec.md'
    ) in output
    assert (
        'generated-map-source [deferred/machine-manifests]: '
        'Should the map gain a generated source? -> OpenSpec | opened=2026-06-05 | '
        'cadence=on-trigger | rationale=One source remains sufficient. | '
        'revisit=Revisit when a second governed source exists. | '
        'proof refs: docs/_meta/agent_harness_surface_map.json'
    ) in output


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
            'schema_version': 7,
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
                    'constraint': 'Include OpenSpec, Spec Kit, Superpowers, and MCP as harness evidence.',
                    'covered_by': ('external_reference_models', 'external_mechanism_coverage'),
                },
            ),
            'completeness_tests': (
                {
                    'id': 'not-one-surface',
                    'question': 'Is the harness only one runner surface?',
                    'expected_answer': 'No. Harness spans authority, runtime, proof, and projection.',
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
        'harness evidence. [external_reference_models, external_mechanism_coverage]'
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
