"""Tests for scripts.run.run_docos_rollout helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_docos_rollout

# ============================================================================
# Tests
# ============================================================================


def test_plan_skips_writing_in_check_mode(tmp_path: Path):
    context = {'root': tmp_path, 'mode': 'check'}
    note_path = tmp_path / 'changes' / '2026-03-03-docos-rollout.md'
    code = run_docos_rollout._run_plan(context)  # noqa: SLF001
    assert code == 0
    assert not note_path.exists()


def test_plan_keeps_existing_note(tmp_path: Path):
    note_path = tmp_path / 'changes' / '2026-03-03-docos-rollout.md'
    note_path.parent.mkdir(parents=True, exist_ok=True)
    note_path.write_text('existing\n', encoding='utf-8')
    context = {'root': tmp_path, 'mode': 'apply'}
    code = run_docos_rollout._run_plan(context)  # noqa: SLF001
    assert code == 0
    assert note_path.read_text(encoding='utf-8') == 'existing\n'


def test_control_plane_uses_filesystem_source(monkeypatch, tmp_path: Path):
    captured = {}

    def fake_run_command(command, *, cwd):  # noqa: ANN001
        captured['command'] = command
        captured['cwd'] = cwd
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_docos_rollout, 'run_command', fake_run_command)
    context = {'root': tmp_path, 'mode': 'check'}
    code = run_docos_rollout._run_control_plane(context)  # noqa: SLF001
    assert code == 0
    assert captured['cwd'] == tmp_path
    assert '--source' in captured['command']
    source_idx = captured['command'].index('--source')
    assert captured['command'][source_idx + 1] == 'filesystem'
    assert '--prune' in captured['command']
    assert '--check' in captured['command']


def test_quality_runs_strict_contract_precheck(monkeypatch, tmp_path: Path):
    captured = []

    def fake_run_command(command, *, cwd):  # noqa: ANN001
        captured.append((command, cwd))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_docos_rollout, 'run_command', fake_run_command)
    context = {
        'root': tmp_path,
        'quality_root': '.',
        'contracts_warn_only': True,
        'uniqueness_warn_only': True,
        'uniqueness_threshold': 0.95,
        'contracts_strict_paths': ['docs/planning/02'],
    }
    code = run_docos_rollout._run_quality(context)  # noqa: SLF001
    assert code == 0
    assert len(captured) == 10
    strict_contracts = captured[0][0]
    global_contracts = captured[1][0]
    uniqueness = captured[2][0]
    integrity_modules = [' '.join(command) for command, _cwd in captured[3:]]
    assert captured[0][1] == tmp_path
    assert 'scripts.checks.check_doc_contracts' in ' '.join(strict_contracts)
    assert strict_contracts[strict_contracts.index('--root') + 1] == '.'
    assert 'docs/planning/02' in strict_contracts
    assert '--warn-only' not in strict_contracts
    assert 'scripts.checks.check_doc_contracts' in ' '.join(global_contracts)
    assert global_contracts[global_contracts.index('--root') + 1] == '.'
    assert '--warn-only' in global_contracts
    assert 'scripts.checks.check_doc_uniqueness' in ' '.join(uniqueness)
    assert uniqueness[uniqueness.index('--root') + 1] == '.'
    assert '--warn-only' in uniqueness
    assert any('scripts.checks.check_doc_path_guidance' in command for command in integrity_modules)


def test_quality_skips_strict_precheck_when_contracts_fail_mode(
    monkeypatch,
    tmp_path: Path,
):
    captured = []

    def fake_run_command(command, *, cwd):  # noqa: ANN001
        captured.append((command, cwd))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_docos_rollout, 'run_command', fake_run_command)
    context = {
        'root': tmp_path,
        'quality_root': '.',
        'contracts_warn_only': False,
        'uniqueness_warn_only': True,
        'uniqueness_threshold': 0.95,
        'contracts_strict_paths': ['docs/planning/02'],
    }
    code = run_docos_rollout._run_quality(context)  # noqa: SLF001
    assert code == 0
    assert len(captured) == 9
    global_contracts = captured[0][0]
    integrity_modules = [' '.join(command) for command, _cwd in captured[2:]]
    assert 'scripts.checks.check_doc_contracts' in ' '.join(global_contracts)
    assert global_contracts[global_contracts.index('--root') + 1] == '.'
    assert '--warn-only' not in global_contracts
    assert any('scripts.checks.check_doc_path_guidance' in command for command in integrity_modules)
