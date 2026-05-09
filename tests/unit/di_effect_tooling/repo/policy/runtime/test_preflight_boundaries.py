"""Tests for boundary policy preflight probes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.boundaries.private_symbol_access as private_symbol_access
import di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks as module
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import preflight_cache_env
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import (
    write_preflight_cache_hit,
)

# ============================================================================
# Tests
# ============================================================================


def test_private_symbol_access_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'private_symbol_access.json'
    write_preflight_cache_hit(
        cache_path,
        version=private_symbol_access.CACHE_VERSION,
        key=private_symbol_access.CACHE_KEY,
    )
    monkeypatch.setattr(
        private_symbol_access,
        'compute_private_symbol_access_fingerprint',
        lambda _root: 'fresh',
    )

    assert module.private_symbol_access_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.symbol_access',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=private_symbol_access.CACHE_ENV,
            path_env=private_symbol_access.CACHE_PATH_ENV,
        ),
    )
