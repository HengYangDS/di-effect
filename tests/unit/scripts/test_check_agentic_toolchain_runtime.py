"""Tests for scripts.checks.check_agentic_toolchain_runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_agentic_toolchain_runtime as module

# ============================================================================
# Helpers
# ============================================================================


def _write_runtime_contract_files(tmp_path: Path) -> None:
    dockerfile = tmp_path / 'tools/agentic/Dockerfile'
    dockerfile.parent.mkdir(parents=True, exist_ok=True)
    dockerfile.write_text(
        'FROM python:3.12-slim AS agentic-base\n'
        'FROM agentic-base AS agentic-openspec\n'
        'RUN npm i -g @fission-ai/openspec\n',
        encoding='utf-8',
    )

    compose = tmp_path / 'tools/agentic/docker-compose.agentic-tools.yml'
    compose.parent.mkdir(parents=True, exist_ok=True)
    compose.write_text(
        'services:\n'
        '  openspec:\n'
        '    image: di-effect-agentic-openspec:local\n'
        '    build:\n'
        '      target: agentic-openspec\n',
        encoding='utf-8',
    )

    readme = tmp_path / 'tools/agentic/README.md'
    readme.write_text('# Agentic Toolchain\n', encoding='utf-8')

    env_file = tmp_path / '.config/env/tools/.env.tools.example'
    env_file.parent.mkdir(parents=True, exist_ok=True)
    env_file.write_text(
        'DI_EFFECT_AGENTIC_OPENSPEC_VERSION=1.2.0\n',
        encoding='utf-8',
    )

    runtime_doc = tmp_path / 'docs/planning/cutover/co-006-agentic-toolchain-runtime-stack.md'
    runtime_doc.parent.mkdir(parents=True, exist_ok=True)
    runtime_doc.write_text('# Runtime\n', encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_missing_required_files(tmp_path: Path):
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert issues
    assert any('missing required file' in issue for issue in issues)


def test_collect_issues_accepts_valid_runtime_contract_files(tmp_path: Path):
    _write_runtime_contract_files(tmp_path)
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_detects_missing_tool_tokens(tmp_path: Path):
    _write_runtime_contract_files(tmp_path)
    dockerfile = tmp_path / 'tools/agentic/Dockerfile'
    dockerfile.write_text(
        'FROM python:3.12-slim AS agentic-base\n',
        encoding='utf-8',
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('@fission-ai/openspec' in issue for issue in issues)


def test_collect_issues_detects_forbidden_coupling_tokens(tmp_path: Path):
    _write_runtime_contract_files(tmp_path)
    dockerfile = tmp_path / 'tools/agentic/Dockerfile'
    dockerfile.write_text(
        (
            'FROM python:3.12-slim AS agentic-base\n'
            'FROM agentic-base AS agentic-openspec\n'
            'RUN npm i -g @fission-ai/openspec task-master-ai\n'
            'FROM agentic-base AS agentic-legacy\n'
            'COPY tools/autonomy/scripts /opt/di-effect/tools/autonomy/scripts\n'
        ),
        encoding='utf-8',
    )
    compose = tmp_path / 'tools/agentic/docker-compose.agentic-tools.yml'
    compose.write_text(
        (
            'services:\n'
            '  openspec:\n'
            '    image: di-effect-agentic-openspec:local\n'
            '    build:\n'
            '      target: agentic-openspec\n'
            '  taskmaster:\n'
            '    image: di-effect-agentic-taskmaster:local\n'
            '    build:\n'
            '      target: agentic-taskmaster\n'
            'environment:\n'
            '  AUTONOMY_REPO_ROOT: /workspace\n'
        ),
        encoding='utf-8',
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('forbidden token' in issue for issue in issues)
    assert any('contains unexpected stage: agentic-legacy' in issue for issue in issues)
    assert any('contains unexpected service: taskmaster' in issue for issue in issues)


def test_main_emits_failure_report_when_runtime_contract_drifts(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root: ['missing required file: tools/agentic/Dockerfile'],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Agentic toolchain runtime contract',
        issues=['missing required file: tools/agentic/Dockerfile'],
        hint=(
            'keep Dockerfile, compose service, env example, and runtime docs aligned '
            'with the Docker-first agentic toolchain contract'
        ),
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Agentic toolchain runtime contract'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_runtime_contract_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_issues', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Agentic toolchain runtime contract passed.']
