"""Tests for hosted GitLab bootstrap runtime image contracts."""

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

# ============================================================================
# Private Helpers
# ============================================================================


def _read_yaml_surface(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load((repo_root() / path).read_text(encoding='utf-8'))
    assert isinstance(payload, dict)
    return payload


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_default_image_provides_checkout_bootstrap_tools(
    surface: Path,
) -> None:
    payload = _read_yaml_surface(surface)

    assert payload['image'] == 'python:3.12'
    assert payload['python-portability']['image'] == 'python:${PYTHON_VERSION}'
