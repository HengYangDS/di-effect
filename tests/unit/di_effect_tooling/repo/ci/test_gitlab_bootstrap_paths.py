"""Tests for GitLab CI command bootstrap path stability."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Test Data
# ============================================================================

_GITLAB_CI_SURFACES = (
    Path('.config/ci/gitlab-ci.yml.template'),
    Path('.gitlab-ci.yml'),
    Path('.config/ci/gitlab-ci.local.yml'),
    Path('.config/ci/gitlab-ci.local.matrix.yml'),
)
_HOSTED_GITLAB_CI_SURFACES = (
    Path('.config/ci/gitlab-ci.yml.template'),
    Path('.gitlab-ci.yml'),
)
_HOSTED_GITHUB_CI_SURFACES = (
    Path('.config/ci/github-actions.yml.template'),
    Path('.github/workflows/ci.yml'),
)
_HOSTED_CI_CHANGED_PATH_FILTER_SURFACES = (
    *_HOSTED_GITLAB_CI_SURFACES,
    *_HOSTED_GITHUB_CI_SURFACES,
)
_STABLE_CI_BIN = 'var/tools/ci/bin'
_VOLATILE_CI_BIN = 'var/tmp/ci/bin'

# ============================================================================
# Private Helpers
# ============================================================================


def _read_surface(path: Path) -> str:
    return (repo_root() / path).read_text(encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize('surface', _GITLAB_CI_SURFACES)
def test_gitlab_ci_command_bootstrap_uses_stable_tool_bin(surface: Path) -> None:
    content = _read_surface(surface)

    assert _VOLATILE_CI_BIN not in content
    assert f'ci_bin_dir="{_STABLE_CI_BIN}"' in content
    assert 'ln -sf "$(pwd)/di-effect" "${ci_bin_dir}/di-effect"' in content
    assert 'export PATH="$(pwd)/${ci_bin_dir}:${PATH}"' in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_direct_helpers_use_stable_tool_bin(surface: Path) -> None:
    content = _read_surface(surface)

    assert f'{_STABLE_CI_BIN}/gitleaks detect --source .' in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_repairs_local_linked_worktree_git_metadata(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'Repairing linked-worktree git metadata for local GitLab CI emulation.' in content
    assert 'git init -q' in content
    assert 'git commit -q -m "local gitlab-ci baseline"' in content
    assert 'export CI_COMMIT_SHA=HEAD' in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_initializes_declared_policy_cache_files(surface: Path) -> None:
    content = _read_surface(surface)

    assert '- var/cache/cli_commands.json' in content
    assert '> var/cache/cli_commands.json' in content
    assert 'cli_scripts.json' not in content


@pytest.mark.parametrize('surface', _GITLAB_CI_SURFACES)
def test_gitlab_ci_initializes_cache_dirs_before_pip_bootstrap(surface: Path) -> None:
    content = _read_surface(surface)

    if 'python -m pip install --upgrade' not in content or 'PIP_CACHE_DIR' not in content:
        return
    assert 'PIP_NO_PYTHON_VERSION_WARNING' not in content
    assert 'mkdir -p "${PIP_CACHE_DIR}" "${UV_CACHE_DIR}" var/cache' in content
    assert 'chown -R "$(id -u):$(id -g)" "${PIP_CACHE_DIR}" "${UV_CACHE_DIR}" var/cache' in content
    assert content.index('mkdir -p "${PIP_CACHE_DIR}" "${UV_CACHE_DIR}" var/cache') < content.index(
        'python -m pip install --upgrade'
    )
    assert content.index('chown -R "$(id -u):$(id -g)"') < content.index(
        'python -m pip install --upgrade'
    )


@pytest.mark.parametrize('surface', _GITLAB_CI_SURFACES[:-1])
def test_gitlab_ci_disables_uv_hardlink_fallback_warning(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'UV_LINK_MODE: "copy"' in content


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_github_ci_does_not_export_deprecated_pip_python_warning_flag(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'PIP_NO_PYTHON_VERSION_WARNING' not in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_materializes_frontloaded_local_governance_facts(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'DI_EFFECT_GITLAB_LOCAL_GOVERNANCE_FACTS_JSON' in content
    assert 'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST' in content
    assert 'DI_EFFECT_CHANGED_SCOPE_AUTHORITY' in content
    assert 'governance_facts' in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_fail_closed_docs_check_keeps_linkcheck_on_schedule_only(
    surface: Path,
) -> None:
    content = _read_surface(surface)

    assert 'running full docs check fail-closed' in content
    assert 'di-effect docs check run --skip-docs-linkcheck' in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_docs_use_frontloaded_governance_facts_scope(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'di-effect repo changed-scope paths --match-regex' in content
    assert (
        'Unable to load frontloaded changed docs scope; running full docs check fail-closed.'
        in (content)
    )


@pytest.mark.parametrize('surface', _HOSTED_CI_CHANGED_PATH_FILTER_SURFACES)
def test_hosted_ci_changed_path_filters_do_not_swallow_git_failures(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'git diff --name-only --diff-filter=ACMRT "${base}" "${head}" | grep' not in content
    assert (
        'git diff-tree --root --no-commit-id --name-only --diff-filter=ACMRT -r "${head}" | grep'
        not in content
    )
    assert 'fail-closed' in content
