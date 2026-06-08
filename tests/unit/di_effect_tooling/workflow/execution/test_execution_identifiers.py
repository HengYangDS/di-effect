"""Tests for shared workflow.execution.primitives.identifiers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_tooling.repo.runtime.publication.identifiers import (
    normalize_execution_id as normalize_repo_execution_id,
)
from di_effect_tooling.workflow.execution.primitives.identifiers import normalize_execution_id

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    'normalizer',
    [normalize_execution_id, normalize_repo_execution_id],
)
def test_normalize_execution_id_uses_default_for_blank_values(normalizer: object) -> None:
    assert normalizer('', default='demo') == 'demo'


@pytest.mark.parametrize(
    'normalizer',
    [normalize_execution_id, normalize_repo_execution_id],
)
def test_normalize_execution_id_rewrites_invalid_characters(normalizer: object) -> None:
    assert normalizer('switch:control_plane/gitlab', default='demo') == (
        'switch_control_plane_gitlab'
    )


@pytest.mark.parametrize(
    'normalizer',
    [normalize_execution_id, normalize_repo_execution_id],
)
def test_normalize_execution_id_supports_custom_replacement(normalizer: object) -> None:
    assert normalizer('bundle:alpha/beta', default='demo', replace_with='-') == (
        'bundle-alpha-beta'
    )
