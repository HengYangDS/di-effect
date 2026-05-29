"""Tests for local GitHub Actions emulator workflows."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Test Data
# ============================================================================

_LOCKED_DEV_REQUIREMENTS_INSTALL = (
    'sh .config/ci/scripts/install_python_dependencies.sh requirements '
    '.config/requirements/requirements-dev.lock'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _first_di_effect_run_index(text: str) -> int:
    return min(
        index
        for marker in ('run: di-effect ', '\n          di-effect ', '\n        di-effect ')
        for index in [text.find(marker)]
        if index >= 0
    )


# ============================================================================
# Tests
# ============================================================================


def test_local_act_workflows_bootstrap_repo_command_plane_before_di_effect() -> None:
    for rel_path in (
        Path('.config/ci/emulators/act.yml'),
        Path('.config/ci/emulators/act.matrix.yml'),
    ):
        text = read_text(repo_root() / rel_path, encoding='utf-8')

        bootstrap_index = text.index('- name: Bootstrap repo command plane')
        first_command_index = _first_di_effect_run_index(text)

        assert bootstrap_index < first_command_index
        assert 'echo "${GITHUB_WORKSPACE}" >> "${GITHUB_PATH}"' in text
        assert 'echo "DI_EFFECT_PYTHON=python" >> "${GITHUB_ENV}"' in text
        assert 'echo "DI_EFFECT_ALLOW_EXTERNAL_PYTHON=1" >> "${GITHUB_ENV}"' in text


def test_fast_local_act_workflow_installs_locked_deps_before_di_effect() -> None:
    text = read_text(repo_root() / '.config/ci/emulators/act.yml', encoding='utf-8')

    install_index = text.index(_LOCKED_DEV_REQUIREMENTS_INSTALL)
    first_command_index = _first_di_effect_run_index(text)

    assert install_index < first_command_index


def test_fast_local_act_workflow_prepares_mcp_evidence_before_policy() -> None:
    text = read_text(repo_root() / '.config/ci/emulators/act.yml', encoding='utf-8')

    install_index = text.index(_LOCKED_DEV_REQUIREMENTS_INSTALL)
    prepare_index = text.index('- name: Prepare local MCP evidence')
    pipeline_index = text.index('run: di-effect ci pipeline --mode fast')

    assert install_index < prepare_index < pipeline_index
    assert 'DI_EFFECT_ACT_LOCAL_REQUIRED_MCP_SERVICES' in text
    assert 'di-effect workspace mcp sync-local-clients --ensure-venv' in text
    assert (
        'di-effect workspace mcp smoke --mcp-config .ai/mcp/mcp.json --ensure-venv '
        '--servers "${DI_EFFECT_ACT_LOCAL_REQUIRED_MCP_SERVICES}"' in text
    )


def test_local_act_workflows_bind_host_materialized_governance_facts() -> None:
    for rel_path in (
        Path('.config/ci/emulators/act.yml'),
        Path('.config/ci/emulators/act.matrix.yml'),
    ):
        text = read_text(repo_root() / rel_path, encoding='utf-8')

        bind_index = text.index('- name: Bind local governance facts')
        first_command_index = _first_di_effect_run_index(text)

        assert bind_index < first_command_index
        assert 'DI_EFFECT_ACT_LOCAL_GOVERNANCE_FACTS_JSON' in text
        assert 'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST=${governance_manifest}' in text
        assert (
            'DI_EFFECT_CHANGED_SCOPE_AUTHORITY=${DI_EFFECT_CHANGED_SCOPE_AUTHORITY:-governance_facts}'
            in text
        )


def test_local_act_workflows_recreate_git_worktree_for_repo_gates() -> None:
    for rel_path in (
        Path('.config/ci/emulators/act.yml'),
        Path('.config/ci/emulators/act.matrix.yml'),
    ):
        text = read_text(repo_root() / rel_path, encoding='utf-8')

        git_index = text.index('- name: Ensure local git worktree')
        first_command_index = _first_di_effect_run_index(text)

        assert git_index < first_command_index
        assert 'git rev-parse --is-inside-work-tree' in text
        assert 'git commit -q -m "local act baseline"' in text


def test_local_act_workflows_do_not_use_setup_python_cache() -> None:
    for rel_path in (
        Path('.config/ci/emulators/act.yml'),
        Path('.config/ci/emulators/act.matrix.yml'),
    ):
        text = read_text(repo_root() / rel_path, encoding='utf-8')

        assert 'cache: pip' not in text


def test_local_act_workflows_enable_cli_debug_for_failure_diagnostics() -> None:
    for rel_path in (
        Path('.config/ci/emulators/act.yml'),
        Path('.config/ci/emulators/act.matrix.yml'),
    ):
        text = read_text(repo_root() / rel_path, encoding='utf-8')

        assert 'DI_EFFECT_CLI_DEBUG: "1"' in text


def test_local_act_python_matrix_uses_python312_epoch_requirements() -> None:
    text = read_text(repo_root() / '.config/ci/emulators/act.matrix.yml', encoding='utf-8')

    assert 'compat_constraints=""' not in text
    assert 'requirements-gitlab-python-compat-aarch64.txt' not in text
    assert (
        'sh .config/ci/scripts/install_python_dependencies.sh requirements '
        '.config/requirements/requirements-dev.txt'
    ) in text
