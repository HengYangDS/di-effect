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
    monkeypatch.setattr(
        module.external_quality_tools,
        '_plan_external_quality_tool_audits',
        lambda _root: (
            [
                ('Advisory: GitHub workflow lint', ['actionlint'], 'actionlint'),
                (
                    'Advisory: Dockerfile lint (tools/demo/Dockerfile)',
                    ['hadolint', 'tools/demo/Dockerfile'],
                    'hadolint:tools/demo/Dockerfile',
                ),
                ('Advisory: shell format drift', ['shfmt', '-d', 'scripts/demo.sh'], 'shfmt'),
            ],
            [],
        ),
    )  # noqa: SLF001

    audits = module._optional_external_audits(tmp_path)  # noqa: SLF001

    labels = [row[0] for row in audits]
    assert 'Advisory: GitHub workflow lint' in labels
    assert 'Advisory: Dockerfile lint (tools/demo/Dockerfile)' in labels
    assert 'Advisory: shell format drift' in labels


def test_optional_external_audits_include_gitlab_ci_validation_when_available(
    monkeypatch, tmp_path: Path
):
    monkeypatch.setattr(
        module.external_quality_tools,
        '_plan_external_quality_tool_audits',
        lambda _root: (
            [
                (
                    'Advisory: GitLab CI validation (.gitlab-ci.yml)',
                    ['glab', 'ci', 'lint', '.gitlab-ci.yml', '--dry-run', '--include-jobs'],
                    'gitlab-ci-validate:.gitlab-ci.yml',
                )
            ],
            [],
        ),
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    audits = module._optional_external_audits(tmp_path)  # noqa: SLF001

    labels = [row[0] for row in audits]
    assert 'Advisory: GitLab CI validation (.gitlab-ci.yml)' in labels


def test_optional_external_audits_emit_skip_messages_from_catalog(monkeypatch, tmp_path: Path):
    emitted = []
    monkeypatch.setattr(
        module.external_quality_tools,
        '_plan_external_quality_tool_audits',
        lambda _root: (
            [],
            [
                'Advisory: GitHub workflow lint skipped (no workflow targets).',
                'Advisory: GitLab CI validation skipped (glab unavailable).',
            ],
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    audits = module._optional_external_audits(tmp_path)  # noqa: SLF001

    assert audits == []
    assert emitted == [
        'Advisory: GitHub workflow lint skipped (no workflow targets).',
        'Advisory: GitLab CI validation skipped (glab unavailable).',
    ]
