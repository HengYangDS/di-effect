"""Tests for tooling core-authority issue collection helpers."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.authority.tooling_core as module
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.authority import (
    ToolingCoreAuthorityLane,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.authority import (
    ToolingCoreAuthorityLaneRoot,
)
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write_many(base: Path, count: int, *, text: str = 'VALUE = 1\n') -> None:
    for index in range(count):
        write_text_fixture(base / f'module_{index}.py', text)


def _write_indexed(base: Path, index: int, text: str = 'VALUE = 1\n') -> None:
    write_text_fixture(base / f'module_{index}.py', text)


def _configure_policy(
    monkeypatch: pytest.MonkeyPatch,
    *,
    authority_roots: object,
    declared_lanes: object,
    core_family_prefixes: object = None,
    minimum_python_files: object = 3,
    review_window_days: object = 30,
) -> None:
    monkeypatch.setattr(
        module,
        '_load_module_state',
        lambda: TestNamespace(
            check_hint='demo hint',
            supported_suffixes=('.py',),
            minimum_python_files=minimum_python_files,
            migration_inventory_review_window_days=review_window_days,
            authority_roots=tuple(authority_roots),
            declared_lanes=tuple(declared_lanes),
            declared_lanes_by_path={lane.path.as_posix(): lane for lane in declared_lanes},
            core_family_prefixes=dict(core_family_prefixes or {}),
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_undeclared_runtime_heavy_lane(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lane_root = Path('packages/demo/runtime')
    _write_many(tmp_path / lane_root / 'new_lane', 3)
    _configure_policy(
        monkeypatch,
        authority_roots=(ToolingCoreAuthorityLaneRoot(path=lane_root, discovery='child_lanes'),),
        declared_lanes=(),
    )

    issues = module.collect_tooling_core_authority_issues(tmp_path)

    assert issues == [
        'runtime-heavy tooling lane is not governed by tooling core-authority policy: '
        'packages/demo/runtime/new_lane'
    ]


def test_collect_issues_flags_stale_migration_inventory_lane(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lane_path = Path('packages/demo/runtime/retired_lane')
    _write_many(tmp_path / lane_path, 3)
    _configure_policy(
        monkeypatch,
        authority_roots=(ToolingCoreAuthorityLaneRoot(path=lane_path, discovery='root_only'),),
        declared_lanes=(
            ToolingCoreAuthorityLane(
                path=lane_path,
                owner='tooling-runtime',
                status='migration_inventory',
                reason='demo',
                required_core_families=('computation',),
                review_by=date(2026, 4, 1),
                guidance='demo guidance',
            ),
        ),
    )
    monkeypatch.setattr(module, 'utc_today', lambda: date(2026, 4, 28))

    issues = module.collect_tooling_core_authority_issues(tmp_path)

    assert issues == [
        'migration-inventory tooling lane review deadline expired on 2026-04-01: '
        'packages/demo/runtime/retired_lane'
    ]


def test_collect_issues_flags_converged_lane_missing_required_family(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lane_path = Path('packages/demo/runtime/converged_lane')
    _write_many(
        tmp_path / lane_path,
        3,
        text='from di_effect_core.result import Result\n',
    )
    _configure_policy(
        monkeypatch,
        authority_roots=(ToolingCoreAuthorityLaneRoot(path=lane_path, discovery='root_only'),),
        declared_lanes=(
            ToolingCoreAuthorityLane(
                path=lane_path,
                owner='tooling-runtime',
                status='converged',
                reason='demo',
                required_core_families=('computation', 'planning'),
                review_by=None,
                guidance='demo guidance',
            ),
        ),
        core_family_prefixes={
            'computation': ('di_effect_core.result',),
            'planning': ('di_effect_core.policy',),
        },
    )

    issues = module.collect_tooling_core_authority_issues(tmp_path)

    assert issues == [
        'converged tooling lane missing required core families [planning]: '
        'packages/demo/runtime/converged_lane (observed: computation)'
    ]


def test_collect_issues_accepts_converged_lane_that_imports_all_required_families(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lane_path = Path('packages/demo/runtime/converged_lane')
    write_text_fixture(
        tmp_path / lane_path / 'module_0.py',
        'from di_effect_core.result import Result\n'
        'from di_effect_core.policy import PolicyEngine\n',
    )
    _write_indexed(tmp_path / lane_path, 1)
    _write_indexed(tmp_path / lane_path, 2)
    _configure_policy(
        monkeypatch,
        authority_roots=(ToolingCoreAuthorityLaneRoot(path=lane_path, discovery='root_only'),),
        declared_lanes=(
            ToolingCoreAuthorityLane(
                path=lane_path,
                owner='tooling-runtime',
                status='converged',
                reason='demo',
                required_core_families=('computation', 'planning'),
                review_by=None,
                guidance='demo guidance',
            ),
        ),
        core_family_prefixes={
            'computation': ('di_effect_core.result',),
            'planning': ('di_effect_core.policy',),
        },
    )

    assert module.collect_tooling_core_authority_issues(tmp_path) == []
