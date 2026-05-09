"""Tests for the advisory quality audit runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.ci.quality.advisory as module
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_governance_check_command,
)
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_run_warn_only_keeps_section_header_findings_non_blocking(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    coverage_json = tmp_path / 'coverage.json'
    coverage_json.write_text('{}', encoding='utf-8')
    calls = []
    emitted = []

    def _fake_run(label: object, command: object, *, cwd: object) -> int:  # noqa: ANN001
        _ = cwd
        calls.append((label, list(command)))
        if label == 'Advisory: root section headers':
            return 1
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'plan_external_quality_tool_audits', lambda _root: ([], []))

    exit_code = module.run(
        TestNamespace(warn_only=True, diff_coverage_json=coverage_json.as_posix()),
        root=tmp_path,
        emit=emitted.append,
    )

    assert exit_code == 0
    section_call = next(
        command for label, command in calls if label == 'Advisory: root section headers'
    )
    contracts_call = next(
        command for label, command in calls if label == 'Advisory: root doc contracts'
    )
    path_guidance_call = next(
        command for label, command in calls if label == 'Advisory: root doc path guidance'
    )
    assert section_call == module.build_repo_governance_check_command(
        'sections',
        '--check',
        '--warn-only',
        '--profile',
        'root-critical',
    )
    assert contracts_call == build_docs_governance_check_command(
        'contracts', *module.ROOT_GUIDANCE_DOC_TARGETS
    )
    assert path_guidance_call == build_docs_governance_check_command(
        'path-guidance',
        *module.ROOT_GUIDANCE_DOC_TARGETS,
    )
    assert any('warn-only enabled' in line for line in emitted)


def test_run_strict_fail_blocks_on_root_doc_contract_findings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    coverage_json = tmp_path / 'coverage.json'
    coverage_json.write_text('{}', encoding='utf-8')

    def _fake_run(label: object, command: object, *, cwd: object) -> int:  # noqa: ANN001
        _ = (command, cwd)
        if label == 'Advisory: root doc contracts':
            return 1
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'plan_external_quality_tool_audits', lambda _root: ([], []))

    exit_code = module.run(
        TestNamespace(warn_only=False, diff_coverage_json=coverage_json.as_posix()),
        root=tmp_path,
        emit=lambda *_args, **_kwargs: None,
    )

    assert exit_code == 1


def test_run_emits_diff_coverage_skip_when_report_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    emitted = []
    monkeypatch.setattr(module, 'run_labeled_command', lambda *args, **kwargs: 0)
    monkeypatch.setattr(module, 'plan_external_quality_tool_audits', lambda _root: ([], []))

    exit_code = module.run(
        TestNamespace(warn_only=True, diff_coverage_json='var/reports/missing.json'),
        root=tmp_path,
        emit=emitted.append,
    )

    assert exit_code == 0
    assert emitted[0] == (
        f'Advisory: diff coverage skipped (coverage JSON missing: '
        f'{tmp_path / "var/reports/missing.json"})'
    )


def test_advisory_audits_use_canonical_module_commands(tmp_path: Path) -> None:
    coverage_json = tmp_path / 'coverage.json'
    coverage_json.write_text('{}', encoding='utf-8')

    audits = module._advisory_audits(  # noqa: SLF001
        tmp_path,
        diff_coverage_json=coverage_json.as_posix(),
        emit=lambda *_args, **_kwargs: None,
    )

    by_label = {label: command for label, command, _failure_name in audits}
    assert by_label[
        'Advisory: commit message convention'
    ] == build_required_command_plane_tool_command(
        'repo.branch.commit-messages',
        python_executable=module.sys.executable,
    )
    assert by_label['Advisory: diff coverage'] == build_required_command_plane_tool_command(
        'repo.check.quality.diff-coverage',
        '--coverage-json',
        coverage_json.as_posix(),
        python_executable=module.sys.executable,
    )


def test_optional_external_audits_include_mature_tools_when_available(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        module,
        'plan_external_quality_tool_audits',
        lambda _root: (
            [
                ('Advisory: GitHub workflow lint', ['actionlint'], 'actionlint'),
                (
                    'Advisory: Dockerfile lint (tools/demo/Dockerfile)',
                    ['hadolint', 'tools/demo/Dockerfile'],
                    'hadolint:tools/demo/Dockerfile',
                ),
            ],
            [],
        ),
    )

    audits = module.optional_external_audits(tmp_path, emit=lambda *_args, **_kwargs: None)

    labels = [row[0] for row in audits]
    assert 'Advisory: GitHub workflow lint' in labels
    assert 'Advisory: Dockerfile lint (tools/demo/Dockerfile)' in labels


def test_optional_external_audits_emit_skip_messages_from_catalog(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'plan_external_quality_tool_audits',
        lambda _root: (
            [],
            [
                'Advisory: GitHub workflow lint skipped (no workflow targets).',
                'Advisory: GitLab CI validation skipped (glab unavailable).',
            ],
        ),
    )

    audits = module.optional_external_audits(tmp_path, emit=emitted.append)

    assert audits == []
    assert emitted == [
        'Advisory: GitHub workflow lint skipped (no workflow targets).',
        'Advisory: GitLab CI validation skipped (glab unavailable).',
    ]
