"""Tests for tooling core-authority policy loading."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from datetime import date
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.loading as module
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.constants import (
    TOOLING_CORE_AUTHORITY_POLICY_ENV,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.authority import (
    ToolingCoreAuthorityLane,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.authority import (
    ToolingCoreAuthorityLaneRoot,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.core import (
    ToolingCoreFamily,
)
from tests._toml import write_toml_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    policy = module.load_tooling_core_authority_policy()

    assert policy.scan_roots == (Path('packages/di-effect-tooling/src/di_effect_tooling'),)
    assert policy.scan_suffixes == ('.py',)
    assert policy.minimum_python_files == 3
    assert policy.migration_inventory_review_window_days == 30
    assert Path('packages/di-effect-tooling/src/di_effect_tooling/mcp/servers') in tuple(
        root.path for root in policy.authority_roots
    )
    assert 'computation' in tuple(family.name for family in policy.core_families)
    assert 'planning' in tuple(family.name for family in policy.core_families)
    assert Path('packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime') in tuple(
        lane.path for lane in policy.lanes
    )
    assert any(lane.status == 'migration_inventory' for lane in policy.lanes)
    assert 'declare every governed runtime-heavy tooling authority lane' in policy.guidance_hint


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'tooling_core_authority.toml'
    write_toml_mapping_file(
        policy_path,
        {
            'scan': {
                'roots': ['packages/demo'],
                'suffixes': ['.py'],
                'minimum_python_files': 2,
            },
            'governance': {'migration_inventory_review_window_days': 14},
            'authority_roots': [
                {'path': 'packages/demo/runtime', 'discovery': 'child_lanes'},
            ],
            'core_families': [
                {
                    'name': 'computation',
                    'module_prefixes': ['di_effect_core.result'],
                }
            ],
            'lanes': [
                {
                    'path': 'packages/demo/runtime/lane_a',
                    'status': 'migration_inventory',
                    'owner': 'demo-owner',
                    'reason': 'demo debt',
                    'review_by': '2026-12-31',
                    'required_core_families': ['computation'],
                    'guidance': 'demo guidance',
                }
            ],
            'guidance': {'segments': ['first', 'second']},
        },
        ensure_parent=True,
    )
    monkeypatch.setenv(TOOLING_CORE_AUTHORITY_POLICY_ENV, str(policy_path))
    module.load_tooling_core_authority_policy.cache_clear()
    reloaded = importlib.reload(module)
    try:
        policy = reloaded.load_tooling_core_authority_policy()
        assert policy.scan_roots == (Path('packages/demo'),)
        assert policy.minimum_python_files == 2
        assert policy.migration_inventory_review_window_days == 14
        assert policy.authority_roots == (
            ToolingCoreAuthorityLaneRoot(
                path=Path('packages/demo/runtime'),
                discovery='child_lanes',
            ),
        )
        assert policy.core_families == (
            ToolingCoreFamily(
                name='computation',
                module_prefixes=('di_effect_core.result',),
            ),
        )
        assert policy.lanes == (
            ToolingCoreAuthorityLane(
                path=Path('packages/demo/runtime/lane_a'),
                owner='demo-owner',
                status='migration_inventory',
                reason='demo debt',
                required_core_families=('computation',),
                review_by=date(2026, 12, 31),
                guidance='demo guidance',
            ),
        )
        assert policy.guidance_hint == 'first; second'
    finally:
        monkeypatch.delenv(TOOLING_CORE_AUTHORITY_POLICY_ENV, raising=False)
        reloaded.load_tooling_core_authority_policy.cache_clear()
        importlib.reload(reloaded)


def test_apply_payload_requires_review_by_for_migration_inventory() -> None:
    with pytest.raises(ValueError, match='migration-inventory tooling lane requires review_by'):
        module._apply_payload(  # noqa: SLF001
            {
                'scan': {
                    'roots': ['packages/demo'],
                    'suffixes': ['.py'],
                    'minimum_python_files': 1,
                },
                'governance': {'migration_inventory_review_window_days': 7},
                'authority_roots': [
                    {'path': 'packages/demo/runtime', 'discovery': 'root_only'},
                ],
                'core_families': [
                    {'name': 'computation', 'module_prefixes': ['di_effect_core.result']},
                ],
                'lanes': [
                    {
                        'path': 'packages/demo/runtime',
                        'status': 'migration_inventory',
                        'owner': 'demo-owner',
                        'reason': 'demo debt',
                        'required_core_families': ['computation'],
                        'guidance': 'demo guidance',
                    }
                ],
                'guidance': {'segments': ['demo']},
            }
        )
