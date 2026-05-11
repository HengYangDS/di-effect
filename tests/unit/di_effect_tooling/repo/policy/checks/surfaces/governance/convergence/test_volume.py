"""Tests for convergence-volume issue collection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.control as control
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.budget import (
    ConvergenceBudget,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.records import (
    OwnerVolume,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.records import (
    VolumeSnapshot,
)

# ============================================================================
# Tests
# ============================================================================


def test_collect_convergence_volume_snapshot_groups_semantic_owners(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(control, 'resolve_convergence_base_ref', lambda _root, _base='': 'dev')
    monkeypatch.setattr(
        control,
        '_git_numstat_output',
        lambda _root, _base: '\n'.join(
            (
                '10\t2\tpackages/di-effect-tooling/src/demo.py',
                '3\t1\ttests/unit/di_effect_tooling/test_demo.py',
                '0\t100\tscripts/old.py',
            )
        ),
    )

    snapshot = control.collect_convergence_volume_snapshot(tmp_path)

    assert snapshot.base_ref == 'dev'
    assert snapshot.files == 3
    assert snapshot.added == 13
    assert snapshot.removed == 103
    assert snapshot.net == -90
    assert snapshot.owners == (
        OwnerVolume(
            owner='packages/di-effect-tooling',
            files=1,
            added=10,
            removed=2,
            net=8,
        ),
        OwnerVolume(
            owner='tests/unit/di_effect_tooling',
            files=1,
            added=3,
            removed=1,
            net=2,
        ),
        OwnerVolume(owner='scripts', files=1, added=0, removed=100, net=-100),
    )


def test_convergence_volume_issues_fail_strict_positive_net() -> None:
    snapshot = VolumeSnapshot(
        base_ref='dev',
        files=2,
        added=12,
        removed=3,
        net=9,
        owners=(
            OwnerVolume(
                owner='packages/di-effect-tooling',
                files=2,
                added=12,
                removed=3,
                net=9,
            ),
        ),
    )

    result = control.convergence_volume_issues(
        snapshot,
        budget=ConvergenceBudget(strict=True, max_owner_net_lines=5),
    )

    assert result == [
        'net_line_delta:+9: exceeds max +0 against base dev',
        'owner_net_line_delta:packages/di-effect-tooling:+9: exceeds max +5',
    ]


def test_render_convergence_summary_includes_top_owners() -> None:
    snapshot = VolumeSnapshot(
        base_ref='dev',
        files=1,
        added=5,
        removed=2,
        net=3,
        owners=(
            OwnerVolume(
                owner='packages/di-effect-tooling',
                files=1,
                added=5,
                removed=2,
                net=3,
            ),
        ),
    )

    assert control.render_convergence_summary(snapshot) == (
        'base dev; files 1; added 5; removed 2; net +3; top owners: packages/di-effect-tooling +3'
    )
