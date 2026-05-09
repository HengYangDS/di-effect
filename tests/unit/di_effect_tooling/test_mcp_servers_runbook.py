"""Tests for di_effect_tooling.mcp.servers.runbook."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.mcp.servers.runbook as module
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _inventory_rows() -> object:
    return [
        {
            'command': 'di-effect test changed',
            'purpose': 'Run changed tests',
            'example': 'di-effect test changed --working-tree-scope',
            'source': 'docs/guides/reference/runbook-registry.md',
        },
        {
            'command': 'di-effect repo openspec check toolchain-probe',
            'purpose': 'Probe OpenSpec toolchain health',
            'example': 'di-effect repo openspec check toolchain-probe',
            'source': 'docs/guides/reference/runbook-registry.md',
        },
    ]


# ============================================================================
# Tests
# ============================================================================


def test_match_score_prefers_exact_phrase_hit() -> None:
    score = module._match_score('alpha beta alpha', 'alpha beta')  # noqa: SLF001
    assert score >= 10


def test_runbook_search_blocks_on_server_checkout_drift(monkeypatch: pytest.MonkeyPatch) -> None:
    blocked = {'ok': False, 'blocked': True, 'message': 'stale server'}
    monkeypatch.setattr(
        module,
        'server_repo_paths_checkout_drift_payload',
        lambda **_kwargs: blocked,
    )
    monkeypatch.setattr(
        module,
        'load_runbook_cli_inventory',
        lambda _path: (_ for _ in ()).throw(AssertionError('loader must not run')),
    )

    assert module.runbook_search('openspec') == blocked


def test_runbook_get_blocks_on_server_checkout_drift(monkeypatch: pytest.MonkeyPatch) -> None:
    blocked = {'ok': False, 'blocked': True, 'message': 'stale server'}
    monkeypatch.setattr(
        module,
        'server_repo_paths_checkout_drift_payload',
        lambda **_kwargs: blocked,
    )
    monkeypatch.setattr(
        module,
        'load_runbook_cli_inventory',
        lambda _path: (_ for _ in ()).throw(AssertionError('loader must not run')),
    )

    assert module.runbook_get('di-effect test changed') == blocked


def test_runbook_search_ranks_matching_rows(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        module,
        'REPO_PATHS',
        TestNamespace(root=Path(tmp_path), runbook_registry=Path(tmp_path) / 'registry.md'),
    )
    monkeypatch.setattr(module, 'load_runbook_cli_inventory', lambda _path: _inventory_rows())

    payload = module.runbook_search('openspec', limit=5)

    assert payload['query'] == 'openspec'
    assert payload['results'][0]['command'] == 'di-effect repo openspec check toolchain-probe'


def test_runbook_get_returns_matching_row(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        module,
        'REPO_PATHS',
        TestNamespace(root=Path(tmp_path), runbook_registry=Path(tmp_path) / 'registry.md'),
    )
    monkeypatch.setattr(module, 'load_runbook_cli_inventory', lambda _path: _inventory_rows())

    payload = module.runbook_get('di-effect test changed')

    assert payload['ok'] is True
    assert payload['purpose'] == 'Run changed tests'
    assert payload['example'] == 'di-effect test changed --working-tree-scope'


def test_runbook_get_returns_error_for_missing_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        module,
        'REPO_PATHS',
        TestNamespace(root=Path(tmp_path), runbook_registry=Path(tmp_path) / 'registry.md'),
    )
    monkeypatch.setattr(module, 'load_runbook_cli_inventory', lambda _path: _inventory_rows())

    payload = module.runbook_get('missing-command')

    assert payload == {'ok': False, 'error': 'Command not found: missing-command'}


def test_runbook_search_matches_example_field(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        module,
        'REPO_PATHS',
        TestNamespace(root=Path(tmp_path), runbook_registry=Path(tmp_path) / 'registry.md'),
    )
    monkeypatch.setattr(module, 'load_runbook_cli_inventory', lambda _path: _inventory_rows())

    payload = module.runbook_search('working-tree-scope', limit=5)

    assert payload['results'][0]['command'] == 'di-effect test changed'
