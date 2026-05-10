"""Tests for boundary policy preflight probes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.boundaries.generic_private_slabs as generic_private_slabs
import di_effect_tooling.repo.policy.checks.surfaces.boundaries.private_symbol_access as private_symbol_access
import di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks as module
import di_effect_tooling.repo.python_portability.capability_authority_cache as capability_authority_cache
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import fail_if_called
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

    assert module.PRIVATE_SYMBOL_ACCESS_PREFLIGHT_CACHE_HIT(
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


def test_generic_private_slabs_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'generic_private_slabs.json'
    write_preflight_cache_hit(
        cache_path,
        version=generic_private_slabs.CACHE_VERSION,
        key=generic_private_slabs.CACHE_KEY,
    )
    monkeypatch.setattr(
        generic_private_slabs,
        'compute_generic_private_slab_fingerprint',
        lambda _root: 'fresh',
    )

    assert module.GENERIC_PRIVATE_SLABS_PREFLIGHT_CACHE_HIT(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.generic_slabs',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=generic_private_slabs.CACHE_ENV,
            path_env=generic_private_slabs.CACHE_PATH_ENV,
        ),
    )


def test_python_portability_authority_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'python_portability_authority.json'
    write_preflight_cache_hit(
        cache_path,
        version=capability_authority_cache.CACHE_VERSION,
        key=capability_authority_cache.CACHE_KEY,
    )
    monkeypatch.setattr(
        capability_authority_cache,
        'compute_python_portability_authority_fingerprint',
        lambda _root: 'fresh',
    )

    assert module.PYTHON_PORTABILITY_AUTHORITY_PREFLIGHT_CACHE_HIT(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.portability.capability_authority',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=capability_authority_cache.CACHE_ENV,
            path_env=capability_authority_cache.CACHE_PATH_ENV,
        ),
    )


def test_python_portability_authority_preflight_repo_state_hit_avoids_full_fingerprint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    repo_state = {'head': 'abc', 'dirty': 'def'}
    cache_path = tmp_path / 'python_portability_authority.json'
    write_preflight_cache_hit(
        cache_path,
        version=capability_authority_cache.CACHE_VERSION,
        key=capability_authority_cache.CACHE_KEY,
        fingerprint='stale',
        entry_extra={'repo_state': repo_state},
    )
    monkeypatch.setattr(
        capability_authority_cache,
        'compute_python_portability_authority_repo_state',
        lambda _root, *, env=None: repo_state,
    )
    monkeypatch.setattr(
        capability_authority_cache,
        'compute_python_portability_authority_fingerprint',
        fail_if_called('fingerprint should not run'),
    )

    assert module.PYTHON_PORTABILITY_AUTHORITY_PREFLIGHT_CACHE_HIT(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.portability.capability_authority',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=capability_authority_cache.CACHE_ENV,
            path_env=capability_authority_cache.CACHE_PATH_ENV,
        ),
    )
