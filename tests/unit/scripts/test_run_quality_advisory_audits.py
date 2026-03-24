"""Tests for scripts.run.run_quality_advisory_audits."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_quality_advisory_audits as module

# ============================================================================
# Tests
# ============================================================================


def test_run_warn_only_keeps_archive_layout_findings_non_blocking(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    coverage_json = tmp_path / 'coverage.json'
    coverage_json.write_text('{}', encoding='utf-8')
    calls = []
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        _ = cwd
        calls.append((label, list(command)))
        if label == 'Advisory: OpenSpec archive layout':
            return 1
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(warn_only=True, diff_coverage_json=coverage_json.as_posix())
    )

    assert exit_code == 0
    section_call = next(command for label, command in calls if label == 'Advisory: root section headers')
    assert section_call == [
        module.sys.executable,
        '-m',
        'scripts.checks.check_section_governance',
        '--check',
        '--warn-only',
        '--profile',
        'root-critical',
    ]
    assert any(label == 'Advisory: OpenSpec archive layout' for label, _ in calls)
    archive_call = next(command for label, command in calls if label == 'Advisory: OpenSpec archive layout')
    assert archive_call == [
        module.sys.executable,
        '-m',
        'scripts.maintenance.normalize_openspec_archive_layout',
        '--check',
    ]
    assert any('warn-only enabled' in line for line in emitted)


def test_run_strict_fail_blocks_on_archive_layout_findings(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    coverage_json = tmp_path / 'coverage.json'
    coverage_json.write_text('{}', encoding='utf-8')

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        _ = (command, cwd)
        if label == 'Advisory: OpenSpec archive layout':
            return 1
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(warn_only=False, diff_coverage_json=coverage_json.as_posix())
    )

    assert exit_code == 1
