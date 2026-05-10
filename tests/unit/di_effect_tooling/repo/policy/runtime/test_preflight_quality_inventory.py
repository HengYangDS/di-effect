"""Tests for quality-inventory policy preflight probes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.runtime.preflight.quality.inventory as module
import di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts as quality_inventory
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import fail_if_called
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import preflight_cache_env
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import (
    write_preflight_cache_hit,
)

# ============================================================================
# Tests
# ============================================================================


def test_quality_tool_inventory_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'quality_tool_inventory.json'
    outputs = {'inventory.md': 'digest'}
    write_preflight_cache_hit(
        cache_path,
        version=quality_inventory.CACHE_VERSION,
        key=quality_inventory.CACHE_KEY,
        entry_extra={'outputs': outputs},
    )
    monkeypatch.setattr(
        quality_inventory,
        'compute_quality_tool_inventory_fingerprint',
        lambda _root: 'fresh',
    )
    monkeypatch.setattr(
        quality_inventory,
        'compute_quality_tool_inventory_output_fingerprints',
        lambda _root, **kwargs: outputs,
    )

    assert module.quality_tool_inventory_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.quality_tool_inventory.cli.generate',
                '--check',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=quality_inventory.CACHE_ENV,
            path_env=quality_inventory.CACHE_PATH_ENV,
        ),
    )


def test_quality_tool_inventory_preflight_repo_state_hit_avoids_full_fingerprint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'quality_tool_inventory.json'
    outputs = {'inventory.md': 'digest'}
    repo_state = {'head': 'abc', 'dirty': 'def'}
    write_preflight_cache_hit(
        cache_path,
        version=quality_inventory.CACHE_VERSION,
        key=quality_inventory.CACHE_KEY,
        entry_extra={'outputs': outputs, 'repo_state': repo_state},
    )
    monkeypatch.setattr(
        quality_inventory,
        'compute_quality_tool_inventory_repo_state',
        lambda _root, env=None: repo_state,
    )
    monkeypatch.setattr(
        quality_inventory,
        'compute_quality_tool_inventory_output_fingerprints',
        lambda _root, **kwargs: outputs,
    )
    monkeypatch.setattr(
        quality_inventory,
        'compute_quality_tool_inventory_fingerprint',
        fail_if_called('full quality inventory fingerprint should not run on repo-state hit'),
    )

    assert module.quality_tool_inventory_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.quality_tool_inventory.cli.generate',
                '--check',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=quality_inventory.CACHE_ENV,
            path_env=quality_inventory.CACHE_PATH_ENV,
        ),
    )


def test_quality_tool_inventory_preflight_miss_without_check_payload(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        quality_inventory,
        'compute_quality_tool_inventory_fingerprint',
        lambda _root: 'fresh',
    )

    assert not module.quality_tool_inventory_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.quality_tool_inventory.cli.generate',
            ],
        },
        {quality_inventory.CACHE_ENV: '1'},
    )
