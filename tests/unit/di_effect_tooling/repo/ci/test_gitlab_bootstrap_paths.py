"""Tests for GitLab CI command bootstrap path stability."""

# ============================================================================
# Imports
# ============================================================================

import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Test Data
# ============================================================================

_GITLAB_CI_SURFACES = (
    Path('.config/ci/templates/hosted/gitlab-ci.yml'),
    Path('.gitlab-ci.yml'),
    Path('.config/ci/emulators/gitlab.yml'),
    Path('.config/ci/emulators/gitlab.matrix.yml'),
)
_HOSTED_GITLAB_CI_SURFACES = (
    Path('.config/ci/templates/hosted/gitlab-ci.yml'),
    Path('.gitlab-ci.yml'),
)
_LOCAL_GITLAB_CI_SURFACES = (
    Path('.config/ci/emulators/gitlab.yml'),
    Path('.config/ci/emulators/gitlab.matrix.yml'),
)
_GITLAB_PYTHON_PORTABILITY_MATRIX_SURFACES = (
    Path('.config/ci/templates/hosted/gitlab-ci.yml'),
    Path('.gitlab-ci.yml'),
    Path('.config/ci/emulators/gitlab.matrix.yml'),
)
_GITLAB_PYTHON_PORTABILITY_MATRIX_JOBS = [
    (Path('.config/ci/templates/hosted/gitlab-ci.yml'), 'python-portability'),
    (Path('.gitlab-ci.yml'), 'python-portability'),
    (Path('.config/ci/emulators/gitlab.matrix.yml'), 'python_portability_matrix'),
]
_HOSTED_GITHUB_CI_SURFACES = (
    Path('.config/ci/templates/hosted/github-actions.yml'),
    Path('.github/workflows/ci.yml'),
)
_LOCAL_GITHUB_MATRIX_SURFACES = (Path('.config/ci/emulators/act.matrix.yml'),)
_GITHUB_PYTHON_PORTABILITY_MATRIX_SURFACES = [
    *_HOSTED_GITHUB_CI_SURFACES,
    *_LOCAL_GITHUB_MATRIX_SURFACES,
]
_CI_EXTERNAL_DOWNLOAD_SURFACES = (
    *_HOSTED_GITLAB_CI_SURFACES,
    *_HOSTED_GITHUB_CI_SURFACES,
    Path('.config/ci/emulators/gitlab.yml'),
    Path('.config/ci/emulators/act.yml'),
)
_CI_DOWNLOAD_HELPER = Path('.config/ci/scripts/download_file.sh')
_CI_NODESOURCE_INSTALLER = Path('.config/ci/scripts/install_node_from_nodesource.sh')
_CI_PYTHON_INSTALLER = Path('.config/ci/scripts/install_python_dependencies.sh')
_CI_SHELLCHECK_INSTALLER = Path('.config/ci/scripts/install_shellcheck.sh')
_CI_MERMAID_BROWSER_INSTALLER = Path('.config/ci/scripts/install_mermaid_browser.sh')
_PRE_COMMIT_SURFACES = (
    Path('.pre-commit-config.yaml'),
    Path('.pre-commit-fast.yaml'),
)
_HOSTED_CI_SURFACES = (
    *_HOSTED_GITLAB_CI_SURFACES,
    *_HOSTED_GITHUB_CI_SURFACES,
)
_HOSTED_CI_CHANGED_PATH_FILTER_SURFACES = (
    *_HOSTED_GITLAB_CI_SURFACES,
    *_HOSTED_GITHUB_CI_SURFACES,
)
_HOSTED_POLICY_CACHE_ROOTS = (
    'var/cache/docs',
    'var/cache/quality',
    'var/cache/repo',
)
_HOSTED_POLICY_CACHE_FILES = (
    'var/cache/artifact_path_markers.json',
    'var/cache/bom.json',
    'var/cache/cli_config.json',
    'var/cache/cli_completions.json',
    'var/cache/cli_framework.json',
    'var/cache/cli_plugins.json',
    'var/cache/cli_smoke.json',
    'var/cache/cli_commands.json',
    'var/cache/cli_docstrings.json',
    'var/cache/cli_inventory.json',
    'var/cache/markdownlint.json',
    'var/cache/module_layout.json',
    'var/cache/plugin_manifest_schema.json',
    'var/cache/strict_audits.json',
)
_HOSTED_POLICY_CACHE_FILE_VERSIONS = {
    'var/cache/artifact_path_markers.json': 1,
    'var/cache/bom.json': 1,
    'var/cache/cli_config.json': 1,
    'var/cache/cli_completions.json': 1,
    'var/cache/cli_framework.json': 1,
    'var/cache/cli_plugins.json': 1,
    'var/cache/cli_smoke.json': 2,
    'var/cache/cli_commands.json': 1,
    'var/cache/cli_docstrings.json': 1,
    'var/cache/cli_inventory.json': 1,
    'var/cache/markdownlint.json': 1,
    'var/cache/module_layout.json': 2,
    'var/cache/plugin_manifest_schema.json': 1,
    'var/cache/strict_audits.json': 1,
}
_HOSTED_POLICY_CACHE_SURFACE_SCRIPT = Path('.config/ci/scripts/ensure_policy_cache_surfaces.sh')
_HOSTED_POLICY_CACHE_FORBIDDEN_PATHS = (
    'var/cache',
    'var/cache/grimp',
    'var/cache/hypothesis',
    'var/cache/import-linter',
    'var/cache/mypy',
    'var/cache/policy/scoped_targets',
    'var/cache/pycache',
    'var/cache/pytest_cache',
    'var/cache/ruff',
)
_GITLAB_POLICY_RESULT_CACHE_PREFIX = 'policy-result-cache-${CI_COMMIT_REF_SLUG}'
_GITLAB_POLICY_CACHE_RESOURCE_GROUP = 'policy-cache-${CI_COMMIT_REF_SLUG}'
_HOSTED_POLICY_DUPLICATE_GOVERNANCE_GATES = (
    'Python public/private governance gates',
    'DI_EFFECT_MODULE_LAYOUT_FULL=1 di-effect repo check layout module-layout --no-cache',
    'di-effect repo check layout governed-python',
    'di-effect repo check layout python-blank-lines',
    'di-effect repo check governance public-api-registry',
    'di-effect repo check boundaries private-symbol-access',
    'di-effect repo check governance public-private-alias-boundary',
    'di-effect repo check boundaries execution',
    'di-effect repo check governance exception-budget --base',
)
_HOSTED_GITLAB_PATH_AWARE_JOBS = (
    'docs',
    'architecture',
    'python-portability',
    'tests-pydantic',
    'tests',
)
_STABLE_CI_BIN = 'var/tools/ci/bin'
_VOLATILE_CI_BIN = 'var/tmp/ci/bin'
_CI_ROOT_ALLOWED_FILES = {
    'README.md',
}
_CI_ROOT_REQUIRED_DIRS = {
    'emulators',
    'policies',
    'scripts',
    'templates',
}

# ============================================================================
# Private Helpers
# ============================================================================


def _read_surface(path: Path) -> str:
    return (repo_root() / path).read_text(encoding='utf-8')


def _read_yaml_surface(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(_read_surface(path))
    assert isinstance(payload, dict)
    return payload


def _python_policy_versions() -> list[str]:
    payload = tomllib.loads(_read_surface(Path('pyproject.toml')))
    policy = payload['tool']['di_effect']['python']
    min_major, min_minor = _parse_major_minor(policy['min'])
    max_major, max_minor = _parse_major_minor(policy['max'])
    assert min_major == max_major
    return [f'{min_major}.{minor}' for minor in range(min_minor, max_minor + 1)]


def _parse_major_minor(value: str) -> tuple[int, int]:
    major, minor = value.split('.', 1)
    return int(major), int(minor)


def _read_policy_cache_surface_script() -> str:
    return _read_surface(_HOSTED_POLICY_CACHE_SURFACE_SCRIPT)


def _gitlab_cache_entries(
    payload: dict[str, Any], *, job: str | None = None
) -> list[dict[str, Any]]:
    cache = payload[job]['cache'] if job else payload.get('cache')
    entries = cache if isinstance(cache, list) else [cache]
    assert all(isinstance(entry, dict) for entry in entries)
    return entries


def _gitlab_cache_by_prefix(
    payload: dict[str, Any],
    prefix: str,
    *,
    job: str | None = None,
) -> dict[str, Any]:
    for entry in _gitlab_cache_entries(payload, job=job):
        key = entry.get('key')
        if isinstance(key, dict) and key.get('prefix') == prefix:
            return entry
    raise AssertionError(f'GitLab cache with prefix {prefix!r} not found')


def _joined_script_lines(value: object) -> str:
    if isinstance(value, list):
        return '\n'.join(str(item) for item in value)
    return str(value)


def _hosted_policy_cache_paths(surface: Path) -> tuple[str, ...]:
    payload = _read_yaml_surface(surface)
    if surface in _HOSTED_GITLAB_CI_SURFACES:
        cache = _gitlab_cache_by_prefix(payload, _GITLAB_POLICY_RESULT_CACHE_PREFIX)
        paths = cache.get('paths')
        assert isinstance(paths, list)
        return tuple(str(path) for path in paths)
    policy = payload.get('jobs', {}).get('policy')
    assert isinstance(policy, dict)
    steps = policy.get('steps')
    assert isinstance(steps, list)
    for step in steps:
        if isinstance(step, dict) and step.get('name') == 'Restore policy caches':
            step_with = step.get('with')
            assert isinstance(step_with, dict)
            raw_path = step_with.get('path')
            assert isinstance(raw_path, str)
            return tuple(line.strip() for line in raw_path.splitlines() if line.strip())
    raise AssertionError(f'Restore policy caches step not found in {surface}')


# ============================================================================
# Tests
# ============================================================================


def test_ci_config_root_is_split_by_artifact_role() -> None:
    ci_root = repo_root() / '.config/ci'
    root_files = {path.name for path in ci_root.iterdir() if path.is_file()}
    root_dirs = {path.name for path in ci_root.iterdir() if path.is_dir()}

    assert root_files == _CI_ROOT_ALLOWED_FILES
    assert root_dirs >= _CI_ROOT_REQUIRED_DIRS
    assert (ci_root / 'templates/hosted/github-actions.yml').is_file()
    assert (ci_root / 'templates/hosted/gitlab-ci.yml').is_file()
    assert (ci_root / 'emulators/act.yml').is_file()
    assert (ci_root / 'emulators/gitlab.yml').is_file()
    assert (ci_root / 'policies/cross-platform-portability.toml').is_file()
    assert (ci_root / 'scripts/install_python_dependencies.sh').is_file()
    assert (ci_root / 'scripts/install_system_packages.sh').is_file()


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
def test_hosted_gitlab_full_repo_gitleaks_scan_is_scheduled(surface: Path) -> None:
    content = _read_surface(surface)

    assert '[ "${CI_PIPELINE_SOURCE:-}" = "schedule" ]' in content
    assert 'scheduled full-repo gitleaks binary scan follows' in content
    assert 'commit-range scan follows' in content
    assert f'{_STABLE_CI_BIN}/gitleaks detect --source . --config .gitleaks.toml' in content
    assert 'pre-commit run gitleaks' not in content


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_full_repo_gitleaks_scan_is_scheduled(surface: Path) -> None:
    content = _read_surface(surface)

    assert '[ "${GITHUB_EVENT_NAME:-}" = "schedule" ]' in content
    assert 'scheduled full-repo gitleaks binary scan follows' in content
    assert 'commit-range scan follows' in content
    assert '.bin/gitleaks detect --source . --config .gitleaks.toml' in content
    assert 'pre-commit run gitleaks' not in content


def test_ci_external_download_helper_has_bounded_retry_contract() -> None:
    content = _read_surface(_CI_DOWNLOAD_HELPER)

    assert 'DI_EFFECT_CI_DOWNLOAD_ATTEMPTS' in content
    assert 'DI_EFFECT_CI_DOWNLOAD_CONNECT_TIMEOUT_SECONDS' in content
    assert 'DI_EFFECT_CI_DOWNLOAD_MAX_TIME_SECONDS' in content
    assert 'curl -fsSL \\' in content
    assert '-o "${tmp}"' in content
    assert '[ -s "${tmp}" ]' in content
    assert 'mv "${tmp}" "${dest}"' in content
    assert 'retrying ${attempt}/${attempts}' in content
    assert 'Download failed after ${attempts} attempt(s)' in content


def test_ci_nodesource_bootstrap_uses_download_helper_not_streaming_pipe() -> None:
    content = _read_surface(_CI_NODESOURCE_INSTALLER)

    assert 'DI_EFFECT_CI_NODE_CACHE_DIR:-var/cache/node' in content
    assert 'install_missing_system_packages()' in content
    assert 'Official Node binary cache bootstrap requires a Linux container runner.' in content
    assert 'https://nodejs.org/dist/${node_dist_path}/SHASUMS256.txt' in content
    assert 'verify_node_archive' in content
    assert 'sha256sum -c -' in content
    assert 'tar -xzf "${archive_path}"' in content
    assert 'ln -sf "$(pwd)/${node_prefix}/bin/${tool}" "${ci_bin_dir}/${tool}"' in content
    assert 'sh .config/ci/scripts/download_file.sh \\' in content
    assert 'nodesource-repo.gpg.key' in content
    assert 'gpg --batch --yes --dearmor' in content
    assert 'install_missing_system_packages ca-certificates curl' in content
    assert 'install_missing_system_packages ca-certificates curl gnupg' in content
    assert 'sh .config/ci/scripts/install_system_packages.sh nodejs' in content
    assert 'apt-get update' not in content
    assert 'apt-get install' not in content
    assert 'curl -fsSL' not in content
    assert '| gpg --dearmor' not in content


@pytest.mark.parametrize('surface', _GITLAB_CI_SURFACES)
def test_gitlab_ci_package_bootstrap_uses_shared_system_package_installer(
    surface: Path,
) -> None:
    content = _read_surface(surface)

    assert 'sh .config/ci/scripts/install_system_packages.sh ${missing_packages}' in content
    assert 'apt-get update' not in content
    assert 'apt-get install -y --no-install-recommends ${missing_packages}' not in content


def test_ci_shellcheck_bootstrap_prefers_cached_official_binary() -> None:
    content = _read_surface(_CI_SHELLCHECK_INSTALLER)

    assert 'SHELLCHECK_VERSION:-0.11.0' in content
    assert 'DI_EFFECT_CI_SHELLCHECK_CACHE_DIR:-var/cache/shellcheck' in content
    assert 'install_shellcheck_binary()' in content
    assert 'shellcheck-v${shellcheck_version}.linux.${shellcheck_arch}.tar.xz' in content
    assert 'github.com/koalaman/shellcheck/releases/download/v${shellcheck_version}' in content
    assert 'sh .config/ci/scripts/download_file.sh \\' in content
    assert 'ln -sf "$(pwd)/${shellcheck_path}" "${ci_bin_dir}/shellcheck"' in content
    assert 'di_effect_ci_package_retry' in content
    assert 'di_effect_ci_package_retry di_effect_ci_apt_get update' in content
    assert (
        'di_effect_ci_package_retry di_effect_ci_apt_get install '
        '-y --no-install-recommends shellcheck'
    ) in content
    assert 'apk add --no-cache shellcheck' in content
    assert 'ShellCheck is required but no supported package manager was found.' in content
    assert 'shellcheck --version' in content
    assert 'shellcheck-py' not in content
    assert 'curl -fsSL' not in content


@pytest.mark.parametrize('surface', _PRE_COMMIT_SURFACES)
def test_pre_commit_shellcheck_uses_ci_installed_system_binary(surface: Path) -> None:
    content = _read_surface(surface)
    payload = _read_yaml_surface(surface)
    local_repo = next(repo for repo in payload['repos'] if repo['repo'] == 'local')
    shellcheck_hook = next(hook for hook in local_repo['hooks'] if hook['id'] == 'shellcheck')

    assert 'shellcheck-py' not in content
    assert shellcheck_hook['entry'] == 'shellcheck'
    assert shellcheck_hook['language'] == 'system'
    assert shellcheck_hook['args'] == ['--severity=style']


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_precommit_installs_shellcheck_before_hooks(surface: Path) -> None:
    payload = _read_yaml_surface(surface)
    script = _joined_script_lines(payload['precommit']['script'])

    assert 'sh .config/ci/scripts/install_shellcheck.sh' in script
    assert script.index('sh .config/ci/scripts/install_shellcheck.sh') < script.index(
        'di-effect repo pre-commit run'
    )


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_precommit_installs_shellcheck_before_hooks(surface: Path) -> None:
    payload = _read_yaml_surface(surface)
    steps = payload['jobs']['precommit']['steps']
    step_names = [step.get('name') for step in steps if isinstance(step, dict)]
    step_runs = [
        step.get('run', '')
        for step in steps
        if isinstance(step, dict) and isinstance(step.get('run'), str)
    ]

    assert step_names.index('Install ShellCheck') < step_names.index('Run scoped pre-commit')
    assert any('sh .config/ci/scripts/install_shellcheck.sh' in run for run in step_runs)


@pytest.mark.parametrize('surface', _CI_EXTERNAL_DOWNLOAD_SURFACES)
def test_ci_external_downloads_use_repo_retry_helper(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'curl -fsSL' not in content
    assert '| gpg --dearmor' not in content
    assert '| tar -xz' not in content
    assert '| gzip -dc' not in content
    assert (
        'sh .config/ci/scripts/download_file.sh' in content
        or 'sh .config/ci/scripts/install_node_from_nodesource.sh' in content
    )


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_gitleaks_job_uses_thin_bootstrap(surface: Path) -> None:
    payload = _read_yaml_surface(surface)
    job = payload['gitleaks']
    script = _joined_script_lines(job['script'])

    assert job['before_script'] == []
    assert job['after_script'] == []
    assert job['cache'] == []
    assert job['image'] == 'alpine:3.20'
    assert job['variables']['DI_EFFECT_CI_EXTRA_PACKAGES'] == 'curl'
    assert 'uv pip install --system -r .config/requirements/requirements-dev.lock' not in script
    assert 'di_effect_ci_pip_install --upgrade pip uv' not in script
    assert 'python -m pip install --root-user-action=ignore pre-commit' not in script
    assert 'pre-commit run gitleaks' not in script
    assert 'gitleaks_${GITLEAKS_VERSION}_linux_${gitleaks_arch}.tar.gz' in script


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_gitleaks_job_uses_thin_bootstrap(surface: Path) -> None:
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


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_repairs_local_linked_worktree_git_metadata(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'Repairing linked-worktree git metadata for local GitLab CI emulation.' in content
    assert 'git init -q' in content
    assert 'git commit -q -m "local gitlab-ci baseline"' in content
    assert 'export CI_COMMIT_SHA=HEAD' in content


@pytest.mark.parametrize('surface', _LOCAL_GITLAB_CI_SURFACES)
def test_local_gitlab_emulator_repairs_container_git_metadata(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then' in content
    assert 'rm -f .git' in content
    assert 'git init -q' in content
    assert 'git commit -q -m "local gitlab-ci baseline"' in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_initializes_declared_policy_cache_files(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'sh .config/ci/scripts/ensure_policy_cache_surfaces.sh' in content


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_initializes_declared_policy_cache_files(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'name: Initialize policy cache surfaces' in content
    assert 'run: DI_EFFECT_POLICY_CACHE_SURFACE_LABEL=after-restore sh ' in content


def test_hosted_policy_cache_surface_script_initializes_declared_files() -> None:
    content = _read_policy_cache_surface_script()
    normalized_content = content.replace(': > ', ': >')

    assert 'mkdir -p \\' in content
    assert 'DI_EFFECT_POLICY_CACHE_SURFACE_DIAGNOSTICS' in content
    assert 'Policy cache surface summary' in content
    assert 'entry_digest=' in content
    assert 'Policy cache fingerprint summary' in content
    assert 'key=agent-directives' in content
    assert 'node_cache_dir="${DI_EFFECT_CI_NODE_CACHE_DIR:-var/cache/node}"' in content
    assert (
        'shellcheck_cache_dir="${DI_EFFECT_CI_SHELLCHECK_CACHE_DIR:-var/cache/shellcheck}"'
        in content
    )
    assert 'apt_cache_dir="${DI_EFFECT_CI_APT_CACHE_DIR:-var/cache/apt}"' in content
    assert ': >"${node_cache_dir}/gitlab-cache.keep"' in content
    assert ': >"${shellcheck_cache_dir}/gitlab-cache.keep"' in content
    assert ': >"${apt_cache_dir}/gitlab-cache.keep"' in content
    for cache_root in _HOSTED_POLICY_CACHE_ROOTS:
        assert f': >{cache_root}/hosted-policy-cache.keep' in normalized_content
    for cache_file, cache_version in _HOSTED_POLICY_CACHE_FILE_VERSIONS.items():
        assert f'init_fingerprint_cache {cache_file} {cache_version}' in content
    assert 'cli_scripts.json' not in content


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_finalizes_policy_cache_surfaces_before_save(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'name: Finalize policy artifacts' in content
    assert content.count('sh .config/ci/scripts/ensure_policy_cache_surfaces.sh') >= 2


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_uploads_mcp_smoke_logs(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'var/tools/mcp/smoke/placeholder.txt' in content
    assert 'name: Upload MCP smoke logs' in content
    assert 'path: var/tools/mcp/smoke' in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_finalizes_policy_cache_surfaces_before_save(surface: Path) -> None:
    content = _read_surface(surface)

    assert content.count('sh .config/ci/scripts/ensure_policy_cache_surfaces.sh') >= 5


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_fast_policy_uses_cached_profile(surface: Path) -> None:
    content = _read_surface(surface)

    assert (
        'di-effect policy run --mode "${policy_mode}" --profile fast-cached '
        '--base "${base}" --head "${head}"'
    ) in content
    assert 'di-effect policy run --mode "${policy_mode}" --profile fast-cached' in content
    for duplicate_gate in _HOSTED_POLICY_DUPLICATE_GOVERNANCE_GATES:
        assert duplicate_gate not in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_mermaid_browser_bootstrap_is_diff_aware(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'sh .config/ci/scripts/install_mermaid_browser.sh' in content
    assert 'apt-get install -y --no-install-recommends chromium' not in content


def test_hosted_gitlab_mermaid_browser_installer_is_diff_aware() -> None:
    content = _read_surface(_CI_MERMAID_BROWSER_INSTALLER)

    assert 'install_mermaid_browser="0"' in content
    assert (
        'Skipping Mermaid browser bootstrap: Mermaid render is not selected for this diff.'
        in content
    )
    assert "grep -E '\\.(md|markdown)$'" in content
    assert '(```|~~~)[[:space:]]*mermaid' in content
    assert 'installing Mermaid browser fail-closed' in content
    assert 'git fetch --no-tags --depth=64 origin "${CI_COMMIT_REF_NAME}"' in content
    assert r'^(\.config/ci/|' not in content


def test_hosted_gitlab_mermaid_browser_installer_prefers_headless_shell() -> None:
    content = _read_surface(_CI_MERMAID_BROWSER_INSTALLER)

    assert 'DI_EFFECT_MERMAID_BROWSER_APT_PACKAGES:-chromium-headless-shell chromium' in content
    assert 'for candidate in chromium-headless-shell chromium chromium-browser' in content
    assert 'di_effect_ci_package_retry di_effect_ci_apt_get install' in content


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_fast_policy_uses_cached_profile(surface: Path) -> None:
    content = _read_surface(surface)

    assert (
        'di-effect policy run --mode "${mode}" --profile fast-cached '
        '--base "${base}" --head "${head}"'
    ) in content
    assert 'di-effect policy run --mode "${mode}" --profile fast-cached' in content
    for duplicate_gate in _HOSTED_POLICY_DUPLICATE_GOVERNANCE_GATES:
        assert duplicate_gate not in content


@pytest.mark.parametrize('surface', _HOSTED_CI_SURFACES)
def test_hosted_ci_persists_lightweight_policy_cache_surfaces(surface: Path) -> None:
    cache_paths = _hosted_policy_cache_paths(surface)

    for cache_path in (*_HOSTED_POLICY_CACHE_ROOTS, *_HOSTED_POLICY_CACHE_FILES):
        assert cache_path in cache_paths
    for cache_path in _HOSTED_POLICY_CACHE_FORBIDDEN_PATHS:
        assert cache_path not in cache_paths


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_policy_cache_has_single_writer_per_ref(surface: Path) -> None:
    payload = _read_yaml_surface(surface)

    default_cache = _gitlab_cache_by_prefix(payload, _GITLAB_POLICY_RESULT_CACHE_PREFIX)
    policy_cache = _gitlab_cache_by_prefix(
        payload,
        _GITLAB_POLICY_RESULT_CACHE_PREFIX,
        job='policy',
    )

    assert default_cache['policy'] == 'pull'
    assert policy_cache['policy'] == 'pull-push'
    assert policy_cache['key'] == default_cache['key']
    assert policy_cache['paths'] == default_cache['paths']
    assert payload['policy']['resource_group'] == _GITLAB_POLICY_CACHE_RESOURCE_GROUP


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_dependency_cache_is_separate_from_policy_results(
    surface: Path,
) -> None:
    payload = _read_yaml_surface(surface)

    default_dependency_cache = _gitlab_cache_by_prefix(payload, 'dependency-cache')
    default_policy_cache = _gitlab_cache_by_prefix(payload, _GITLAB_POLICY_RESULT_CACHE_PREFIX)
    policy_dependency_cache = _gitlab_cache_by_prefix(payload, 'dependency-cache', job='policy')

    dependency_paths = set(default_dependency_cache['paths'])
    policy_paths = set(default_policy_cache['paths'])

    assert default_dependency_cache['policy'] == 'pull-push'
    assert policy_dependency_cache['policy'] == 'pull-push'
    assert dependency_paths == {
        'var/cache/pip',
        'var/cache/uv',
        'var/cache/node',
        'var/cache/shellcheck',
        'var/cache/apt',
    }
    assert 'var/cache/pip' not in policy_paths
    assert 'var/cache/uv' not in policy_paths
    assert not dependency_paths & policy_paths


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_policy_cache_diagnostics_are_enabled(surface: Path) -> None:
    payload = _read_yaml_surface(surface)

    variables = payload['policy']['variables']

    assert variables['DI_EFFECT_POLICY_CACHE_DIAGNOSTICS'] == '1'
    assert variables['DI_EFFECT_POLICY_CACHE_SURFACE_DIAGNOSTICS'] == '1'


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_policy_cache_diagnostics_are_enabled(surface: Path) -> None:
    payload = _read_yaml_surface(surface)

    variables = payload['jobs']['policy']['env']

    assert variables['DI_EFFECT_POLICY_CACHE_DIAGNOSTICS'] == '1'
    assert variables['DI_EFFECT_POLICY_CACHE_SURFACE_DIAGNOSTICS'] == '1'


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_reports_policy_cache_surfaces_before_policy(surface: Path) -> None:
    content = _read_surface(surface)

    summary = (
        'DI_EFFECT_POLICY_CACHE_SURFACE_LABEL=before-policy '
        'sh .config/ci/scripts/ensure_policy_cache_surfaces.sh'
    )

    assert summary in content
    assert content.index(summary) < content.index('di-effect policy run')


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_reports_policy_cache_surfaces_before_policy(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'name: Summarize policy cache surfaces' in content
    assert (
        'DI_EFFECT_POLICY_CACHE_SURFACE_LABEL=before-policy '
        'sh .config/ci/scripts/ensure_policy_cache_surfaces.sh'
    ) in content
    assert content.index('name: Summarize policy cache surfaces') < content.index(
        'name: Policy gates'
    )


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_gitlab_ci_initializes_cache_dirs_before_pip_bootstrap(surface: Path) -> None:
    content = _read_surface(surface)

    pip_bootstrap = 'sh .config/ci/scripts/install_python_dependencies.sh bootstrap-tools'
    if pip_bootstrap not in content or 'PIP_CACHE_DIR' not in content:
        return
    assert 'PIP_NO_PYTHON_VERSION_WARNING' not in content
    assert 'sh .config/ci/scripts/ensure_policy_cache_surfaces.sh' in content
    assert content.index('sh .config/ci/scripts/ensure_policy_cache_surfaces.sh') < content.index(
        pip_bootstrap
    )


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_finalizes_cache_dirs_after_cleanup_capable_jobs(surface: Path) -> None:
    payload = _read_yaml_surface(surface)

    global_after_script = _joined_script_lines(payload.get('after_script'))
    policy_after_script = _joined_script_lines(payload['policy']['after_script'])

    for script in (global_after_script, policy_after_script):
        assert 'sh .config/ci/scripts/ensure_policy_cache_surfaces.sh' in script

    assert policy_after_script.index(
        'var/reports/compliance/placeholder.txt'
    ) < policy_after_script.index('ensure_policy_cache_surfaces.sh')


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_uploads_mcp_smoke_logs(surface: Path) -> None:
    payload = _read_yaml_surface(surface)

    policy_after_script = _joined_script_lines(payload['policy']['after_script'])
    policy_artifact_paths = payload['policy']['artifacts']['paths']

    assert 'var/tools/mcp/smoke/placeholder.txt' in policy_after_script
    assert 'var/tools/mcp/smoke/' in policy_artifact_paths


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_finalizes_architecture_artifact_dirs(surface: Path) -> None:
    payload = _read_yaml_surface(surface)

    architecture_after_script = _joined_script_lines(payload['architecture']['after_script'])

    assert 'mkdir -p var/artifacts/diagrams var/reports/architecture' in architecture_after_script
    assert 'var/artifacts/diagrams/placeholder.txt' in architecture_after_script
    assert 'var/reports/architecture/placeholder.txt' in architecture_after_script
    assert 'sh .config/ci/scripts/ensure_policy_cache_surfaces.sh' in architecture_after_script
    assert architecture_after_script.index(
        'var/artifacts/diagrams/placeholder.txt'
    ) < architecture_after_script.index('ensure_policy_cache_surfaces.sh')


@pytest.mark.parametrize('surface', _GITLAB_CI_SURFACES)
def test_gitlab_ci_pip_installs_use_shared_python_installer(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'sh .config/ci/scripts/install_python_dependencies.sh bootstrap-tools' in content
    assert 'sh .config/ci/scripts/install_python_dependencies.sh requirements' in content


def test_ci_python_dependency_installer_owns_retry_and_root_warning_filter() -> None:
    content = _read_surface(_CI_PYTHON_INSTALLER)

    assert 'DI_EFFECT_CI_PIP_INSTALL_ATTEMPTS' in content
    assert 'DI_EFFECT_CI_PIP_INSTALL_RETRY_DELAY_SECONDS' in content
    assert 'di_effect_ci_retry()' in content
    assert 'python_bin="${DI_EFFECT_CI_INSTALL_PYTHON:-python}"' in content
    assert "grep -q -- '--root-user-action'" in content
    assert 'pip_stderr="var/tmp/ci/pip-install.stderr"' in content
    assert 'grep -v "WARNING: Running pip as the \'root\' user"' in content
    assert 'di_effect_ci_retry uv pip install --system -r "${requirements_path}"' in content


@pytest.mark.parametrize('surface', _GITLAB_CI_SURFACES[:-1])
def test_gitlab_ci_disables_uv_hardlink_fallback_warning(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'UV_LINK_MODE: "copy"' in content


@pytest.mark.parametrize('surface', _GITLAB_CI_SURFACES)
def test_gitlab_ci_enables_cli_debug_for_ci_failure_diagnostics(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'DI_EFFECT_CLI_DEBUG: "1"' in content


@pytest.mark.parametrize('surface', _GITLAB_PYTHON_PORTABILITY_MATRIX_SURFACES)
def test_gitlab_python_portability_matrix_uses_python312_epoch_requirements(
    surface: Path,
) -> None:
    content = _read_surface(surface)

    assert 'compat_constraints=""' not in content
    assert 'requirements-gitlab-python-compat-aarch64.txt' not in content
    if surface in _HOSTED_GITLAB_CI_SURFACES:
        assert (
            'sh .config/ci/scripts/install_python_dependencies.sh requirements '
            '.config/requirements/requirements-dev.lock'
        ) in content
    else:
        assert (
            'sh .config/ci/scripts/install_python_dependencies.sh requirements '
            '.config/requirements/requirements-dev.txt'
        ) in content


@pytest.mark.parametrize(
    ('surface', 'job_name'),
    _GITLAB_PYTHON_PORTABILITY_MATRIX_JOBS,
)
def test_gitlab_python_portability_matrix_covers_python_policy_versions(
    surface: Path,
    job_name: str,
) -> None:
    payload = _read_yaml_surface(surface)

    rows = payload[job_name]['parallel']['matrix']
    versions = [row['PYTHON_VERSION'] for row in rows]

    assert versions == _python_policy_versions()


@pytest.mark.parametrize('surface', _GITHUB_PYTHON_PORTABILITY_MATRIX_SURFACES)
def test_github_python_portability_matrix_covers_python_policy_versions(
    surface: Path,
) -> None:
    payload = _read_yaml_surface(surface)

    versions = payload['jobs']['python-portability-matrix']['strategy']['matrix']['python-version']

    assert versions == _python_policy_versions()


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_github_ci_does_not_export_deprecated_pip_python_warning_flag(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'PIP_NO_PYTHON_VERSION_WARNING' not in content


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_enables_cli_debug_for_ci_failure_diagnostics(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'DI_EFFECT_CLI_DEBUG: "1"' in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_heavy_jobs_start_without_policy_stage_serialization(
    surface: Path,
) -> None:
    payload = _read_yaml_surface(surface)

    for job_name in _HOSTED_GITLAB_PATH_AWARE_JOBS:
        assert payload[job_name]['needs'] == []


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_heavy_jobs_use_path_aware_rules(surface: Path) -> None:
    payload = _read_yaml_surface(surface)

    for job_name in _HOSTED_GITLAB_PATH_AWARE_JOBS:
        rules = payload[job_name]['rules']
        assert 'schedule' in rules[0]['if']
        assert 'web' in rules[0]['if']
        assert 'api' in rules[0]['if']
        assert 'trigger' in rules[0]['if']
        assert '$CI_COMMIT_TAG' in rules[0]['if']
        assert 'push' in rules[1]['if']
        assert 'merge_request_event' in rules[1]['if']
        assert rules[1]['changes']


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_pydantic_profiles_keep_enable_gate_with_path_scope(
    surface: Path,
) -> None:
    payload = _read_yaml_surface(surface)
    rules = payload['tests-pydantic-profiles']['rules']

    assert all('$ENABLE_PYDANTIC_PROFILES == "1"' in rule['if'] for rule in rules)
    assert rules[1]['changes']


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_uses_concurrency_without_policy_serialization(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'concurrency:' in content
    assert 'cancel-in-progress: true' in content
    assert 'needs: policy' not in content


@pytest.mark.parametrize('surface', _HOSTED_CI_SURFACES)
def test_hosted_default_test_stage_keeps_coverage_artifacts_without_fail_under(
    surface: Path,
) -> None:
    content = _read_surface(surface)

    assert 'di-effect test run --no-cov-fail' in content


@pytest.mark.parametrize('surface', _HOSTED_CI_SURFACES)
def test_hosted_optional_pydantic_lanes_use_isolated_smoke(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'run_optional_pydantic_smoke.sh optional-pydantic ' in content
    assert 'run_optional_pydantic_smoke.sh optional-pydantic-' in content
    assert 'requirements-optional-pydantic.lock' in content
    assert 'requirements-optional-' + 'pydantic' + '1' not in content
    assert 'requirements-optional-' + 'pydantic' + '2' not in content


def test_optional_pydantic_smoke_isolates_dependency_lock_runtime() -> None:
    content = _read_surface(Path('.config/ci/scripts/run_optional_pydantic_smoke.sh'))

    assert 'python -m venv "${venv_dir}"' in content
    assert 'python_installer=".config/ci/scripts/install_python_dependencies.sh"' in content
    assert (
        'DI_EFFECT_CI_INSTALL_PYTHON="${venv_python}" sh "${python_installer}" pip "$@"'
    ) in content
    assert (
        'di_effect_optional_pip_install --disable-pip-version-check -r "${requirements_path}"'
    ) in content
    assert '"${root}/packages/di-effect-core"' in content
    assert '"${root}/packages/di-effect-stdlib"' in content
    assert (
        'di_effect_optional_pip_install --disable-pip-version-check -e "${package_dir}"'
    ) in content
    assert '\n"${venv_python}" -m pip install' not in content
    assert '"${venv_python}" -m pip check' in content
    assert 'actual_major="$(' in content
    assert 'export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1' in content
    assert '-p pytest_timeout' in content
    assert '-o required_plugins=' in content
    assert "classified_pythonwarnings='error," in content
    assert 'export PYTHONWARNINGS="${classified_pythonwarnings}"' in content
    assert 'pkg_resources is deprecated as an API' in content
    assert 'Field name .schema. in .SchemaDiffResult. shadows' in content
    assert 'tests/unit/di_effect_stdlib/test_pydantic_runtime_matrix.py' in content
    assert 'di-effect test run' not in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_materializes_frontloaded_local_governance_facts(surface: Path) -> None:
    content = _read_surface(surface)

    assert 'DI_EFFECT_GITLAB_LOCAL_EMULATOR' in content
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


@pytest.mark.parametrize('surface', _HOSTED_CI_SURFACES)
def test_hosted_ci_mcp_smoke_scope_excludes_plain_openspec_docs(surface: Path) -> None:
    content = _read_surface(surface)

    assert '^(openspec/|' not in content
    assert 'docs/guides/reference/spec-workflow\\.md' not in content
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/toolchain_probe\\.py'
        not in content
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/container_mcp_smoke\\.py'
        in content
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native\\.py' in content
    )
    assert 'packages/di-effect-tooling/src/di_effect_tooling/mcp/' in content


@pytest.mark.parametrize('surface', _HOSTED_CI_SURFACES)
def test_hosted_ci_mcp_smoke_runs_openspec_service_only(surface: Path) -> None:
    content = _read_surface(surface)

    assert (
        'di-effect workspace mcp smoke --mcp-config .ai/mcp/mcp.json --ensure-venv '
        '--servers openspec'
    ) in content
