"""Tests for public-import policy preflight probes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.imports.public as public_import_surface
import di_effect_tooling.repo.policy.checks.surfaces.imports.style as import_style_surface
import di_effect_tooling.repo.policy.runtime.preflight.cache_hits.checks as module
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import preflight_cache_env
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import (
    write_preflight_cache_hit,
)

# ============================================================================
# Tests
# ============================================================================


def test_import_style_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'import_style.json'
    write_preflight_cache_hit(
        cache_path,
        version=import_style_surface.CACHE_VERSION,
        key=import_style_surface.CACHE_KEY,
    )
    monkeypatch.setattr(
        import_style_surface,
        'compute_import_style_fingerprint',
        lambda _root, paths: 'fresh' if paths == ['docs/example.md'] else 'stale',
    )

    assert module.import_style_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.imports.style',
                'docs/example.md',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=import_style_surface.CACHE_ENV,
            path_env=import_style_surface.CACHE_PATH_ENV,
        ),
    )


def test_public_import_contracts_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'public_import_contracts.json'
    write_preflight_cache_hit(
        cache_path,
        version=public_import_surface.CACHE_VERSION,
        key=public_import_surface.CACHE_KEY,
    )
    monkeypatch.setattr(
        public_import_surface,
        'compute_public_import_contract_fingerprint',
        lambda _root, paths: 'fresh' if paths == [] else 'stale',
    )

    assert module.public_import_contracts_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.imports.public',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=public_import_surface.CACHE_ENV,
            path_env=public_import_surface.CACHE_PATH_ENV,
        ),
    )


def test_public_import_contracts_preflight_miss_when_disabled(tmp_path: Path) -> None:
    assert not module.public_import_contracts_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.imports.public',
            ],
        },
        {},
    )
