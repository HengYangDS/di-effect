"""Tests for transition pack catalog CLI."""

# ============================================================================
# Imports
# ============================================================================

import json

import di_effect_tooling.repo.transition_packs.cli as cli

# ============================================================================
# Tests
# ============================================================================


def test_transition_pack_cli_emits_summary(capsys: object) -> None:
    exit_code = cli.main(['--rail', 'governance'])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert 'model: Declare -> Compile -> Run -> Prove -> Evolve' in output
    assert 'packs: 1' in output
    assert '- governance [governance] mode=observe' in output


def test_transition_pack_cli_emits_json(capsys: object) -> None:
    exit_code = cli.main(['--output', 'json', '--rail', 'capability'])

    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload['count'] == 3
    assert {pack['pack_id'] for pack in payload['packs']} == {
        'data-pipeline',
        'orchestration-compiled-source',
        'orchestration-projection',
    }


def test_transition_pack_cli_returns_nonzero_for_missing_pack(capsys: object) -> None:
    exit_code = cli.main(['--pack', 'missing-pack', '--output', 'json'])

    assert exit_code == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload['count'] == 0
