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
