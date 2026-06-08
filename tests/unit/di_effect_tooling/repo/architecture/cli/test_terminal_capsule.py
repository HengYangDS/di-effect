"""Tests for terminal architecture capsule CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.architecture.cli.terminal_capsule as module
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def _args(**overrides: object) -> TestNamespace:
    payload = {
        'output': Path('var/reports/architecture/terminal-agent-capsule.json'),
        'check': False,
        'print_json': False,
    }
    payload.update(overrides)
    return TestNamespace(**payload)


def test_run_writes_terminal_capsule(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    code = module.run(_args())

    output_path = tmp_path / 'var/reports/architecture/terminal-agent-capsule.json'
    assert code == 0
    payload = load_json_mapping_file(output_path)
    assert payload['schema_version'] == 'di-effect.terminal-agent-capsule.v1'
    assert payload['capsule_id'] == 'terminal-agent-capsule.di-effect-kernel-compiler'
    assert payload['subject_cards']


def test_run_check_does_not_write_terminal_capsule(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    code = module.run(_args(check=True))

    assert code == 0
    assert not (tmp_path / 'var/reports/architecture/terminal-agent-capsule.json').exists()


def test_run_returns_error_when_capsule_validation_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'validate_terminal_agent_capsule', lambda payload: ('bad',))

    assert module.run(_args()) == 2
