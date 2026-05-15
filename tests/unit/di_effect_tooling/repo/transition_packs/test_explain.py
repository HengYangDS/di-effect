"""Tests for transition profile explanation projection."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from di_effect_tooling.repo.transition_packs import profile_cli
from di_effect_tooling.repo.transition_packs.explain import (
    TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION,
)
from di_effect_tooling.repo.transition_packs.explain import explain_external_governance_profile_path
from di_effect_tooling.repo.transition_packs.explain import transition_profile_explain_summary_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _write_profile(tmp_path: Path, *, intervention: str = 'observe') -> Path:
    profile_path = tmp_path / 'governance-profile.json'
    profile_path.write_text(
        json.dumps(
            {
                'project': {
                    'profile_id': 'quant-fixture',
                    'repo_kind': 'python',
                    'root_refs': ['.'],
                    'command_surfaces': ['pytest'],
                },
                'subjects': {
                    'subject_ids': ['project.quant.model'],
                    'owner_surfaces': ['src/model.py'],
                },
                'policy': {
                    'mode': 'observe',
                    'allowed_interventions': [intervention],
                },
                'proof': {
                    'proof_set_ids': ['unit'],
                    'commands': ['pytest'],
                },
                'evidence_sink': {
                    'sink_id': 'local-json',
                    'kind': 'local',
                    'refs': ['var/evidence'],
                },
            },
            indent=2,
            sort_keys=True,
        ),
        encoding='utf-8',
    )
    return profile_path


# ============================================================================
# Tests
# ============================================================================


def test_explain_external_governance_profile_path_is_static_gate_a_payload(
    tmp_path: Path,
) -> None:
    profile_path = _write_profile(tmp_path)

    payload = explain_external_governance_profile_path(profile_path)

    assert payload['schema_version'] == TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION
    assert payload['scope'] == 'static-analysis-only'
    assert payload['profile_kind'] == 'external-governance'
    assert payload['status'] == 'ready'
    assert payload['selected'] == {
        'rail': 'governance',
        'pack_id': 'governance',
        'mode': 'observe',
        'profile_id': 'quant-fixture',
        'subject_refs': ['project.quant.model'],
    }
    assert payload['runtime_posture']['will_execute_proofs'] is False
    assert payload['runtime_posture']['will_write_evidence'] is False
    assert payload['runtime_posture']['will_mutate'] is False
    assert 'mutation' in payload['runtime_posture']['unsupported_actions']
    assert payload['profile']['command_refs'] == ['pytest']
    assert payload['profile']['evidence_sink_refs'] == ['var/evidence']


def test_explain_external_governance_profile_reports_unsupported_intervention(
    tmp_path: Path,
) -> None:
    profile_path = _write_profile(tmp_path, intervention='auto')

    payload = explain_external_governance_profile_path(profile_path)

    assert payload['status'] == 'warning'
    assert payload['diagnostics']['unsupported_interventions'] == ['auto']
    assert 'unsupported interventions declared: auto' in payload['diagnostics']['warnings']


def test_transition_profile_explain_summary_is_compact(tmp_path: Path) -> None:
    lines = transition_profile_explain_summary_lines(
        explain_external_governance_profile_path(_write_profile(tmp_path))
    )

    assert lines[0] == 'schema: {}'.format(TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION)
    assert 'status: ready' in lines
    assert 'profile: quant-fixture rail=governance mode=observe' in lines
    assert 'pack: governance' in lines
    assert 'subjects: project.quant.model' in lines


def test_profile_explain_cli_emits_json(tmp_path: Path, capsys: object) -> None:
    exit_code = profile_cli.main(['--profile', str(_write_profile(tmp_path)), '--output', 'json'])

    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload['schema_version'] == TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION
    assert payload['selected']['pack_id'] == 'governance'


def test_profile_explain_cli_strict_fails_on_warnings(
    tmp_path: Path,
    capsys: object,
) -> None:
    exit_code = profile_cli.main(
        ['--profile', str(_write_profile(tmp_path, intervention='block')), '--strict']
    )

    assert exit_code == 1
    assert 'status: warning' in capsys.readouterr().out
