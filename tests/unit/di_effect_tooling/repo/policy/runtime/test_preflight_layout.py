"""Tests for layout policy preflight probes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.module_layout.cache as module_layout_cache
import di_effect_tooling.repo.policy.runtime.preflight.layout as module
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import preflight_cache_env
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import (
    write_preflight_cache_hit,
)

# ============================================================================
# Tests
# ============================================================================


def test_module_layout_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'module_layout.json'
    write_preflight_cache_hit(
        cache_path,
        version=module_layout_cache.CACHE_VERSION,
        key=module_layout_cache.CACHE_KEY,
    )
    target = tmp_path / 'packages/demo/src/demo/module.py'
    target.parent.mkdir(parents=True)
    target.write_text('VALUE = 1\n', encoding='utf-8')
    monkeypatch.setattr(module, 'load_module_layout_schema', lambda *_args, **_kwargs: {})
    monkeypatch.setattr(
        module,
        'resolve_module_file',
        lambda _root, _module: tmp_path / 'module_layout.py',
    )
    monkeypatch.setattr(
        module.module_layout_runtime,
        'resolve_targets',
        lambda _root, _schema: [target],
    )
    monkeypatch.setattr(
        module.module_layout_cache,
        'compute_fingerprint',
        lambda *_args, **_kwargs: 'fresh',
    )

    step_env = preflight_cache_env(
        cache_path,
        enabled_env=module_layout_cache.CACHE_ENV,
        path_env=module_layout_cache.CACHE_PATH_ENV,
    )
    step_env['DI_EFFECT_MODULE_LAYOUT_FULL'] = '1'

    assert module.module_layout_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.layout.module_layout',
            ],
        },
        step_env,
    )


def test_module_layout_preflight_miss_for_changed_scope(
    tmp_path: Path,
) -> None:
    assert not module.module_layout_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.layout.module_layout',
                '--changed-only',
                '--no-cache',
            ],
        },
        {module_layout_cache.CACHE_ENV: '1', 'DI_EFFECT_MODULE_LAYOUT_FULL': '1'},
    )
