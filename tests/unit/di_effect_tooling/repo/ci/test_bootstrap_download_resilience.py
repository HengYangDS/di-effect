"""Tests for CI bootstrap download resilience contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any

import pytest
import yaml

from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Test Data
# ============================================================================

_HOSTED_GITLAB_CI_SURFACES = (
    Path('.config/ci/templates/hosted/gitlab-ci.yml'),
    Path('.gitlab-ci.yml'),
)
_HOSTED_GITHUB_CI_SURFACES = (
    Path('.config/ci/templates/hosted/github-actions.yml'),
    Path('.github/workflows/ci.yml'),
)
_LOCAL_CI_EMULATOR_SURFACES = (
    Path('.config/ci/emulators/gitlab.yml'),
    Path('.config/ci/emulators/act.yml'),
)
_HOSTED_CI_SURFACES = (
    *_HOSTED_GITLAB_CI_SURFACES,
    *_HOSTED_GITHUB_CI_SURFACES,
)
_CI_BINARY_TOOL_INSTALLER = Path('.config/ci/scripts/install_ci_binary_tool.sh')
_CI_DOWNLOAD_HELPER = Path('.config/ci/scripts/download_file.sh')

# ============================================================================
# Private Helpers
# ============================================================================


def _read_surface(path: Path) -> str:
    return (repo_root() / path).read_text(encoding='utf-8')


def _read_yaml_surface(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(_read_surface(path))
    assert isinstance(payload, dict)
    return payload


def _gitlab_cache_by_prefix(payload: dict[str, Any], prefix: str) -> dict[str, Any]:
    cache = payload.get('cache')
    entries = cache if isinstance(cache, list) else [cache]
    for entry in entries:
        assert isinstance(entry, dict)
        key = entry.get('key')
        if isinstance(key, dict) and key.get('prefix') == prefix:
            return entry
    raise AssertionError(f'GitLab cache with prefix {prefix!r} not found')


# ============================================================================
# Tests
# ============================================================================


def test_ci_binary_tool_installer_owns_release_archive_cache_contract() -> None:
    content = _read_surface(_CI_BINARY_TOOL_INSTALLER)

    assert 'DI_EFFECT_CI_TOOL_CACHE_DIR:-var/cache/ci-tools' in content
    assert 'DI_EFFECT_CI_TOOL_DIR:-var/tools/ci/tools' in content
    assert 'ci_bin_dir="var/tools/ci/bin"' in content
    assert 'sh .config/ci/scripts/download_file.sh "${url}" "${archive_path}"' in content
    assert 'cache_root="${DI_EFFECT_CI_TOOL_CACHE_DIR:-var/cache/ci-tools}"' in content
    assert 'ln -sf "$(pwd)/${binary_path}" "${ci_bin_dir}/${binary_name}"' in content
    assert 'raw | gzip | tar-gz' in content
    assert 'gzip -dc "${archive_path}" >"${binary_path}"' in content
    assert 'tar -xzf "${archive_path}" -C "${extract_dir}" "${archive_member}"' in content


def test_ci_external_download_helper_has_bounded_retry_contract() -> None:
    content = _read_surface(_CI_DOWNLOAD_HELPER)

    assert 'DI_EFFECT_CI_DOWNLOAD_ATTEMPTS' in content
    assert 'DI_EFFECT_CI_DOWNLOAD_CONNECT_TIMEOUT_SECONDS' in content
    assert 'DI_EFFECT_CI_DOWNLOAD_MAX_TIME_SECONDS' in content
    assert 'DI_EFFECT_CI_DOWNLOAD_LOW_SPEED_LIMIT' in content
    assert 'DI_EFFECT_CI_DOWNLOAD_LOW_SPEED_TIME_SECONDS' in content
    assert 'max_time_seconds="${DI_EFFECT_CI_DOWNLOAD_MAX_TIME_SECONDS:-300}"' in content
    assert 'curl -fsSL \\' in content
    assert '-C - \\' in content
    assert '--speed-limit "${low_speed_limit}"' in content
    assert '--speed-time "${low_speed_time_seconds}"' in content
    assert '-o "${tmp}"' in content
    assert 'Resuming partial download (${partial_size} bytes)' in content
    assert 'Server rejected resume; restarting download' in content
    assert '[ -s "${tmp}" ]' in content
    assert 'mv "${tmp}" "${dest}"' in content
    assert 'retrying ${attempt}/${attempts}' in content
    assert 'Download failed after ${attempts} attempt(s)' in content


@pytest.mark.parametrize('surface', _HOSTED_CI_SURFACES)
def test_hosted_ci_release_binary_tools_use_shared_cache_installer(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'sh .config/ci/scripts/install_ci_binary_tool.sh' in content
    assert 'var/tmp/ci/taplo.gz' not in content
    assert 'var/tmp/ci/gitleaks.tar.gz' not in content
    assert 'var/tmp/ci/actionlint.tar.gz' not in content
    assert 'shfmt_v${SHFMT_VERSION}_linux_${shfmt_arch}" "${ci_bin_dir}/shfmt"' not in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_python_bootstrap_selects_local_runner_package_index(
    surface: Path,
) -> None:
    payload = _read_yaml_surface(surface)

    assert (
        payload['variables']['DI_EFFECT_CI_PYTHON_INDEX_URL']
        == 'https://pypi.tuna.tsinghua.edu.cn/simple'
    )


@pytest.mark.parametrize('surface', _LOCAL_CI_EMULATOR_SURFACES)
def test_local_ci_emulators_select_local_runner_package_index(surface: Path) -> None:
    payload = _read_yaml_surface(surface)

    if surface.name == 'gitlab.yml':
        index_url = payload['ci_fast']['variables']['DI_EFFECT_CI_PYTHON_INDEX_URL']
    else:
        index_url = payload['env']['DI_EFFECT_CI_PYTHON_INDEX_URL']

    assert index_url == 'https://pypi.tuna.tsinghua.edu.cn/simple'


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_dependency_cache_includes_ci_tool_archives(surface: Path) -> None:
    payload = _read_yaml_surface(surface)
    cache = _gitlab_cache_by_prefix(payload, 'dependency-cache')

    assert payload['variables']['DI_EFFECT_CI_TOOL_CACHE_DIR'] == 'var/cache/ci-tools'
    assert 'var/cache/ci-tools' in cache['paths']


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_gitleaks_job_uses_shared_binary_bootstrap(surface: Path) -> None:
    payload = _read_yaml_surface(surface)
    job = payload['jobs']['gitleaks']
    steps = job['steps']
    step_runs = '\n'.join(str(step.get('run', '')) for step in steps if isinstance(step, dict))
    step_names = {str(step.get('name', '')) for step in steps if isinstance(step, dict)}

    assert 'Install deps (lock)' not in step_names
    assert 'Setup Python for scheduled full scan' not in step_names
    assert 'Install pre-commit for scheduled full scan' not in step_names
    assert '-r .config/requirements/requirements-dev.lock' not in step_runs
    assert 'python -m pip install --root-user-action=ignore pre-commit' not in step_runs
    assert 'pre-commit run gitleaks' not in step_runs
    assert 'gitleaks_${GITLEAKS_VERSION}_linux_${gitleaks_arch}.tar.gz' in step_runs
    assert 'var/tools/ci/bin/gitleaks detect --source .' in step_runs
