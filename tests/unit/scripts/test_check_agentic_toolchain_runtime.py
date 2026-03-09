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
    dockerfile = tmp_path / 'tools/autonomy/Dockerfile'
    dockerfile.parent.mkdir(parents=True, exist_ok=True)
    dockerfile.write_text(
        'RUN npm i -g @fission-ai/openspec task-master-ai\n'
        'RUN pip install spec-kitty-cli\n',
        encoding='utf-8',
    )

    compose = tmp_path / 'tools/agentic/docker-compose.agentic-tools.yml'
    compose.parent.mkdir(parents=True, exist_ok=True)
    compose.write_text(
        'services:\n'
        '  openspec:\n'
        '    image: x\n'
        '  taskmaster:\n'
        '    image: x\n'
        '  speckitty:\n'
        '    image: x\n'
        '  specfact:\n'
        '    image: x\n',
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
        'DI_EFFECT_SPECFACT_REQUIRED=false\n',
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
    dockerfile = tmp_path / 'tools/autonomy/Dockerfile'
    dockerfile.write_text('RUN npm i -g @fission-ai/openspec\n', encoding='utf-8')
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('task-master-ai' in issue for issue in issues)
    assert any('spec-kitty-cli' in issue for issue in issues)
