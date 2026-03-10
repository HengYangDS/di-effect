"""Tests for scripts.checks.check_agentic_toolchain_runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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
        'RUN npm i -g @fission-ai/openspec\n'
        'FROM agentic-base AS agentic-taskmaster\n'
        'RUN npm i -g task-master-ai\n'
        'FROM agentic-base AS agentic-speckitty\n'
        'RUN pip install spec-kitty-cli\n'
        'FROM agentic-base AS agentic-specfact\n'
        'FROM agentic-base AS agentic-gsd\n',
        encoding='utf-8',
    )

    compose = tmp_path / 'tools/agentic/docker-compose.agentic-tools.yml'
    compose.parent.mkdir(parents=True, exist_ok=True)
    compose.write_text(
        'services:\n'
        '  openspec:\n'
        '    image: di-effect-agentic-openspec:local\n'
        '    build:\n'
        '      target: agentic-openspec\n'
        '  taskmaster:\n'
        '    image: di-effect-agentic-taskmaster:local\n'
        '    build:\n'
        '      target: agentic-taskmaster\n'
        '  speckitty:\n'
        '    image: di-effect-agentic-speckitty:local\n'
        '    build:\n'
        '      target: agentic-speckitty\n'
        '  specfact:\n'
        '    image: di-effect-agentic-specfact:local\n'
        '    build:\n'
        '      target: agentic-specfact\n'
        '  gsd:\n'
        '    image: di-effect-agentic-gsd:local\n'
        '    build:\n'
        '      target: agentic-gsd\n',
        encoding='utf-8',
    )

    readme = tmp_path / 'tools/agentic/README.md'
    readme.write_text('# Agentic Toolchain\n', encoding='utf-8')

    env_file = tmp_path / '.config/env/tools/.env.tools.example'
    env_file.parent.mkdir(parents=True, exist_ok=True)
    env_file.write_text(
        'DI_EFFECT_AGENTIC_OPENSPEC_VERSION=1.2.0\n'
        'DI_EFFECT_AGENTIC_TASKMASTER_VERSION=0.43.0\n'
        'DI_EFFECT_AGENTIC_SPEC_KITTY_VERSION=1.0.3\n'
        'DI_EFFECT_SPECFACT_PIP_REF=\n'
        'DI_EFFECT_SPECFACT_REQUIRED=false\n'
        'DI_EFFECT_GSD_PIP_REF=\n'
        'DI_EFFECT_GSD_REQUIRED=false\n',
        encoding='utf-8',
    )

    runtime_doc = tmp_path / 'docs/ssot/planning/02/08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md'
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
        'FROM python:3.12-slim AS agentic-openspec\nRUN npm i -g @fission-ai/openspec\n',
        encoding='utf-8',
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('agentic-taskmaster' in issue for issue in issues)
    assert any('agentic-speckitty' in issue for issue in issues)
    assert any('agentic-gsd' in issue for issue in issues)
    assert any('task-master-ai' in issue for issue in issues)
    assert any('spec-kitty-cli' in issue for issue in issues)


def test_collect_issues_detects_forbidden_coupling_tokens(tmp_path: Path):
    _write_runtime_contract_files(tmp_path)
    dockerfile = tmp_path / 'tools/agentic/Dockerfile'
    dockerfile.write_text(
        (
            'FROM python:3.12-slim AS agentic-openspec\n'
            'FROM agentic-openspec AS agentic-taskmaster\n'
            'FROM agentic-taskmaster AS agentic-speckitty\n'
            'FROM agentic-speckitty AS agentic-specfact\n'
            'FROM agentic-specfact AS agentic-gsd\n'
            'RUN npm i -g @fission-ai/openspec task-master-ai\n'
            'RUN pip install spec-kitty-cli\n'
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
            'environment:\n'
            '  AUTONOMY_REPO_ROOT: /workspace\n'
        ),
        encoding='utf-8',
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('forbidden token' in issue for issue in issues)
