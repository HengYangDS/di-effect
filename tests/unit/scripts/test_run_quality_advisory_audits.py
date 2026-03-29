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


def test_run_warn_only_keeps_section_header_findings_non_blocking(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    coverage_json = tmp_path / 'coverage.json'
    coverage_json.write_text('{}', encoding='utf-8')
    calls = []
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        _ = cwd
        calls.append((label, list(command)))
        if label == 'Advisory: root section headers':
            return 1
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(warn_only=True, diff_coverage_json=coverage_json.as_posix())
    )

    assert exit_code == 0
    section_call = next(
        command for label, command in calls if label == 'Advisory: root section headers'
    )
    assert section_call == [
        module.sys.executable,
        '-m',
        'scripts.checks.check_section_governance',
        '--check',
        '--warn-only',
        '--profile',
        'root-critical',
    ]
    assert not any(label == 'Advisory: OpenSpec archive layout' for label, _ in calls)
    assert any('warn-only enabled' in line for line in emitted)


def test_run_strict_fail_blocks_on_section_header_findings(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    coverage_json = tmp_path / 'coverage.json'
    coverage_json.write_text('{}', encoding='utf-8')

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        _ = (command, cwd)
        if label == 'Advisory: root section headers':
            return 1
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(warn_only=False, diff_coverage_json=coverage_json.as_posix())
    )

    assert exit_code == 1


def test_optional_external_audits_include_mature_tools_when_available(monkeypatch, tmp_path: Path):
    workflow = Path('.github/workflows/ci.yml')
    dockerfile = Path('tools/demo/Dockerfile')
    shell = Path('scripts/demo.sh')
    monkeypatch.setattr(
        module.style_tools,
        '_list_workflow_style_targets',
        lambda _root: [workflow],
    )  # noqa: SLF001
    monkeypatch.setattr(
        module.style_tools,
        '_list_dockerfile_style_targets',
        lambda _root: [dockerfile],
    )  # noqa: SLF001
    monkeypatch.setattr(
        module.style_tools,
        '_list_shell_style_targets',
        lambda _root: [shell],
    )  # noqa: SLF001
    monkeypatch.setattr(module.shutil, 'which', lambda name: name)

    audits = module._optional_external_audits(tmp_path)  # noqa: SLF001

    labels = [row[0] for row in audits]
    assert 'Advisory: GitHub workflow lint' in labels
    assert 'Advisory: Dockerfile lint (tools/demo/Dockerfile)' in labels
    assert 'Advisory: shell format drift' in labels


def test_optional_external_audits_include_gitlab_ci_validation_when_available(
    monkeypatch, tmp_path: Path
):
    monkeypatch.setattr(module.style_tools, '_list_workflow_style_targets', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(module.style_tools, '_list_dockerfile_style_targets', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(module.style_tools, '_list_shell_style_targets', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(module.shutil, 'which', lambda _name: None)
    monkeypatch.setattr(
        module.gitlab_ci_validation,
        'list_gitlab_ci_targets',
        lambda _root: [Path('.gitlab-ci.yml')],
    )
    monkeypatch.setattr(
        module.gitlab_ci_validation,
        'available_gitlab_validators',
        lambda: ('glab',),
    )
    monkeypatch.setattr(
        module.gitlab_ci_validation,
        'build_gitlab_validation_command',
        lambda **_kwargs: ['glab', 'ci', 'lint', '.gitlab-ci.yml', '--dry-run', '--include-jobs'],
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    audits = module._optional_external_audits(tmp_path)  # noqa: SLF001

    labels = [row[0] for row in audits]
    assert 'Advisory: GitLab CI validation (.gitlab-ci.yml)' in labels
